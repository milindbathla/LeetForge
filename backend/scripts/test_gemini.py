"""Diagnostic script for verifying live Gemini model structured output.

Important:
This diagnostic is intended for manual, explicit execution by a developer.
It is never executed during automated tests or application startup.
"""

import sys
from pathlib import Path

# Ensure backend root is on sys.path when executed directly
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.config import get_settings
from app.llm.client import get_structured_llm
from app.llm.schemas import DiagnosticResponse


def run_diagnostic() -> int:
    """Run live diagnostic check with Google Gemini."""
    print("=" * 60)
    print("LeetForge Phase 1 -- Google Gemini Diagnostic Check")
    print("=" * 60)

    settings = get_settings()

    if not settings.gemini_api_key or not settings.gemini_api_key.get_secret_value().strip():
        print("[INFO] Live connectivity was not verified: GEMINI_API_KEY is not configured.")
        print("       To test live model connectivity:")
        print("       1. Obtain an API key from Google AI Studio (https://aistudio.google.com/).")
        print("       2. Add GEMINI_API_KEY=<your_key> to .env or export it in your shell.")
        print("       3. Re-run: python scripts/test_gemini.py")
        print("=" * 60)
        return 0

    print(f"Target Model: {settings.gemini_model}")
    print(f"Environment:  {settings.app_env}")
    print("Requesting structured diagnostic response from Gemini...")

    try:
        structured_llm = get_structured_llm(
            schema=DiagnosticResponse,
            settings=settings,
        )

        result: DiagnosticResponse = structured_llm.invoke(
            "Perform a diagnostic self-check. Set status to 'ready' and provide a brief confirmation message."
        )

        print("\n[SUCCESS] Live Gemini structured-output verification SUCCEEDED!")
        print(f"         Status:  {result.status}")
        print(f"         Message: {result.message}")
        print("=" * 60)
        return 0

    except Exception as exc:
        print(f"\n[ERROR] Live Gemini diagnostic FAILED: {exc}")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(run_diagnostic())
