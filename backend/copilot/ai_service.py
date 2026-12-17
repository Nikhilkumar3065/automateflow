import logging

from django.conf import settings
from google import genai
from google.genai import _interactions_errors as interactions
from httpx2 import TimeoutException, NetworkError

from executions.services import RunError, TemporaryError


logger = logging.getLogger(__name__)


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
    except Exception as exc:
        # SDK exception text and request URLs can contain credentials or prompt data.
        code = getattr(exc, "status_code", None) or getattr(getattr(exc, "response", None), "status_code", None)
        code = code or getattr(exc, "code", None)
        if not isinstance(code, int) or not 100 <= code <= 599:
            code = None
        logger.warning("Gemini request failed: %s, HTTP status %s", type(exc).__name__, code or "unavailable")
        if isinstance(exc, (TimeoutError, TimeoutException, interactions.APITimeoutError)):
            raise TemporaryError("Gemini request timed out.") from None
        if isinstance(exc, (NetworkError, interactions.APIConnectionError)):
            raise TemporaryError("Gemini connection failed.") from None
        if isinstance(exc, interactions.APIResponseValidationError):
            raise RunError("The Gemini SDK could not validate the provider response.") from None
        errors = {400: "Check the Gemini key and request configuration.",
                  401: "Gemini authentication failed.", 403: "Gemini access denied.",
                  404: "Gemini model unavailable.",
                  408: "Gemini request timed out (HTTP 408).",
                  429: "Gemini rate limit or quota reached (HTTP 429). Check usage before retrying.",
                  500: "Gemini reported an internal error (HTTP 500). Try again later.",
                  502: "Gemini gateway error (HTTP 502). Try again later.",
                  503: "Gemini is temporarily unavailable (HTTP 503). Try again later.",
                  504: "Gemini gateway timed out (HTTP 504)."}
        error = TemporaryError if code in (408, 429, 500, 502, 503, 504) else RunError
        fallback = f"Gemini request failed (HTTP {code})." if code else "Gemini request failed. Check the server log."
        raise error(errors.get(code, fallback)) from None
