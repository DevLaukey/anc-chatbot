"""Extract text from a PDF with pypdf, writing one '=== PAGE n ===' marker per PDF page.

n is the 1-based PDF page index (what a PDF viewer shows). Printed page numbers in the
document footer may differ; research_notes.md records both where cited.

Usage: python -E -P extract_pdf.py <in.pdf> <out.txt>
"""
import sys
from pypdf import PdfReader

src, dst = sys.argv[1], sys.argv[2]
reader = PdfReader(src)
with open(dst, "w", encoding="utf-8") as f:
    f.write(f"# Extracted from {src.split('/')[-1]} with pypdf; {len(reader.pages)} PDF pages.\n")
    f.write("# Page markers are 1-based PDF page indices; printed page numbers may differ.\n")
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as e:  # keep going on odd pages
            text = f"[extraction error: {e}]"
        f.write(f"\n=== PAGE {i} ===\n{text}\n")
print(dst, len(reader.pages), "pages")
