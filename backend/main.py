"""
Brain - Streaming Chat UI with Voice Cloning
Refactored with proper architecture, error handling, and resource management
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import httpx
import asyncio
import json
import re
import base64
import tempfile
import subprocess
import os
import uuid
import shutil
from typing import Dict, Any, Optional
from pathlib import Path

# Backend modules
from backend.config import settings
from backend.logging_config import setup_logging
from backend.exceptions import TTSError, OllamaError, AudioFileError
from backend.security import validate_audio_file, sanitize_filename
from backend.health import health_checker
from backend.websocket_handlers import create_handlers
from backend.dependencies import set_chat_service, ChatServiceDep
from backend.models import TTSGenerateRequest
from backend.utils.retry import retry_http

# Setup logging
setup_logging()
import logging
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Brain - Streaming Chat UI",
    description="Real-time voice-to-voice AI chat with voice cloning",
    version="2.0.0"
)

# Setup rate limiting
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://localhost:{settings.port}", f"http://127.0.0.1:{settings.port}"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
    max_age=3600
)


class ChatService:
    """Main service for LLM streaming and TTS generation"""

    def __init__(self):
        # HTTP client with connection pooling
        limits = httpx.Limits(max_keepalive_connections=5, max_connections=10)
        self.http_client = httpx.AsyncClient(
            timeout=60.0,
            limits=limits,
            http2=True
        )

        # Compile regex once for performance
        self._sentence_boundary_pattern = re.compile(r'[.!?]\s*$')

        logger.info("ChatService initialized")

    async def close(self):
        """Clean up resources"""
        await self.http_client.aclose()
        logger.info("ChatService closed")

    def is_sentence_boundary(self, text: str) -> bool:
        """Check if text ends with sentence boundary"""
        return bool(self._sentence_boundary_pattern.search(text.strip()))

    async def stream_llm_response(self, message: str, model: Optional[str] = None):
        """Stream response from Ollama with proper error handling"""
        model = model or settings.default_llm_model

        payload = {
            "model": model,
            "prompt": message,
            "stream": True
        }

        try:
            async with self.http_client.stream(
                "POST",
                f"{settings.ollama_url}/api/generate",
                json=payload
            ) as response:
                response.raise_for_status()

                buffer = ""
                async for chunk in response.aiter_text():
                    if not chunk.strip():
                        continue

                    try:
                        data = json.loads(chunk)
                        if "response" in data:
                            token = data["response"]
                            buffer += token

                            # Check for sentence boundary
                            if self.is_sentence_boundary(buffer):
                                yield {"type": "sentence", "text": buffer.strip()}
                                buffer = ""
                            else:
                                yield {"type": "token", "text": token}

                        if data.get("done", False):
                            # Send any remaining buffer
                            if buffer.strip():
                                yield {"type": "sentence", "text": buffer.strip()}
                            yield {"type": "done"}
                            break

                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON chunk: {chunk}")
                        continue

        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama HTTP error: {e.response.status_code}")
            yield {"type": "error", "message": f"LLM service error: {e.response.status_code}"}
        except httpx.RequestError as e:
            logger.error(f"Ollama connection error: {e}")
            yield {"type": "error", "message": "Cannot connect to LLM service"}
        except Exception as e:
            logger.error(f"Unexpected error in stream_llm_response: {e}", exc_info=True)
            yield {"type": "error", "message": "An unexpected error occurred"}

    async def generate_tts(
        self,
        text: str,
        voice: Optional[str] = None,
        model: Optional[str] = None,
        ref_audio_path: Optional[str] = None,
        ref_text: Optional[str] = None
    ) -> Optional[bytes]:
        """Generate TTS audio from text with fallback support"""
        voice = voice or settings.default_tts_voice
        model = model or settings.default_tts_model

        # Handle F5-TTS separately
        if model == "f5-tts":
            logger.info("Using F5-TTS for voice generation")
            try:
                from backend.f5_tts_client import call_f5_tts

                # Get or create default reference audio
                if not ref_audio_path:
                    ref_dir = settings.reference_audio_dir
                    default_ref = ref_dir / "default_reference.wav"
                    default_ref_text_file = ref_dir / "default_reference.txt"

                    if default_ref.exists():
                        ref_audio_path = str(default_ref)
                        # Load reference text if it exists
                        if default_ref_text_file.exists():
                            ref_text = default_ref_text_file.read_text().strip()
                    else:
                        logger.warning("No reference audio for F5-TTS, falling back to Kokoro")
                        model = "kokoro"
                        voice = settings.default_tts_voice

                if ref_audio_path:
                    audio_data = await call_f5_tts(text, ref_audio_path, ref_text or "")
                    if audio_data:
                        return audio_data
                    else:
                        logger.warning("F5-TTS failed, falling back to Kokoro")
                        model = "kokoro"
                        voice = settings.default_tts_voice

            except Exception as e:
                logger.error(f"F5-TTS error: {e}, falling back to Kokoro")
                model = "kokoro"
                voice = settings.default_tts_voice

        # Use OpenAI API for Kokoro and other models
        payload = {
            "input": text,
            "voice": voice,
            "model": model,
            "response_format": "mp3"
        }

        try:
            # Use retry logic for TTS requests
            @retry_http
            async def make_tts_request():
                response = await self.http_client.post(
                    f"{settings.tts_webui_url}/v1/audio/speech",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
                return response

            response = await make_tts_request()
            return response.content

        except httpx.HTTPStatusError as e:
            logger.error(f"TTS HTTP error: {e.response.status_code} - {e.response.text}")
            raise TTSError(f"TTS generation failed: HTTP {e.response.status_code}")
        except httpx.RequestError as e:
            logger.error(f"TTS connection error: {e}")
            raise TTSError("Cannot connect to TTS service")
        except Exception as e:
            logger.error(f"Error generating TTS: {e}", exc_info=True)
            raise TTSError(f"TTS generation failed: {str(e)}")


# Global service instance
chat_service: Optional[ChatService] = None


@app.on_event("startup")
async def startup():
    """Initialize services on startup"""
    global chat_service
    chat_service = ChatService()
    set_chat_service(chat_service)
    logger.info("Application startup complete")


@app.on_event("shutdown")
async def shutdown():
    """Clean up resources on shutdown"""
    global chat_service
    if chat_service:
        await chat_service.close()
    logger.info("Application shutdown complete")


# Mount static files
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")


# ============================================================================
# HTTP Endpoints
# ============================================================================

@app.get("/")
async def get_index():
    """Serve the main chat interface"""
    return FileResponse("frontend/index.html")


@app.get("/test-stt.html")
async def get_stt_test():
    """Serve the STT test page"""
    if Path("test-stt.html").exists():
        return FileResponse("test-stt.html")
    raise HTTPException(status_code=404, detail="STT test page not found")


@app.get("/test-f5.html")
async def get_test_f5():
    """Serve the F5-TTS test page"""
    if Path("frontend/test-f5.html").exists():
        return FileResponse("frontend/test-f5.html")
    raise HTTPException(status_code=404, detail="F5 test page not found")


@app.get("/health")
async def health_check():
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "config": {
            "ollama_url": settings.ollama_url,
            "tts_webui_url": settings.tts_webui_url,
            "default_llm_model": settings.default_llm_model,
            "default_tts_model": settings.default_tts_model
        }
    }


@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check for all services"""
    health_data = await health_checker.check_all()
    is_healthy = health_checker.is_healthy(health_data)

    status_code = 200 if is_healthy else 503
    return health_data


