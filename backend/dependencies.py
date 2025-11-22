"""
FastAPI dependencies for dependency injection
"""
from fastapi import Depends
from typing import Annotated
import logging

logger = logging.getLogger(__name__)

# Global service instance (will be set in main.py)
_chat_service = None


def set_chat_service(service):
    """Set the global chat service instance"""
    global _chat_service
    _chat_service = service


async def get_chat_service():
    """Dependency for ChatService"""
    if _chat_service is None:
        raise RuntimeError("ChatService not initialized")
    return _chat_service


# Type alias for dependency injection
ChatServiceDep = Annotated[object, Depends(get_chat_service)]
