import os

import django

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "automateflow.settings",
)

django.setup()

from django.conf import settings
from google import genai

from copilot.schemas import ClassificationResult


def main():

    if not settings.GEMINI_API_KEY:
        raise SystemExit(
            "FAIL: Gemini API key is not configured."
        )

    if not settings.GEMINI_MODEL:
        raise SystemExit(
            "FAIL: Gemini model is not configured."
        )

    client = genai.Client(
        api_key=settings.GEMINI_API_KEY
    )

    print("Model:", settings.GEMINI_MODEL)

    try:

        # Test 1: Basic AI response

        print("\n--- Basic AI Response Test ---")

        response = client.interactions.create(
            model=settings.GEMINI_MODEL,
            input=(
                "Reply with exactly this sentence: "
                "AutomateFlow AI is working."
            ),
            store=False,
            generation_config={
                "max_output_tokens": 1024,
            },
        )

        if not response.output_text:
            raise RuntimeError(
                "Empty AI response."
            )

        print("Response:", response.output_text)
        print("PASS: Gemini connection")

        # Test 2: Structured JSON output

        print("\n--- Structured Output Test ---")

        response = client.interactions.create(
            model=settings.GEMINI_MODEL,
            input=(
                "Classify this customer message as "
                "sales, support or spam: "
                "I want to purchase your product."
            ),
            store=False,
            generation_config={
                "max_output_tokens": 1024,
            },
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": (
                    ClassificationResult.model_json_schema()
                ),
            },
        )

        if not response.output_text:
            raise RuntimeError(
                "Empty structured response."
            )

        result = (
            ClassificationResult.model_validate_json(
                response.output_text
            )
        )

        print("Validated output:")
        print(result.model_dump_json(indent=2))

        print("PASS: Structured JSON validation")

        if result.category != "sales":
            raise RuntimeError(
                "Unexpected classification result."
            )

        print("PASS: Classification correctness")

        print("\nAll Gemini tests passed.")

    except Exception as exc:

        print("\nFAIL:", type(exc).__name__)

        code = getattr(exc, "code", None)

        if isinstance(code, int):
            print("API status code:", code)

        raise SystemExit(1) from None

    finally:

        client.close()


if __name__ == "__main__":
    main()