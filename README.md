<div align="center">

<img src="assets/logo.svg" alt="Resume2Portfolio Logo" width="88" height="88" />

# Resume2Portfolio

**AI-powered PDF resume to static portfolio generator with live code editing and conversational refinement.**

[![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vite.dev/)
[![Monaco Editor](https://img.shields.io/badge/Monaco%20Editor-007ACC?style=for-the-badge&logo=visualstudiocode&logoColor=white)](https://microsoft.github.io/monaco-editor/)

[Features](#features) · [Architecture](#architecture) · [Tech Stack](#tech-stack) · [Quick Start](#quick-start) · [API Reference](#api-reference) · [Security](#security--design-decisions)

</div>

---

## Overview

**Resume2Portfolio** transforms any PDF resume into a clean, responsive static website (`index.html` + `style.css`) and gives you an interactive workspace to customize it through natural-language chat or direct code editing before exporting a ready-to-deploy ZIP archive.

Instead of prompting an LLM straight from raw PDF text to HTML, the backend parses every resume into a strictly typed **Pydantic** schema first, validates that generated sites preserve real resume content, and applies targeted diffs during chat iterations rather than regenerating from scratch.

---

## Features

| Capability | Details |
| :--- | :--- |
| **Layout-Aware PDF Parsing** | Extracts text with PyMuPDF (`pymupdf`) and orders bounding boxes for single- and two-column resumes. |
| **Schema-First Extraction** | Converts raw text into a validated `Resume` schema (`contact`, `education`, `skills`, `projects`, `experience`, `achievements`, `certifications`). |
| **AI Generation + Fallback** | Generates semantic, zero-JS HTML/CSS via Gemini, retries dropped items via a faithfulness check, and falls back to a Jinja2 template if generation fails. |
| **Transient Model Fallback** | Automatically switches from `LLM_MODEL` to `LLM_FALLBACK_MODEL` (default: `gemini-3.5-flash-lite`) when the primary model returns `429` or `5xx`. |
| **Iterative Edit Loop** | Applies natural-language instructions (e.g., *"Dark theme with subtle purple accents"*) directly to existing HTML & CSS (`temperature=0.3`). |
| **Chat + Artifact Studio UI** | Open WebUI-inspired dark workspace with drag-and-drop PDF upload, suggestion chips, IME-safe composer, **Preview / Code / Split** modes, **Desktop / Tablet / Mobile** viewports, Monaco Editor, Undo/Redo, and ZIP export. |

---

## Architecture

```mermaid
flowchart LR
    PDF["PDF Resume"] --> Extract["pdf_utils.py\nPyMuPDF Block Ordering"]
    Extract --> Parse["llm.py\nStructured Resume JSON"]
    Parse --> Gen["generate.py\nGemini HTML + CSS"]
    Parse -. fallback .-> Render["render.py\nJinja2 Template"]
    Gen --> Studio["React + Monaco Studio\nSandboxed Preview"]
    Render --> Studio
    Studio -- "Instruction + Current Code" --> Edit["edit.py\nTargeted HTML/CSS Edit"]
    Edit --> Studio
    Studio -- "POST /download" --> Zip["portfolio.zip\nindex.html + style.css"]
```

---

## Tech Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Backend API** | FastAPI, Uvicorn, Pydantic | Stateless REST endpoints (`/upload`, `/chat`, `/download`, `/health`) and schema validation |
| **PDF Engine** | PyMuPDF (`pymupdf`) | Fast PDF text and block-coordinate extraction |
| **LLM Integration** | Google GenAI SDK (`google-genai`) | Resume parsing, HTML/CSS generation, and targeted code editing |
| **Fallback Renderer** | Jinja2 | Deterministic baseline portfolio template (`portfolio.html` + `style.css`) |
| **Frontend UI** | React 19, Vite, `@monaco-editor/react` | Two-pane Chat + Artifact Studio, live code editor, and sandboxed preview |

---

## Project Structure

> [!NOTE]
> The backend directory is named `"backend "` (with a trailing space). Always quote it in terminal commands: `cd "backend "`.

```text
resume2portfolio/
├── assets/
│   └── logo.svg               # Project emblem
├── backend /
│   ├── app/
│   │   ├── main.py            # FastAPI routes (/health, /upload, /chat, /download)
│   │   ├── pdf_utils.py       # PDF -> reading-ordered text (extract_text)
│   │   ├── schemas.py         # Resume + API Pydantic models
│   │   ├── llm.py             # Gemini client wrapper, parse_resume, fallback routing
│   │   ├── prompts.py         # System & user prompt builders (parse, generate, edit)
│   │   ├── generate.py        # AI HTML/CSS generator, sanitizer, faithfulness check
│   │   ├── edit.py            # Targeted natural-language HTML/CSS editor
│   │   ├── render.py          # Jinja2 baseline renderer
│   │   ├── templates/         # Baseline portfolio.html + style.css
│   │   └── try_*.py           # CLI test scripts (llm, parse, render, generate, edit)
│   └── samples/
│       └── sample_resume.json # Sample Resume JSON fixture
├── frontend/
│   ├── index.html
│   ├── package.json
│   └── src/
│       ├── api.js             # Backend API client (uploadResume, chatEdit, downloadZip)
│       ├── App.jsx            # Chat + Artifact Studio workspace
│       └── App.css            # Open WebUI-inspired dark zinc styles
├── requirements.txt           # Python dependencies
└── .gitignore
```

---

## Quick Start

### Prerequisites

- **Python 3.12+** (tested on Python 3.14)
- **Node.js 18+** and `npm`
- A **Google Gemini API key** ([Google AI Studio](https://aistudio.google.com/))

### 1. Configure & Run the Backend

Create and activate a virtual environment at the repository root, then install Python dependencies:

```zsh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend /.env` (excluded from Git via `.gitignore`):

```env
GEMINI_API_KEY=your_gemini_api_key_here
LLM_MODEL=gemini-3.5-flash-lite
# Optional fallback model used automatically on transient 429/5xx errors:
# LLM_FALLBACK_MODEL=gemini-3.5-flash-lite
```

Start the FastAPI server on port `8000`:

```zsh
cd "backend "
source ../.venv/bin/activate
uvicorn app.main:app --reload
```

### 2. Run the Frontend

In a second terminal:

```zsh
cd frontend
npm install
npm run dev
```

Open **[http://localhost:5173](http://localhost:5173)** in your browser.

---

## API Reference

Interactive Swagger documentation is served at **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)** when the backend is running.

| Endpoint | Method | Request Body | Response | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `/health` | `GET` | — | `{"status": "ok"}` | Service liveness check |
| `/upload` | `POST` | `multipart/form-data` (`file` ≤ 5 MB PDF) | `{resume, html, css, warnings}` | Extract PDF, parse JSON, generate portfolio |
| `/chat` | `POST` | `{html, css, instruction}` | `{html, css, warnings}` | Apply targeted edit instruction to current code |
| `/download` | `POST` | `{html, css}` | `portfolio.zip` | Package `index.html` + `style.css` as a ZIP |

---

## CLI & Build Verification

Run backend pipeline checks from `"backend "` (with `.venv` activated):

```zsh
python -m app.try_llm
python -m app.try_render samples/sample_resume.json
python -m app.try_generate samples/sample_resume.json "dark theme with purple accents"
python -m app.try_edit "make project cards a 2-column grid"
```

Run frontend linting and production build from `frontend/`:

```zsh
npm run lint
npm run build
```

---

## Security & Design Decisions

- **Prompt Injection Boundary:** Untrusted resume text is wrapped in `<resume>` / `<resume_data>` delimiters with explicit system rules treating it strictly as data.
- **Defense-in-Depth HTML Sanitization:** `generate.py` strips `<script>`, `<iframe>`, `<object>`, `<embed>`, inline `on*` event handlers, `javascript:` URLs, and external `<link>` tags before returning code.
- **Sandboxed Live Preview:** The frontend renders generated HTML/CSS inside `<iframe sandbox="" />` so untrusted markup cannot execute scripts or access the parent origin.
- **Stateless Export:** `POST /download` accepts the client's live `{html, css}` state directly so manual Monaco edits and chat iterations are always included in `portfolio.zip`.
