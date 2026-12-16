from django.conf import settings
from google import genai
from httpx2 import TimeoutException, NetworkError

from executions.services import RunError, TemporaryError


def generate(prompt, schema, timeout):
    try:
        with genai.Client(api_key=settings.GEMINI_API_KEY, http_options={
            "timeout": int(timeout * 1000), "retry_options": {"attempts": 1},
        }) as client:
            return client.interactions.create(
                model=settings.GEMINI_MODEL, input=prompt, store=False,
                automatic_continuation=False, timeout=timeout,
                generation_config={"max_output_tokens": settings.MAX_AI_OUTPUT_TOKENS},
                response_format={"type": "text", "mime_type": "application/json", "schema": schema},
            )
    except (TimeoutError, TimeoutException):
        raise TemporaryError("Gemini request timed out.") from None
    except NetworkError:
        raise TemporaryError("Gemini connection failed.") from None
    except Exception as exc:
        code = (getattr(exc, "status_code", None) or getattr(exc, "code", None)
                or getattr(getattr(exc, "response", None), "status_code", None))
        errors = {400: "Check the Gemini key and request configuration.",
                  401: "Gemini authentication failed.", 403: "Gemini access denied.",
                  404: "Gemini model unavailable.", 429: "Gemini rate limit reached.",
                  504: "Gemini request timed out."}
        error = TemporaryError if code in (408, 429, 500, 502, 503, 504) else RunError
        raise error(errors.get(code, "Gemini request failed.")) from None
