from app import llm
from app.generate import (
    SiteParseError,
    ensure_css_link,
    parse_site_reply,
    sanitize_html,
)
from app.prompts import (
    build_edit_retry_suffix,
    build_edit_system,
    build_edit_user,
)

MAX_ATTEMPTS = 2


def edit_site(html: str, css: str, instruction: str) -> dict:
    """Apply a natural-language edit instruction to existing HTML and CSS."""
    clean_instruction = instruction.strip()
    if not clean_instruction:
        raise ValueError("Edit instruction cannot be empty.")

    system = build_edit_system()
    user = build_edit_user(html, css, clean_instruction)
    last_error = ""

    for attempt in range(MAX_ATTEMPTS):
        prompt = user if attempt == 0 else user + build_edit_retry_suffix(last_error)

        # Lower temperature (0.3) than generate_site (0.6) so edits stay focused
        reply = llm.call_llm(system, prompt, temperature=0.3)

        try:
            new_html, new_css = parse_site_reply(reply)
        except SiteParseError as exc:
            last_error = str(exc)
            continue

        new_html = ensure_css_link(new_html)
        new_html, warnings = sanitize_html(new_html)

        return {
            "html": new_html,
            "css": new_css,
            "warnings": warnings,
        }

    raise llm.LLMError(f"Failed to parse edited site after {MAX_ATTEMPTS} attempts: {last_error}")