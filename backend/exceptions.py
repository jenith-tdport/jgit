"""
Custom exceptions for the Brain application
"""


class BrainException(Exception):
    """Base exception for Brain application"""
    pass


class TTSError(BrainException):
    """TTS generation failed"""
    pass


class OllamaError(BrainException):
    """Ollama service error"""
    pass


class AudioFileError(BrainException):
    """Audio file processing error"""
    pass


class ValidationError(BrainException):
    """Input validation error"""
    pass
