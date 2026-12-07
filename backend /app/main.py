import io
import logging
import zipfile

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.edit import edit_site
from app.generate import generate_site
from app.llm import LLMError, parse_resume
from app.pdf_utils import PDFExtractionError, extract_text
from app.render import render_site
from app.schemas import (
    ChatRequest,
    ChatResponse,
    DownloadRequest,
    UploadResponse,
)

load_dotenv()

logger = logging.getLogger("resume2portfolio")

MAX_UPLOAD_BYTES = 5 * 1024 * 1024

app = FastAPI(title="Resume2Portfolio API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload", response_model=UploadResponse)
def upload_resume(file: UploadFile):
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 5 MB).")

    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    try:
        text = extract_text(data)
    except PDFExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))

    try:
        resume = parse_resume(text)
    except LLMError as e:
        logger.warning("Resume parsing failed (%s): %s", type(e).__name__, e)
        raise HTTPException(
            status_code=502,
            detail="Could not parse the resume right now. Please try again.",
        )

    try:
        site = generate_site(resume)
        html, css, warnings = site["html"], site["css"], site["warnings"]
    except LLMError as e:
        logger.warning("Site generation failed (%s): %s", type(e).__name__, e)
        fallback = render_site(resume)
        html = fallback["html"]
        css = fallback["css"]
        warnings = ["AI site generation failed; using default template."]

    return UploadResponse(resume=resume, html=html, css=css, warnings=warnings)


@app.post("/chat", response_model=ChatResponse)
def chat_edit(req: ChatRequest):
    try:
        result = edit_site(req.html, req.css, req.instruction)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except LLMError as e:
        logger.warning("Site edit failed (%s): %s", type(e).__name__, e)
        raise HTTPException(
            status_code=502,
            detail="Failed to edit website. Please try again.",
        )

    return ChatResponse(
        html=result["html"],
        css=result["css"],
        warnings=result["warnings"],
    )


@app.post("/download")
def download_site(req: DownloadRequest):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("index.html", req.html)
        zf.writestr("style.css", req.css)
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=portfolio.zip"},
    )