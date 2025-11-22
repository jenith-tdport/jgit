"""
Pydantic models for request/response validation
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, Literal
from backend.config import settings


class WebSocketMessage(BaseModel):
    """Base WebSocket message"""
    type: Literal["chat", "tts_test", "set_f5_reference", "ping"]


class ChatMessage(WebSocketMessage):
    """Chat message from client"""
    type: Literal["chat"]
    message: str = Field(..., min_length=1, max_length=settings.max_message_length)
    model: Optional[str] = None
    voice: Optional[str] = None
    primary_model: Optional[str] = "kokoro"

    @validator('message')
    def validate_message_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty')
        return v.strip()


class TTSTestMessage(WebSocketMessage):
    """TTS test message"""
    type: Literal["tts_test"]
    text: str = Field(..., min_length=1, max_length=1000)
    voice: Optional[str] = None
    model: Optional[str] = "kokoro"
    ref_audio: Optional[str] = None  # Base64 encoded
    ref_text: Optional[str] = None


class F5ReferenceMessage(WebSocketMessage):
    """F5-TTS reference audio upload"""
    type: Literal["set_f5_reference"]
    ref_audio: str = Field(..., min_length=1)  # Base64 encoded
    ref_text: Optional[str] = ""


class PingMessage(WebSocketMessage):
    """Ping message"""
    type: Literal["ping"]


class TTSGenerateRequest(BaseModel):
    """TTS generation request"""
    text: str = Field(..., min_length=1, max_length=5000)
    voice: Optional[str] = None
    model: Optional[str] = None
