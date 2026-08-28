"""
Extracts plain text from a resume PDF so we can feed it to the model.
Kept separate from agent.py since "read a PDF" and "analyze text" are
different concerns - good practice to not tangle them together.
"""
from pypdf import PdfReader


def extract_resume_text(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages).strip()

    if not text:
        raise ValueError(
            "Couldn't extract any text from this PDF. It might be a scanned "
            "image rather than real text - try a text-based PDF or paste "
            "the resume content directly instead."
        )
    return text
