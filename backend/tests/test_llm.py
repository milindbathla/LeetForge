"""Tests for LangChain Google Gemini integration and structured outputs (Test Group C).

All tests in this module run offline using mocks and dependency injection.
Zero real Gemini API or network requests are executed.
"""

from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.llm.client import get_gemini_client, get_structured_llm
from app.llm.schemas import DiagnosticResponse


def test_model_initialization_with_configured_model() -> None:
    """Verify that get_gemini_client uses the model specified in Settings."""
    settings = Settings(
        gemini_api_key="test-api-key",
        gemini_model="gemini-2.0-flash",
        _env_file=None,
    )
    client = get_gemini_client(settings=settings)

    assert client.model == "gemini-2.0-flash"
    assert client.temperature == 0.2


def test_model_initialization_with_explicit_override() -> None:
    """Verify that an explicit model argument overrides the configured model."""
    settings = Settings(
        gemini_api_key="test-api-key",
        gemini_model="gemini-2.5-flash",
        _env_file=None,
    )
    client = get_gemini_client(settings=settings, model="gemini-1.5-pro", temperature=0.7)

    assert client.model == "gemini-1.5-pro"
    assert client.temperature == 0.7


def test_model_initialization_raises_error_without_credentials() -> None:
    """Verify that get_gemini_client raises ValueError when no key is configured."""
    settings = Settings(gemini_api_key=None, _env_file=None)
    with pytest.raises(ValueError, match="GEMINI_API_KEY is not configured"):
        get_gemini_client(settings=settings)


def test_adapter_is_mockable_and_does_not_call_external_api() -> None:
    """Verify that the Gemini client adapter can be mocked seamlessly."""
    with patch("app.llm.client.ChatGoogleGenerativeAI") as mock_chat_cls:
        mock_instance = MagicMock()
        mock_chat_cls.return_value = mock_instance

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        client = get_gemini_client(settings=settings)

        assert client == mock_instance
        mock_chat_cls.assert_called_once()


def test_structured_output_factory_binds_schema() -> None:
    """Verify that get_structured_llm delegates schema binding to with_structured_output."""
    with patch("app.llm.client.ChatGoogleGenerativeAI") as mock_chat_cls:
        mock_client = MagicMock()
        mock_structured_runnable = MagicMock()
        mock_client.with_structured_output.return_value = mock_structured_runnable
        mock_chat_cls.return_value = mock_client

        expected_response = DiagnosticResponse(status="ready", message="Mocked echo response")
        mock_structured_runnable.invoke.return_value = expected_response

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        runnable = get_structured_llm(DiagnosticResponse, settings=settings)
        result = runnable.invoke("Test diagnostic prompt")

        mock_client.with_structured_output.assert_called_once_with(DiagnosticResponse)
        mock_structured_runnable.invoke.assert_called_once_with("Test diagnostic prompt")
        assert isinstance(result, DiagnosticResponse)
        assert result.status == "ready"
        assert result.message == "Mocked echo response"


def test_structured_output_validates_valid_payload() -> None:
    """Verify that valid structured dictionary payload parses into DiagnosticResponse."""
    payload = {"status": "healthy", "message": "Connection verified"}
    validated = DiagnosticResponse.model_validate(payload)

    assert validated.status == "healthy"
    assert validated.message == "Connection verified"


def test_structured_output_rejects_malformed_payload() -> None:
    """Verify that malformed or incomplete payload raises Pydantic ValidationError."""
    invalid_payload = {"unknown_key": "some_value"}

    with pytest.raises(ValidationError) as exc_info:
        DiagnosticResponse.model_validate(invalid_payload)

    errors = exc_info.value.errors()
    missing_fields = {e["loc"][0] for e in errors if e["type"] == "missing"}
    assert "status" in missing_fields
    assert "message" in missing_fields
