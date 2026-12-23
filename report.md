# Resume2Portfolio | Turning a PDF into an editable static site

The central challenge is preserving a person's work history while changing how it is presented. Resume2Portfolio separates the facts extracted from a PDF from the design of the resulting website. This makes it possible to check whether a project disappeared during generation and to render a template if the design step fails.

## Architecture

```mermaid
flowchart TD
    A[PDF upload] --> B[PyMuPDF text blocks]
    B --> C[Gemini extraction]
    C --> D[Pydantic Resume]
    D --> E[Generate HTML and CSS]
    E --> F[Clean HTML and check coverage]
    F -->|Missing items, one retry| E
    E -->|Generation error| G[Jinja2 template]
    F --> H[React preview and editor]
    G --> H
    H -->|Instruction and current code| I[Chat edit]
    I --> H
    H --> J[Static ZIP]
```

### Reading and structuring the PDF

The FastAPI upload route reads up to 5 MiB plus one byte to detect oversized files. It checks the PDF signature before passing the bytes to PyMuPDF. The extractor uses the coordinates of text blocks to reconstruct reading order. Blocks wider than 70% of the page are treated as full-width elements. With at least two narrow blocks on each side, the reader processes a wide header, the left column, the right column and remaining wide blocks in that order. Otherwise it sorts by vertical and then horizontal position.

Gemini converts the text to JSON. The Resume schema groups contact details, education, skills, projects, experience, achievements and certifications. Schema validation makes structural errors detectable. Incorrect dates or titles can still fit the schema.

### Generating and editing the site

The generator requests HTML and CSS at temperature 0.6. It reads fenced code blocks, recovers inline styles when the CSS block is absent and ensures a link to `style.css`. A cleanup step removes several unwanted HTML patterns, including script tags and inline event handlers. Regex-based cleanup has limited coverage, so exported code still needs review.

The coverage check looks for selected résumé fields in normalized page text and searches the HTML for the email address. A malformed reply or missing items can trigger one retry. A usable page with unresolved omissions can still reach the editor with warnings. If generation raises an LLM error after parsing succeeds, the backend renders a Jinja2 template. If parsing itself fails, the API returns HTTP 502 because the template requires structured data.

The chat route sends the current HTML, CSS and instruction to the model at temperature 0.3. It parses and cleans the returned code. The edit path does not repeat the original résumé coverage check. A final review after editing is particularly important. The download route packages the current `index.html` and `style.css` in `portfolio.zip`.

## Component experiments

These offline checks used revision `efe6f8f`, Python 3.12.16, synthetic PDFs and fixed model replies. The helper functions were exercised in isolation. No résumé was submitted to Gemini.

| Test | Observed result | Implication |
|---|---|---|
| Two columns on a 600 × 800 page, with both columns starting at y = 50 and 160 | L1, R1, L2, R2 | The extracted text interleaved columns. |
| Move the right column down 40 points, keeping the same text | L1, L2, R1, R2 | Small layout changes can affect how PyMuPDF groups text and how the heuristic reads it. |
| Blank PDF | Extraction raised the no-text error. | Image-only documents need OCR. |
| HTML block containing a style element and no CSS block | The parser extracted the CSS and removed the style element from HTML. | The editor can still receive two separate artifacts. |
| Asha's résumé lists Python and a project named Orbit | Omitting Orbit produced a warning. Restoring Orbit and adding an invented award produced no warning. | Coverage detects selected omissions but cannot establish factual accuracy. |

**Compatibility finding.** Loading `schemas.py` under Python 3.12.16 raised `NameError` because `UploadResponse` refers to `Resume` before its declaration. The README targets Python 3.14. The isolated tests loaded the résumé types separately. Moving the response model below `Resume` or postponing annotation evaluation would address the observed definition-order issue on 3.12. Full application startup and live generation were not verified.

## Reproduction and next steps

Follow the [setup instructions](README.md), including the trailing space in the backend directory name. The relevant modules are `pdf_utils.py`, `schemas.py`, `llm.py`, `generate.py`, `edit.py` and `main.py` under `backend /app/`.

To repeat the layout comparison, insert L1 and L2 at x = 30 and R1 and R2 at x = 340 using PyMuPDF's default text settings. Compare the text returned by `extract_text` before and after changing the right-hand y coordinates from 50 and 160 to 90 and 200.

A larger evaluation should track three separate errors on anonymized résumés. Compare the parsed JSON with the PDF, compare the initial site with the JSON, then repeat the comparison after a style-only edit. Record omitted fields and invented claims separately. This identifies which stage changed a fact and whether a retry actually restored it.
