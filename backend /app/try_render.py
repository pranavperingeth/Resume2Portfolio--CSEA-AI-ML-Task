"""Render a Resume JSON file into a website:
   python -m app.try_render samples/sample_resume.json
Writes site/index.html and site/style.css; open site/index.html in a browser."""
import sys
from pathlib import Path

from app.render import render_site
from app.schemas import Resume

if len(sys.argv) != 2:
    sys.exit("usage: python -m app.try_render samples/sample_resume.json")

resume = Resume.model_validate_json(Path(sys.argv[1]).read_text(encoding="utf-8"))
site = render_site(resume)

out = Path("site")
out.mkdir(exist_ok=True)
(out / "index.html").write_text(site["html"], encoding="utf-8")
(out / "style.css").write_text(site["css"], encoding="utf-8")
print("Wrote site/index.html and site/style.css  ->  open site/index.html")
