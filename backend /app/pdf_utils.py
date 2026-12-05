import pymupdf


class PDFExtractionError(Exception):
    """Raised when text cannot be extracted from a PDF."""


def _order_blocks(blocks, page_width):
    """Return text blocks in reading order, handling two-column layouts."""
    mid = page_width / 2
    wide, left, right = [], [], []
    for b in blocks:
        x0, y0, x1, y1 = b[:4]
        if (x1 - x0) > 0.7 * page_width:
            wide.append(b)
        elif (x0 + x1) / 2 < mid:
            left.append(b)
        else:
            right.append(b)

    by_pos = lambda b: (b[1], b[0])
    if len(left) < 2 or len(right) < 2:
        return sorted(blocks, key=by_pos)

    first_narrow_y = min(b[1] for b in left + right)
    top = [b for b in wide if b[1] < first_narrow_y]
    bottom = [b for b in wide if b[1] >= first_narrow_y]
    return (sorted(top, key=by_pos) + sorted(left, key=by_pos)
            + sorted(right, key=by_pos) + sorted(bottom, key=by_pos))


def extract_text(pdf_bytes: bytes) -> str:
    """Extract readable text from a PDF given as raw bytes."""
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as e:
        raise PDFExtractionError(f"Could not open PDF: {e}") from e

    pages = []
    with doc:
        for page in doc:
            blocks = [b for b in page.get_text("blocks") if b[6] == 0]
            ordered = _order_blocks(blocks, page.rect.width)
            pages.append("\n".join(b[4].strip() for b in ordered))

    text = "\n\n".join(pages).strip()
    if not text:
        raise PDFExtractionError(
            "No text found. The PDF may be a scanned image (OCR not supported)."
        )
    return text
