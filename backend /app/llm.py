"""All LLM access lives in this file, so swapping providers means editing only this file."""
import os
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import ValidationError

from app.prompts import build_parse_system, build_parse_user, build_retry_suffix
from app.schemas import Resume

load_dotenv()

MAX_PARSE_ATTEMPTS = 2


class LLMError(Exception):
    """Raised when the LLM call fails or returns unusable output."""


@lru_cache(maxsize=1)
def _get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMError("GEMINI_API_KEY is not set. Add it to backend/.env")
    return genai.Client(api_key=api_key)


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
    model = os.getenv("LLM_MODEL")
    if not model:
        raise LLMError("LLM_MODEL is not set. Add it to backend/.env")

    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        response_mime_type="application/json" if json_mode else None,
    )

    try:
        response = _get_client().models.generate_content(
            model=model, contents=user, config=config
        )
    except LLMError:
        raise
    except Exception as e:
        raise LLMError(f"LLM request failed: {e}") from e

    text = response.text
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
