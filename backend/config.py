"""
Configuration management using Pydantic Settings
"""
from pydantic_settings import BaseSettings
from pydantic import Field, validator
from pathlib import Path
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Ollama Configuration
    ollama_url: str = Field(default="http://localhost:11434", env="OLLAMA_URL")
    default_llm_model: str = Field(default="captaineris-nebula:latest", env="DEFAULT_LLM_MODEL")

    # TTS Configuration
    tts_webui_url: str = Field(default="http://localhost:8881", env="TTS_WEBUI_URL")
    tts_webui_gradio_url: str = Field(default="http://localhost:7771", env="TTS_WEBUI_GRADIO_URL")
    tts_webui_python: str = Field(default="python", env="TTS_WEBUI_PYTHON")
    default_tts_voice: str = Field(default="af_heart", env="DEFAULT_TTS_VOICE")
    default_tts_model: str = Field(default="kokoro", env="DEFAULT_TTS_MODEL")

    # Paths
    base_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent)
    temp_audio_dir: Path = Field(default=Path("/tmp/tts_references"), env="TEMP_AUDIO_DIR")

    # Security
    max_message_length: int = Field(default=10000, env="MAX_MESSAGE_LENGTH")
    max_file_size_mb: int = Field(default=10, env="MAX_FILE_SIZE_MB")
    rate_limit_per_minute: int = Field(default=100, env="RATE_LIMIT_PER_MINUTE")

    # Server
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=6061, env="PORT")
    reload: bool = Field(default=True, env="RELOAD")

    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: str = Field(default="logs/brain.log", env="LOG_FILE")

    @property
    def reference_audio_dir(self) -> Path:
        """Directory for reference audio files"""
        return self.base_dir / "backend" / "reference_audio"

    @property
    def max_file_size_bytes(self) -> int:
        """Max file size in bytes"""
        return self.max_file_size_mb * 1024 * 1024

    @validator('temp_audio_dir', 'base_dir')
    def create_directories(cls, v):
        """Ensure directories exist"""
        if isinstance(v, Path):
            v.mkdir(parents=True, exist_ok=True)
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()

# Ensure reference audio directory exists
settings.reference_audio_dir.mkdir(parents=True, exist_ok=True)

# Ensure logs directory exists
Path(settings.log_file).parent.mkdir(parents=True, exist_ok=True)
