"""Full pipeline test: python -m app.try_parse samples/resume.pdf"""
import sys

from app.llm import parse_resume
from app.pdf_utils import extract_text

if len(sys.argv) != 2:
    sys.exit("usage: python -m app.try_parse samples/resume.pdf")

with open(sys.argv[1], "rb") as f:
    text = extract_text(f.read())

resume = parse_resume(text)
print(resume.model_dump_json(indent=2))
