"""Phase 3B: Resume JSON -> HTML + CSS written by the LLM.

The model's output is treated as untrusted: we parse it strictly, strip anything
dangerous, and check that it did not drop or invent content.
"""
import html as html_lib
import re

from app import llm
from app.prompts import (
    build_generate_retry_suffix,
    build_generate_system,
    build_generate_user,
)
from app.schemas import Resume

CSS_LINK = '<link rel="stylesheet" href="style.css">'
MAX_GENERATE_ATTEMPTS = 2  # first try + one retry


class SiteParseError(Exception):
    """The model's reply did not contain usable html and css blocks."""


# ---------------------------------------------------------------- parsing ---
_FENCE = re.compile(r"```([A-Za-z]*)[^\n]*\n(.*?)```", re.DOTALL)
_STYLE_TAG = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.DOTALL | re.IGNORECASE)


def parse_site_reply(text: str) -> tuple[str, str]:
    """Pull the html block and the css block out of the model's reply."""
    blocks: dict[str, str] = {}
    for lang, body in _FENCE.findall(text):
        lang = lang.lower()
        if lang in ("html", "css") and lang not in blocks:
            blocks[lang] = body.strip()

    html = blocks.get("html")
    css = blocks.get("css")
    if not html:
        raise SiteParseError(
            "No ```html block found (the reply may have been cut off)."
        )

    # Fallback: the model put the CSS in a <style> tag instead of a css block.
    if not css:
        styles = _STYLE_TAG.findall(html)
        if styles:
            css = "\n".join(s.strip() for s in styles)
            html = _STYLE_TAG.sub("", html)
    if not css:
        raise SiteParseError("No ```css block found.")
    return html, css


def ensure_css_link(html: str) -> str:
    """Make sure the page links style.css (the editor/preview rely on it)."""
    if re.search(r"""href\s*=\s*["']style\.css["']""", html, re.IGNORECASE):
        return html
    if re.search(r"</head\s*>", html, re.IGNORECASE):
        return re.sub(r"</head\s*>", f"  {CSS_LINK}\n</head>", html, count=1, flags=re.IGNORECASE)
    return CSS_LINK + "\n" + html


# ----------------------------------------------------------- sanitizing ---
_SCRIPT = re.compile(r"<script\b.*?</script\s*>", re.DOTALL | re.IGNORECASE)
_SCRIPT_OPEN = re.compile(r"<script\b[^>]*>", re.IGNORECASE)
_EMBED = re.compile(r"<(iframe|object|embed)\b.*?</\1\s*>", re.DOTALL | re.IGNORECASE)
_EMBED_OPEN = re.compile(r"<(?:iframe|object|embed)\b[^>]*>", re.IGNORECASE)
_HANDLER = re.compile(r"""\s+on[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", re.IGNORECASE)
_JS_URL = re.compile(r"""(href|src)\s*=\s*(["'])\s*javascript:.*?\2""", re.IGNORECASE | re.DOTALL)
_LINK_TAG = re.compile(r"<link\b[^>]*>", re.IGNORECASE)


def sanitize_html(html: str) -> tuple[str, list[str]]:
    """Strip scripts, inline event handlers, javascript: URLs, embeds and
    external <link> tags. Returns (clean_html, list_of_what_was_removed).

    This is defence in depth, NOT a complete sanitizer (regexes cannot fully
    parse HTML). The real security boundary is the sandboxed iframe.
    """
    removed: list[str] = []

    def strip(pattern, replacement, label, text):
        new, n = pattern.subn(replacement, text)
        if n:
            removed.append(f"{label} (x{n})")
        return new

    html = strip(_SCRIPT, "", "removed <script> blocks", html)
    html = strip(_SCRIPT_OPEN, "", "removed stray <script> tags", html)
    html = strip(_EMBED, "", "removed iframe/object/embed", html)
    html = strip(_EMBED_OPEN, "", "removed stray iframe/object/embed tags", html)
    html = strip(_HANDLER, "", "removed inline event handlers", html)
    html = strip(_JS_URL, r"\1=\2#\2", "neutralised javascript: links", html)

    def drop_external_link(m: re.Match) -> str:
        tag = m.group(0)
        if re.search(r"""href\s*=\s*["']style\.css["']""", tag, re.IGNORECASE):
            return tag
        removed.append("removed external <link> tag")
        return ""

    html = _LINK_TAG.sub(drop_external_link, html)
    return html, removed


# ------------------------------------------------------ faithfulness check ---
def visible_text(html: str) -> str:
    """Rough 'what a visitor can read' text: no tags, entities decoded."""
    html = re.sub(r"<(script|style)\b.*?</\1\s*>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r"<[^>]+>", " ", html)
    return _norm(html_lib.unescape(html))


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().casefold()


def check_faithfulness(resume: Resume, html: str) -> list[str]:
    """List important items from the JSON that are missing from the page.

    Catches dropped content. (Invented content is harder to detect, so keep
    eyeballing the output too.) Long free-text fields are skipped on purpose:
    a model may legitimately shorten them, which would cause false alarms.
    """
    text = visible_text(html)
    anchors = html.casefold()  # for the email, which may only be inside a href
    missing: list[str] = []

    def need(kind: str, value: str | None) -> None:
        if value and _norm(value) not in text:
            missing.append(f"{kind} '{value}'")

    need("name", resume.name)
    for p in resume.projects:
        need("project", p.title)
    for e in resume.experience:
        need("company", e.company)
    for ed in resume.education:
        need("institution", ed.institution)
    for c in resume.certifications:
        need("certification", c.name)
    for skill in resume.skills:
        need("skill", skill)
    if resume.contact.email and resume.contact.email.casefold() not in anchors:
        missing.append(f"email '{resume.contact.email}'")
    return missing


# --------------------------------------------------------------- the job ---
def generate_site(resume: Resume, style: str | None = None) -> dict:
    """Resume -> {"html", "css", "warnings"} using the LLM.

    Retries once if the reply cannot be parsed or leaves out content.
    """
    system = build_generate_system()
    base_user = build_generate_user(resume, style)
    user = base_user
    best = None  # (html, css, removed, missing)
    last_problem = "unknown error"

    for _ in range(MAX_GENERATE_ATTEMPTS):
        raw = llm.call_llm(system, user, temperature=0.6)
        try:
            html, css = parse_site_reply(raw)
        except SiteParseError as e:
            last_problem = str(e)
            user = base_user + build_generate_retry_suffix([last_problem])
            continue

        html, removed = sanitize_html(ensure_css_link(html))
        missing = check_faithfulness(resume, html)
        best = (html, css, removed, missing)
        if not missing:
            break
        user = base_user + build_generate_retry_suffix(
            [f"Missing from the page: {m}" for m in missing]
        )

    if best is None:
        raise llm.LLMError(f"Could not generate a website: {last_problem}")

    html, css, removed, missing = best
    warnings = [f"Security clean-up: {r}" for r in removed]
    warnings += [f"Missing from the page: {m}" for m in missing]
    return {"html": html, "css": css, "warnings": warnings}
