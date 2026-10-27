"""Pydantic schemas for LLM inputs and structured outputs."""

from pydantic import BaseModel, ConfigDict, Field


class DiagnosticResponse(BaseModel):
    """Pydantic model used for verifying and validating structured Gemini responses."""

    model_config = ConfigDict(extra="ignore")

    message: str = Field(
        ...,
        description="Diagnostic response message explaining connection status or model echo.",
    )
    status: str = Field(
        ...,
        description="Diagnostic status indicator, typically 'healthy', 'ok', or 'ready'.",
    )
