"""
Security utilities for file upload validation
"""
from fastapi import UploadFile, HTTPException
from backend.config import settings
import logging

logger = logging.getLogger(__name__)

ALLOWED_AUDIO_TYPES = {
    'audio/wav', 'audio/x-wav',
    'audio/mp3', 'audio/mpeg',
    'audio/ogg', 'audio/opus',
    'audio/webm',
    'audio/flac',
    'audio/aac'
}

ALLOWED_EXTENSIONS = {'.wav', '.mp3', '.ogg', '.webm', '.flac', '.aac', '.opus'}


async def validate_audio_file(file: UploadFile) -> tuple[bool, str]:
    """
    Validate uploaded audio file

    Args:
        file: Uploaded file to validate

    Returns:
        Tuple of (is_valid, error_message)
    """

    # Check file extension
    if file.filename:
        ext = '.' + file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
        if ext not in ALLOWED_EXTENSIONS:
            return False, f"Invalid file extension. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"

    # Check content type
    if file.content_type and file.content_type not in ALLOWED_AUDIO_TYPES:
        logger.warning(f"Suspicious content type: {file.content_type}")
        # Don't reject, but log for monitoring

    # Check file size
    file.file.seek(0, 2)  # Seek to end
    size = file.file.tell()
    file.file.seek(0)  # Reset to beginning

    if size > settings.max_file_size_bytes:
        return False, f"File too large (max {settings.max_file_size_mb}MB)"

    if size == 0:
        return False, "File is empty"

    return True, "OK"


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent directory traversal

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    import re
    from pathlib import Path

    # Get just the filename, no path components
    filename = Path(filename).name

    # Remove any non-alphanumeric characters except . - _
    filename = re.sub(r'[^a-zA-Z0-9._-]', '_', filename)

    # Ensure it has an extension
    if '.' not in filename:
        filename += '.wav'

    return filename
