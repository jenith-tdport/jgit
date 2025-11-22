"""
WebSocket message handlers - Split from monolithic handler
"""
import base64
import tempfile
import os
import logging
from fastapi import WebSocket
from typing import Dict, Any
from backend.models import ChatMessage, TTSTestMessage, F5ReferenceMessage
from backend.config import settings

logger = logging.getLogger(__name__)


class BaseHandler:
    """Base handler for WebSocket messages"""

    def __init__(self, chat_service):
        self.chat_service = chat_service

    async def handle(self, websocket: WebSocket, data: Dict[str, Any]):
        """Handle the message - to be overridden"""
        raise NotImplementedError


class ChatHandler(BaseHandler):
    """Handle chat messages with LLM streaming and TTS"""

    async def handle(self, websocket: WebSocket, data: Dict[str, Any]):
        """Process chat message and stream response"""
        try:
            # Validate message
            msg = ChatMessage(**data)

            logger.info(f"Processing chat: LLM={msg.model}, TTS={msg.primary_model}")

            # Stream response from LLM
            async for chunk in self.chat_service.stream_llm_response(msg.message, msg.model):
                if chunk["type"] == "sentence":
                    # Send text to client
                    await websocket.send_json({
                        "type": "text",
                        "content": chunk["text"]
                    })

                    # Generate TTS for sentence
                    audio_data = await self.chat_service.generate_tts(
                        chunk["text"],
                        msg.voice,
                        msg.primary_model
                    )

                    if audio_data:
                        # Send audio data (base64 encoded)
                        audio_b64 = base64.b64encode(audio_data).decode()
                        await websocket.send_json({
                            "type": "audio",
                            "data": audio_b64,
                            "text": chunk["text"]
                        })

                elif chunk["type"] == "token":
                    # Send individual token for real-time display
                    await websocket.send_json({
                        "type": "token",
                        "content": chunk["text"]
                    })

                elif chunk["type"] == "done":
                    await websocket.send_json({"type": "done"})
                    break

                elif chunk["type"] == "error":
                    await websocket.send_json({
                        "type": "error",
                        "message": chunk["message"]
                    })
                    break

        except Exception as e:
            logger.error(f"Chat handler error: {e}", exc_info=True)
            await websocket.send_json({
                "type": "error",
                "message": f"Chat processing failed: {str(e)}"
            })


class TTSTestHandler(BaseHandler):
    """Handle TTS test messages"""

    async def handle(self, websocket: WebSocket, data: Dict[str, Any]):
        """Process TTS test request"""
        try:
            # Validate message
            msg = TTSTestMessage(**data)

            logger.info(f"Testing TTS: model={msg.model}, voice={msg.voice}")

            # Handle F5-TTS with reference audio
            if msg.model == "f5-tts" and msg.ref_audio:
                await self._handle_f5_tts_test(websocket, msg)
            else:
                # Standard TTS test (Kokoro, etc.)
                await self._handle_standard_tts_test(websocket, msg)

        except Exception as e:
            logger.error(f"TTS test handler error: {e}", exc_info=True)
            await websocket.send_json({
                "type": "error",
                "message": f"TTS test failed: {str(e)}"
            })

    async def _handle_f5_tts_test(self, websocket: WebSocket, msg: TTSTestMessage):
        """Handle F5-TTS test with reference audio"""
        ref_audio_path = None
        try:
            # Save reference audio to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                audio_data = base64.b64decode(msg.ref_audio)
                tmp_file.write(audio_data)
                ref_audio_path = tmp_file.name

            # Call F5-TTS
            from backend.f5_tts_client import call_f5_tts

            logger.info("F5-TTS: Generating with reference audio")
            audio_data = await call_f5_tts(msg.text, ref_audio_path, msg.ref_text or "")

            if audio_data:
                audio_b64 = base64.b64encode(audio_data).decode()
                await websocket.send_json({
                    "type": "audio",
                    "data": audio_b64,
                    "text": msg.text
                })
                logger.info("F5-TTS: Audio sent successfully")
            else:
                # Fallback to Kokoro
                logger.warning("F5-TTS failed, using Kokoro fallback")
                audio_data = await self.chat_service.generate_tts(
                    msg.text,
                    "af_aoede",
                    "kokoro"
                )
                if audio_data:
                    audio_b64 = base64.b64encode(audio_data).decode()
                    await websocket.send_json({
                        "type": "audio",
                        "data": audio_b64,
                        "text": msg.text
                    })

        except Exception as e:
            logger.error(f"F5-TTS test error: {e}")
            await websocket.send_json({
                "type": "error",
                "message": f"F5-TTS generation failed: {str(e)}"
            })
        finally:
            # Clean up temp file
            if ref_audio_path and os.path.exists(ref_audio_path):
                os.unlink(ref_audio_path)

    async def _handle_standard_tts_test(self, websocket: WebSocket, msg: TTSTestMessage):
        """Handle standard TTS test"""
        audio_data = await self.chat_service.generate_tts(
            msg.text,
            msg.voice,
            msg.model
        )

        if audio_data:
            audio_b64 = base64.b64encode(audio_data).decode()
            await websocket.send_json({
                "type": "audio",
                "data": audio_b64,
                "text": msg.text
            })
        else:
            await websocket.send_json({
                "type": "error",
                "message": "TTS generation failed"
            })


class F5ReferenceHandler(BaseHandler):
    """Handle F5-TTS reference audio uploads"""

    async def handle(self, websocket: WebSocket, data: Dict[str, Any]):
        """Save F5-TTS reference audio for chat use"""
        try:
            # Validate message
            msg = F5ReferenceMessage(**data)

            # Create reference audio directory
            ref_dir = settings.reference_audio_dir
            ref_dir.mkdir(parents=True, exist_ok=True)

            # Save as default reference
            default_ref_path = ref_dir / "default_reference.wav"
            audio_data = base64.b64decode(msg.ref_audio)

            with open(default_ref_path, "wb") as f:
                f.write(audio_data)

            # Save reference text
            if msg.ref_text:
                with open(ref_dir / "default_reference.txt", "w") as f:
                    f.write(msg.ref_text)

            logger.info("F5-TTS reference audio saved for chat use")
            await websocket.send_json({
                "type": "f5_reference_saved",
                "success": True
            })

        except Exception as e:
            logger.error(f"F5 reference handler error: {e}", exc_info=True)
            await websocket.send_json({
                "type": "error",
                "message": f"Failed to save reference audio: {str(e)}"
            })


class PingHandler(BaseHandler):
    """Handle ping/pong messages"""

    async def handle(self, websocket: WebSocket, data: Dict[str, Any]):
        """Respond to ping"""
        await websocket.send_json({"type": "pong"})


def create_handlers(chat_service):
    """Create all WebSocket handlers"""
    return {
        "chat": ChatHandler(chat_service),
        "tts_test": TTSTestHandler(chat_service),
        "set_f5_reference": F5ReferenceHandler(chat_service),
        "ping": PingHandler(chat_service)
    }
