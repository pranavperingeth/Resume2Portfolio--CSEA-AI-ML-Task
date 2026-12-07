import sys
import webbrowser
from pathlib import Path

from dotenv import load_dotenv

from app.edit import edit_site

load_dotenv()

SITE_DIR = Path("site_ai")
HTML_PATH = SITE_DIR / "index.html"
CSS_PATH = SITE_DIR / "style.css"


def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python -m app.try_edit "your edit instruction"')
        sys.exit(1)

    if not HTML_PATH.exists() or not CSS_PATH.exists():
        print(f"Missing files in {SITE_DIR.resolve()}. Run try_generate first.")
        sys.exit(1)

    instruction = " ".join(sys.argv[1:])
    current_html = HTML_PATH.read_text(encoding="utf-8")
    current_css = CSS_PATH.read_text(encoding="utf-8")

    print(f"Applying edit: {instruction}")
    result = edit_site(current_html, current_css, instruction)

    HTML_PATH.write_text(result["html"], encoding="utf-8")
    CSS_PATH.write_text(result["css"], encoding="utf-8")

    for warning in result["warnings"]:
        print(f"WARNING: {warning}")

    abs_html = HTML_PATH.resolve()
    print(f"Updated: {abs_html}")
    webbrowser.open(abs_html.as_uri())


if __name__ == "__main__":
    main()