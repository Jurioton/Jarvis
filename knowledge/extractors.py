"""
knowledge/extractors.py

Extracts plain text from supported file types. One function per format,
plus extract_text() as the single entry point everyone else should call.

Public function (per CONTRIBUTING.md docstring rule):
    extract_text(path: Path) -> str
        Input: path to a file whose extension is in the allowed list.
        Output: the file's plain-text content.
        Raises: ValueError if the extension isn't supported,
                 RuntimeError if extraction fails (corrupt file, etc).
"""

import logging
from pathlib import Path
from pypdf import PdfReader
from docx import Document

logger = logging.getLogger("knowledge.extractors")


def _extract_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _extract_md(path: Path) -> str:
    # Markdown is read as plain text -- we don't strip formatting,
    # since headers/structure are useful signal for retrieval.
    return path.read_text(encoding="utf-8", errors="replace")


def _extract_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages.append(text)
    return "\n\n".join(pages)


def _extract_docx(path: Path) -> str:
    doc = Document(str(path))
    paragraphs = [p.text for p in doc.paragraphs]
    return "\n".join(paragraphs)


_EXTRACTORS = {
    ".txt": _extract_txt,
    ".md": _extract_md,
    ".pdf": _extract_pdf,
    ".docx": _extract_docx,
}


def extract_text(path: Path) -> str:
    """
    Extracts plain text from a file. Dispatches based on file extension.

    Input: path (Path) -- path to the file.
    Output: str -- the extracted plain text. Empty string if the file
        has no extractable text (e.g. a scanned PDF with no OCR layer).
    Raises:
        ValueError -- if the file extension isn't supported.
        RuntimeError -- if extraction fails (corrupt/unreadable file).
    """
    path = Path(path)
    extractor = _EXTRACTORS.get(path.suffix)
    if extractor is None:
        raise ValueError(f"Unsupported file extension: {path.suffix} ({path})")

    try:
        return extractor(path)
    except Exception as e:
        raise RuntimeError(f"Failed to extract text from {path}: {e}") from e


if __name__ == "__main__":
    # Quick manual check: python -m knowledge.extractors <path-to-a-file>
    import sys
    if len(sys.argv) != 2:
        print("Usage: python -m knowledge.extractors <path>")
        sys.exit(1)
    text = extract_text(Path(sys.argv[1]))
    print(f"Extracted {len(text)} characters:\n")
    print(text[:500])
    print("..." if len(text) > 500 else "")