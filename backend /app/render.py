"""JSON (Resume) -> HTML + CSS using a Jinja2 template. No LLM involved."""
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from app.schemas import Resume

TEMPLATE_DIR = Path(__file__).parent / "templates"
CSS_LINK_TAG = '<link rel="stylesheet" href="style.css">'


def _href(url: str | None) -> str:
    """Make a resume link safe to put in href="...".

    Resume text is untrusted. A value like "javascript:alert(1)" must never
    become a clickable link, so only http(s), mailto and tel are allowed.
    """
    if not url:
        return "#"
    url = url.strip()
    low = url.lower()
    if low.startswith(("http://", "https://", "mailto:", "tel:")):
        return url
    if ":" in url.split("/")[0]:       # some other scheme (javascript:, data:, ...)
        return "#"
    return "https://" + url            # "github.com/me" -> "https://github.com/me"


def _pretty_url(url: str | None) -> str:
    """Shorten a URL for display: https://github.com/me -> github.com/me"""
    if not url:
        return ""
    for prefix in ("https://", "http://"):
        if url.startswith(prefix):
            url = url[len(prefix):]
    return url.rstrip("/")


# autoescape=True turns characters like < > & " into harmless text, so a resume
# that contains <script> cannot inject code into the generated page.
_env = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)
_env.filters["href"] = _href
_env.filters["pretty_url"] = _pretty_url


def render_site(resume: Resume) -> dict[str, str]:
    """Return {"html": ..., "css": ...} for the given resume."""
    c = resume.contact

    # (label, url) buttons for the hero section; skip anything missing
    links = []
    if c.email:
        links.append(("Email", f"mailto:{c.email}"))
    if c.github:
        links.append(("GitHub", c.github))
    if c.linkedin:
        links.append(("LinkedIn", c.linkedin))
    if c.website:
        links.append(("Website", c.website))

    meta = [x for x in (c.location, c.phone) if x]

    # Only list a section in the nav if it will actually be rendered
    candidates = [
        ("skills", "Skills", resume.skills),
        ("projects", "Projects", resume.projects),
        ("experience", "Experience", resume.experience),
        ("education", "Education", resume.education),
        ("achievements", "Achievements", resume.achievements),
        ("certifications", "Certifications", resume.certifications),
    ]
    sections = [(id_, label) for id_, label, items in candidates if items]

    html = _env.get_template("portfolio.html").render(
        r=resume, links=links, meta=meta, sections=sections
    )
    css = (TEMPLATE_DIR / "style.css").read_text(encoding="utf-8")
    return {"html": html, "css": css}


def inline_css(html: str, css: str) -> str:
    """Swap the <link> tag for a <style> block: one self-contained page,
    which is what an iframe preview (srcDoc) needs."""
    return html.replace(CSS_LINK_TAG, f"<style>\n{css}\n</style>")