@app.get("/models/ollama")
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def get_ollama_models(request: Request):
    """Get available Ollama models"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{settings.ollama_url}/api/tags")
            response.raise_for_status()

            data = response.json()
            models = [model["name"] for model in data.get("models", [])]
            return {
                "models": models,
                "default": settings.default_llm_model
            }
    except httpx.HTTPError as e:
        logger.error(f"Error fetching Ollama models: {e}")
        return {
            "models": [settings.default_llm_model],
            "default": settings.default_llm_model,
            "error": "Could not fetch models from Ollama"
        }


@app.post("/api/upload-reference-audio")
@limiter.limit("10/minute")
async def upload_reference_audio(request: Request, file: UploadFile = File(...)):
    """Upload reference audio for F5-TTS with validation"""
    try:
        # Validate file
        is_valid, error_msg = await validate_audio_file(file)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)

        # Create temp directory
        temp_dir = settings.temp_audio_dir
        temp_dir.mkdir(parents=True, exist_ok=True)

        # Sanitize filename and create unique name
        safe_filename = sanitize_filename(file.filename)
        ref_id = str(uuid.uuid4())
        file_extension = Path(safe_filename).suffix or '.wav'
        ref_path = temp_dir / f"{ref_id}{file_extension}"

        # Save uploaded file
        with open(ref_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info(f"Reference audio saved: {ref_path}")

        return {
            "success": True,
            "reference_id": ref_id,
            "path": str(ref_path),
            "filename": safe_filename
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading reference audio: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@app.post("/tts/generate")
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def generate_tts_endpoint(
    request: Request,
    service: ChatServiceDep,
    req: TTSGenerateRequest
):
    """Generate TTS for a text chunk"""
    try:
        audio_data = await service.generate_tts(
            req.text,
            req.voice or settings.default_tts_voice,
            req.model or settings.default_tts_model
        )
        return {"success": True, "audio_length": len(audio_data)}
    except TTSError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"TTS endpoint error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="TTS generation failed")


@app.post("/api/transcribe")
@limiter.limit("30/minute")
async def transcribe_audio(request: Request, file: UploadFile = File(...)):
    """Transcribe audio using Whisper via TTS-WebUI"""
    temp_path = None

    try:
        # Validate file
        is_valid, error_msg = await validate_audio_file(file)
        if not is_valid:
            raise HTTPException(status_code=400, detail=error_msg)

        # Save uploaded audio to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name

        # Create transcription script
        transcribe_script = f"""
