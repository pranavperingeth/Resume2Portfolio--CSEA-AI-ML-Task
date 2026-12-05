import logging

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.llm import LLMError, parse_resume
from app.pdf_utils import PDFExtractionError, extract_text
from app.schemas import Resume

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


@app.post("/upload", response_model=Resume)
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
        return parse_resume(text)
    except LLMError as e:
        logger.warning("Resume parsing failed (%s)", type(e).__name__)
        raise HTTPException(
            status_code=502,
            detail="Could not parse the resume right now. Please try again.",
        )
