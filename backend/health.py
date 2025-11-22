"""
Health check monitoring for external services
"""
import httpx
import logging
from datetime import datetime
from typing import Dict, Any
from backend.config import settings

logger = logging.getLogger(__name__)


class HealthChecker:
    """Monitor health of external services"""

    def __init__(self):
        self.timeout = 5.0

    async def check_ollama(self) -> Dict[str, Any]:
        """Check Ollama service health"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                start_time = datetime.now()
                response = await client.get(f"{settings.ollama_url}/api/tags")
                elapsed_ms = (datetime.now() - start_time).total_seconds() * 1000

                if response.status_code == 200:
                    data = response.json()
                    models = [m["name"] for m in data.get("models", [])]
                    return {
                        "status": "healthy",
                        "response_time_ms": round(elapsed_ms, 2),
                        "models_available": len(models),
                        "models": models[:5]  # First 5 models
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "error": f"HTTP {response.status_code}",
                        "response_time_ms": round(elapsed_ms, 2)
                    }
        except httpx.TimeoutException:
            return {
                "status": "unhealthy",
                "error": "Connection timeout"
            }
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }

    async def check_tts_webui(self) -> Dict[str, Any]:
        """Check TTS-WebUI service health"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                start_time = datetime.now()

                # Try OpenAI API endpoint
                response = await client.get(f"{settings.tts_webui_url}/v1/models")
                elapsed_ms = (datetime.now() - start_time).total_seconds() * 1000

                if response.status_code == 200:
                    return {
                        "status": "healthy",
                        "response_time_ms": round(elapsed_ms, 2),
                        "endpoint": "OpenAI API"
                    }
                else:
                    return {
                        "status": "degraded",
                        "warning": f"API returned {response.status_code}",
                        "response_time_ms": round(elapsed_ms, 2)
                    }
        except Exception as e:
            logger.error(f"TTS-WebUI health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }

    async def check_f5_tts_gradio(self) -> Dict[str, Any]:
        """Check F5-TTS Gradio service health"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                start_time = datetime.now()
                response = await client.get(settings.tts_webui_gradio_url)
                elapsed_ms = (datetime.now() - start_time).total_seconds() * 1000

                if response.status_code == 200:
                    return {
                        "status": "healthy",
                        "response_time_ms": round(elapsed_ms, 2)
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "error": f"HTTP {response.status_code}"
                    }
        except Exception as e:
            logger.warning(f"F5-TTS Gradio not available: {e}")
            return {
                "status": "unavailable",
                "note": "F5-TTS is optional, will fallback to Kokoro"
            }

    async def check_all(self) -> Dict[str, Any]:
        """Check all services"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "services": {
                "ollama": await self.check_ollama(),
                "tts_webui": await self.check_tts_webui(),
                "f5_tts_gradio": await self.check_f5_tts_gradio()
            },
            "config": {
                "default_llm_model": settings.default_llm_model,
                "default_tts_model": settings.default_tts_model,
                "default_tts_voice": settings.default_tts_voice
            }
        }

    def is_healthy(self, health_data: Dict[str, Any]) -> bool:
        """Check if critical services are healthy"""
        services = health_data.get("services", {})

        # Ollama is critical
        ollama_healthy = services.get("ollama", {}).get("status") == "healthy"

        # TTS-WebUI is critical
        tts_healthy = services.get("tts_webui", {}).get("status") in ["healthy", "degraded"]

        # F5-TTS is optional
        return ollama_healthy and tts_healthy


# Global health checker instance
health_checker = HealthChecker()