import whisper
import sys

try:
    model = whisper.load_model('base')
    result = model.transcribe('{temp_path}')
    print(result['text'].strip())
except Exception as e:
    print(f"ERROR: {{e}}", file=sys.stderr)
    sys.exit(1)
"""

        # Write script to temp file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as script_file:
            script_file.write(transcribe_script)
            script_path = script_file.name

        try:
            # Run transcription
            result = subprocess.run(
                [settings.tts_webui_python, script_path],
                capture_output=True,
                text=True,
                timeout=30
            )

            # Clean up script
            os.unlink(script_path)

            if result.returncode == 0:
                transcribed_text = result.stdout.strip()
                logger.info(f"Transcribed: {transcribed_text}")
                return {"text": transcribed_text, "success": True}
            else:
                error_msg = result.stderr.strip()
                logger.error(f"Whisper error: {error_msg}")
                raise HTTPException(status_code=500, detail=f"Transcription failed: {error_msg}")

        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=500, detail="Transcription timeout")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Transcription error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")
    finally:
        # Clean up audio file
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)


# ============================================================================
# WebSocket Endpoint
# ============================================================================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time chat - refactored with handlers"""
    await websocket.accept()
    logger.info("WebSocket connection established")

    # Create handlers
    handlers = create_handlers(chat_service)

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            message_type = data.get("type")

            # Get appropriate handler
            handler = handlers.get(message_type)

            if handler:
                await handler.handle(websocket, data)
            else:
                logger.warning(f"Unknown message type: {message_type}")
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown message type: {message_type}"
                })

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected normally")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
    finally:
        logger.info("WebSocket connection closed")


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        reload=settings.reload
    )
