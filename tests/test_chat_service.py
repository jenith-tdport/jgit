"""
Unit tests for ChatService
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from backend.main import ChatService
from backend.config import settings
from backend.exceptions import TTSError


@pytest.fixture
async def chat_service():
    """Create a ChatService instance for testing"""
    service = ChatService()
    yield service
    await service.close()


class TestChatService:
    """Test suite for ChatService"""

    def test_initialization(self, chat_service):
        """Test ChatService initializes correctly"""
        assert chat_service.http_client is not None
        assert chat_service._sentence_boundary_pattern is not None

    def test_sentence_boundary_detection(self, chat_service):
        """Test sentence boundary detection"""
        # Test positive cases
        assert chat_service.is_sentence_boundary("Hello world.")
        assert chat_service.is_sentence_boundary("How are you?")
        assert chat_service.is_sentence_boundary("Amazing!")
        assert chat_service.is_sentence_boundary("End of sentence. ")

        # Test negative cases
        assert not chat_service.is_sentence_boundary("Hello world")
        assert not chat_service.is_sentence_boundary("In progress,")
        assert not chat_service.is_sentence_boundary("Incomplete")
        assert not chat_service.is_sentence_boundary("Mr. Smith")

    def test_sentence_boundary_with_whitespace(self, chat_service):
        """Test sentence boundary with various whitespace"""
        assert chat_service.is_sentence_boundary("Text.   ")
        assert chat_service.is_sentence_boundary("Text?\n")
        assert chat_service.is_sentence_boundary("Text!\t")

    @pytest.mark.asyncio
    async def test_resource_cleanup(self):
        """Test that resources are properly cleaned up"""
        service = ChatService()
        assert not service.http_client.is_closed

        await service.close()
        assert service.http_client.is_closed

    @pytest.mark.asyncio
    async def test_generate_tts_with_invalid_model(self, chat_service):
        """Test TTS generation with invalid model falls back gracefully"""
        # This should not raise an exception but fall back to Kokoro
        # We're not actually calling external services, just testing the logic
        with patch.object(chat_service.http_client, 'post', new_callable=AsyncMock) as mock_post:
            mock_response = Mock()
            mock_response.content = b'fake_audio_data'
            mock_response.raise_for_status = Mock()
            mock_post.return_value = mock_response

            result = await chat_service.generate_tts(
                "test text",
                model="unknown_model"
            )

            # Should have called with the unknown model (which then uses Kokoro API)
            assert mock_post.called

    @pytest.mark.asyncio
    async def test_stream_llm_response_error_handling(self, chat_service):
        """Test LLM streaming handles errors gracefully"""
        with patch.object(chat_service.http_client, 'stream') as mock_stream:
            # Simulate connection error
            mock_stream.side_effect = Exception("Connection failed")

            chunks = []
            async for chunk in chat_service.stream_llm_response("test message"):
                chunks.append(chunk)

            # Should yield error message
            assert len(chunks) == 1
            assert chunks[0]["type"] == "error"
            assert "error" in chunks[0]["message"].lower()


class TestSentenceBoundaries:
    """Dedicated tests for sentence boundary edge cases"""

    @pytest.fixture
    def service(self):
        """Create service for sentence boundary tests"""
        return ChatService()

    def test_multiple_punctuation(self, service):
        """Test multiple punctuation marks"""
        assert service.is_sentence_boundary("What!?")
        assert service.is_sentence_boundary("Really...?")

    def test_abbreviations(self, service):
        """Test abbreviations (should not be sentence boundaries)"""
        assert not service.is_sentence_boundary("Dr.")
        assert not service.is_sentence_boundary("U.S.A.")
        assert not service.is_sentence_boundary("etc.")

    def test_empty_strings(self, service):
        """Test empty and whitespace strings"""
        assert not service.is_sentence_boundary("")
        assert not service.is_sentence_boundary("   ")
        assert not service.is_sentence_boundary("\n")

    def test_numbers_with_decimals(self, service):
        """Test numbers with decimal points"""
        assert not service.is_sentence_boundary("3.14")
        assert not service.is_sentence_boundary("The value is 2.5")

    @pytest.mark.asyncio
    async def test_cleanup(self, service):
        """Clean up service"""
        await service.close()


class TestConfiguration:
    """Test configuration is loaded correctly"""

    def test_settings_loaded(self):
        """Test that settings are loaded"""
        assert settings.ollama_url is not None
        assert settings.default_llm_model is not None
        assert settings.default_tts_model is not None

    def test_paths_exist(self):
        """Test that required paths exist or can be created"""
        assert settings.reference_audio_dir.exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
