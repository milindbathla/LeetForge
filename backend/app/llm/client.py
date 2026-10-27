"""LangChain Google Gemini client adapter and factory."""

from typing import Any, TypeVar

from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.config import Settings, get_settings

T = TypeVar("T", bound=BaseModel)


# Application-level generation parameters that must never be forwarded to ChatGoogleGenerativeAI constructor
APPLICATION_KWARGS = {"target_ai_cases", "count", "problem", "max_attempts"}


def get_gemini_client(
    settings: Settings | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    max_retries: int = 2,
    **kwargs: Any,
) -> ChatGoogleGenerativeAI:
    """Initialize and return a LangChain ChatGoogleGenerativeAI instance.

    Args:
        settings: Application settings instance. If None, loaded from environment.
        model: Optional model override. Defaults to settings.gemini_model.
        temperature: Sampling temperature (default 0.2 for algorithmic precision).
        max_retries: Maximum automatic retries on transient errors.
        **kwargs: Additional parameters forwarded to ChatGoogleGenerativeAI.

    Returns:
        ChatGoogleGenerativeAI: Configured LangChain model adapter.

    Raises:
        ValueError: If GEMINI_API_KEY is not configured.
    """
    cfg = settings or get_settings()
    api_key = cfg.require_gemini_api_key()
    model_name = model or cfg.gemini_model

    # Exclude application parameters from reaching the model constructor
    model_kwargs = {k: v for k, v in kwargs.items() if k not in APPLICATION_KWARGS}

    return ChatGoogleGenerativeAI(
        model=model_name,
        api_key=api_key,
        temperature=temperature,
        max_retries=max_retries,
        **model_kwargs,
    )


def get_structured_llm(
    schema: type[T],
    settings: Settings | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    **kwargs: Any,
) -> Runnable:
    """Return a LangChain Runnable configured to produce Pydantic structured output.

    Args:
        schema: Target Pydantic model subclass for validation.
        settings: Application settings instance.
        model: Optional model identifier override.
        temperature: Sampling temperature.
        **kwargs: Additional kwargs passed to get_gemini_client.

    Returns:
        Runnable: Structured runnable validating responses against the Pydantic schema.
    """
    client = get_gemini_client(
        settings=settings,
        model=model,
        temperature=temperature,
        **kwargs,
    )
    return client.with_structured_output(schema)
