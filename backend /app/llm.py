"""All LLM access lives in this file, so swapping providers means editing only this file."""
import logging
import os
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.prompts import build_parse_system, build_parse_user, build_retry_suffix
from app.schemas import Resume

load_dotenv()

logger = logging.getLogger("resume2portfolio")

MAX_PARSE_ATTEMPTS = 2
DEFAULT_FALLBACK_MODEL = "gemini-3.5-flash-lite"
_TRANSIENT_CODES = {429, 500, 502, 503, 504}


class LLMError(Exception):
    """Raised when the LLM call fails or returns unusable output."""


@lru_cache(maxsize=1)
def _get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMError("GEMINI_API_KEY is not set. Add it to backend/.env")
    return genai.Client(api_key=api_key)


def _candidate_models() -> list[str]:
    primary = os.getenv("LLM_MODEL")
    if not primary:
        raise LLMError("LLM_MODEL is not set. Add it to backend/.env")
    fallback = os.getenv("LLM_FALLBACK_MODEL", DEFAULT_FALLBACK_MODEL).strip()
    if fallback and fallback != primary:
        return [primary, fallback]
    return [primary]


def call_llm(
    system: str,
    user: str,
    json_mode: bool = False,
    temperature: float = 0.2,
) -> str:
    """Send one request to the model and return its reply as text.

    system:    instructions (who the model is, the rules)
    user:      the actual input
    json_mode: if True, ask the API to return valid JSON only
    temperature: low = more predictable, which is what we want for extraction
    """
    models = _candidate_models()

    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        response_mime_type="application/json" if json_mode else None,
    )

    response = None
    for idx, model in enumerate(models):
        has_next = idx + 1 < len(models)
        try:
            response = _get_client().models.generate_content(
                model=model, contents=user, config=config
            )
            break
        except LLMError:
            raise
        except errors.APIError as e:
            if has_next and e.code in _TRANSIENT_CODES:
                logger.warning(
                    "Model %s returned %s; falling back to %s",
                    model,
                    e.code,
                    models[idx + 1],
                )
                continue
            raise LLMError(f"LLM request failed: {e}") from e
        except Exception as e:
            raise LLMError(f"LLM request failed: {e}") from e

    text = response.text if response else None
    if not text:
        raise LLMError("The model returned an empty reply.")
    return text


def _strip_fences(text: str) -> str:
    """Models sometimes wrap JSON in ```json ... ``` even when told not to."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    return text.strip()


def parse_resume(resume_text: str) -> Resume:
    """Resume text -> validated Resume object (retries once on bad output)."""
    system = build_parse_system()
    base_user = build_parse_user(resume_text)

    user = base_user
    last_error = "unknown error"
    for _ in range(MAX_PARSE_ATTEMPTS):
        raw = call_llm(system, user, json_mode=True)
        try:
            return Resume.model_validate_json(_strip_fences(raw))
        except ValidationError as e:
            last_error = str(e)
            user = base_user + build_retry_suffix(raw, last_error)

    raise LLMError(
        f"Model output failed validation after {MAX_PARSE_ATTEMPTS} attempts: {last_error}"
    )
