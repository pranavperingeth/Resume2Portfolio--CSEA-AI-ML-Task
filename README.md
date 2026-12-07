# Resume2Portfolio

Turn a PDF resume into a personalized, responsive static portfolio website (`index.html` + `style.css`) — then iterate on the design using natural-language chat or edit the code live in Monaco Editor.

---

## Highlights

- **Layout-Aware PDF Extraction:** Uses PyMuPDF (`pymupdf`) with column-aware block ordering so two-column resumes stay in natural reading order.
- **Schema-First Parsing:** Extracts text into a validated Pydantic `Resume` schema (`name`, `headline`, `summary`, `contact`, `education`, `skills`, `projects`, `experience`, `achievements`, `certifications`) before generating any UI.
- **AI Site Generation + Safe Fallback:** Generates semantic, zero-JS HTML & CSS via Gemini (`google-genai`), verifies resume faithfulness (retrying if items are dropped), and falls back cleanly to a Jinja2 baseline template if AI generation fails.
- **Resilient Model Routing:** Automatically falls back from `LLM_MODEL` to `LLM_FALLBACK_MODEL` (defaults to `gemini-3.5-flash-lite`) on transient `429` / `5xx` API errors.
- **Iterative Edit Loop:** Chat instructions modify your existing HTML & CSS (`temperature=0.3`) instead of regenerating the whole site from scratch.
- **Open WebUI-Inspired Studio UI:**
  - **Chat Pane:** Drag-and-drop PDF upload, clickable quick-suggestion chips, animated loading indicator, and an auto-sizing, IME-safe `Enter`-to-send composer.
  - **Artifact Studio:** Switch between **Preview**, **Code**, and **Split** views; test **Desktop / Tablet / Mobile** viewports; edit `index.html` and `style.css` live in **Monaco Editor**; **Undo / Redo** edits; copy code; and export `portfolio.zip`.
- **Defense-in-Depth Security:** Resume data is wrapped in XML-style delimiters inside prompts, generated HTML is sanitized (`<script>`, `<iframe>`, inline event handlers, `javascript:` URLs, and external `<link>` tags stripped), and the live preview runs inside a strict `<iframe sandbox="">`.

---

## Architecture

```mermaid
flowchart LR
    PDF["PDF Resume"] --> Extract["pdf_utils.py\n(PyMuPDF block ordering)"]
    Extract --> Parse["llm.py\n(Resume JSON via Pydantic)"]
    Parse --> Gen["generate.py\n(Gemini HTML + CSS)"]
    Parse -. fallback .-> Render["render.py\n(Jinja2 template)"]
    Gen --> Studio["React + Monaco Studio\n(Sandboxed Preview)"]
    Render --> Studio
    Studio -- "Chat instruction + current code" --> Edit["edit.py\n(Targeted HTML/CSS edit)"]
    Edit --> Studio
    Studio -- "POST /download" --> Zip["portfolio.zip\n(index.html + style.css)"]
```

---

## Project Structure

> **Note:** The backend directory is named `"backend "` (with a trailing space). Always quote the path in shell commands (`cd "backend "`).

```text
resume2portfolio/
├── backend /
│   ├── app/
│   │   ├── main.py            # FastAPI app (/health, /upload, /chat, /download)
│   │   ├── pdf_utils.py       # PDF -> reading-ordered text (extract_text)
│   │   ├── schemas.py         # Resume + API request/response Pydantic models
│   │   ├── llm.py             # Gemini client wrapper, parse_resume, fallback routing
│   │   ├── prompts.py         # Prompt builders for parse, generate, and edit flows
│   │   ├── generate.py        # LLM HTML/CSS generator, sanitizer, faithfulness check
│   │   ├── edit.py            # Targeted natural-language HTML/CSS editor
│   │   ├── render.py          # Deterministic Jinja2 baseline renderer
│   │   ├── templates/         # Baseline portfolio.html + style.css
│   │   ├── try_llm.py         # CLI smoke test for Gemini connectivity
│   │   ├── try_parse.py       # CLI test: PDF -> Resume JSON
│   │   ├── try_render.py      # CLI test: Resume JSON -> Jinja2 site
│   │   ├── try_generate.py    # CLI test: Resume JSON -> AI site
│   │   └── try_edit.py        # CLI test: iterative edit on generated site
│   └── samples/
│       └── sample_resume.json # Sample Resume JSON fixture
├── frontend/
│   ├── index.html
│   ├── package.json           # React 19, Vite, @monaco-editor/react
│   └── src/
│       ├── api.js             # uploadResume, chatEdit, downloadZip
│       ├── App.jsx            # Chat + Artifact Studio workspace
│       └── App.css            # Open WebUI-inspired dark theme styles
├── requirements.txt           # Backend Python dependencies
└── .gitignore
```

---

## Setup & Running Locally

### 1. Backend (FastAPI + Gemini)

Create and activate a virtual environment at the repository root, then install dependencies:

```zsh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend /.env` (ignored by Git):

```env
GEMINI_API_KEY=your_gemini_api_key_here
LLM_MODEL=gemini-3.5-flash-lite
# Optional fallback model used automatically on transient 429/5xx errors:
# LLM_FALLBACK_MODEL=gemini-3.5-flash-lite
```

Start the FastAPI server from `"backend "` (port `8000`):

```zsh
cd "backend "
source ../.venv/bin/activate
uvicorn app.main:app --reload
```

### 2. Frontend (React + Vite + Monaco)

In a second terminal:

```zsh
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## API Endpoints

Interactive API docs are available at **http://127.0.0.1:8000/docs** while the backend is running.

| Method & Path | Request | Response | Description |
| :--- | :--- | :--- | :--- |
| `GET /health` | — | `{"status": "ok"}` | Liveness check |
| `POST /upload` | `multipart/form-data` (`file`, max 5 MB PDF) | `{resume, html, css, warnings}` | Extract PDF, parse to `Resume`, generate portfolio (with Jinja2 fallback) |
| `POST /chat` | `{html, css, instruction}` | `{html, css, warnings}` | Apply a natural-language edit to existing HTML & CSS |
| `POST /download` | `{html, css}` | `portfolio.zip` | Package `index.html` and `style.css` into a downloadable ZIP |

---

## Useful CLI & Build Checks

From `"backend "` (with `.venv` activated):

```zsh
python -m app.try_llm
python -m app.try_render samples/sample_resume.json
python -m app.try_generate samples/sample_resume.json "dark theme with purple accents"
python -m app.try_edit "make project cards a 2-column grid"
```

From `frontend/`:

```zsh
npm run lint
npm run build
```
