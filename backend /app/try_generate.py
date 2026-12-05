"""LLM-generated website from a Resume JSON file:
   python -m app.try_generate out.json
   python -m app.try_generate out.json "dark theme with purple accents, minimal hero"
Writes site_ai/index.html and site_ai/style.css, then opens the page in your browser.
(The Jinja2 baseline from try_render lives in site/, a different folder.)"""
import sys
import webbrowser
from pathlib import Path

from app.generate import generate_site
from app.schemas import Resume

if len(sys.argv) not in (2, 3):
    sys.exit('usage: python -m app.try_generate out.json ["design brief"]')

resume = Resume.model_validate_json(Path(sys.argv[1]).read_text(encoding="utf-8"))
style = sys.argv[2] if len(sys.argv) == 3 else None
print("Design brief:", style or "(none, using the default)")

site = generate_site(resume, style)

out = Path("site_ai")
out.mkdir(exist_ok=True)
index = out / "index.html"
(index).write_text(site["html"], encoding="utf-8")
(out / "style.css").write_text(site["css"], encoding="utf-8")

print("Wrote:", index.resolve())
for w in site["warnings"]:
    print("WARNING:", w)

webbrowser.open(index.resolve().as_uri())
