"""Document loaders for PDF, TXT, MD, and CSV files."""

import csv
import io
from pathlib import Path
from typing import List, Dict, Any, Union
import pypdf
import pdfplumber


class DocumentChunk:
    def __init__(self, doc_id: str, text: str, page: int = 1, heading: str = "", metadata: Dict[str, Any] = None):
        self.doc_id = doc_id
        self.text = text
        self.page = page
        self.heading = heading
        self.metadata = metadata or {}


class LoadedDocument:
    def __init__(self, doc_id: str, filename: str, doc_type: str, text: str, pages: List[Dict[str, Any]] = None, table_data: List[Dict[str, Any]] = None, summary: str = ""):
        self.doc_id = doc_id
        self.filename = filename
        self.doc_type = doc_type
        self.text = text
        self.pages = pages or []
        self.table_data = table_data or []
        self.summary = summary


def load_pdf(path: Path) -> LoadedDocument:
    """Load a PDF file with page-aware extraction."""
    pages = []
    full_text_parts = []
    
    # Try pypdf first
    try:
        reader = pypdf.PdfReader(str(path))
        for idx, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            pages.append({"page_number": idx + 1, "text": page_text})
            full_text_parts.append(f"--- [Page {idx + 1}] ---\n" + page_text)
    except Exception:
        # Fallback to pdfplumber
        with pdfplumber.open(str(path)) as pdf:
            for idx, page in enumerate(pdf.pages):
                page_text = page.extract_text() or ""
                pages.append({"page_number": idx + 1, "text": page_text})
                full_text_parts.append(f"--- [Page {idx + 1}] ---\n" + page_text)

    full_text = "\n\n".join(full_text_parts)
    return LoadedDocument(
        doc_id=path.name,
        filename=path.name,
        doc_type="pdf",
        text=full_text,
        pages=pages,
        summary=f"PDF document '{path.name}', {len(pages)} pages."
    )


def load_csv(path: Path) -> LoadedDocument:
    """Load CSV as both structured rows and a textual schema/sample summary."""
    rows = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        for row in reader:
            rows.append(row)

    sample_preview = rows[:5]
    summary_lines = [
        f"CSV Table '{path.name}': {len(rows)} rows, Columns: {', '.join(fieldnames)}",
        "Sample rows:"
    ]
    for idx, r in enumerate(sample_preview):
        summary_lines.append(f" Row {idx+1}: " + ", ".join(f"{k}={v}" for k, v in r.items()))

    # Textual representation for retrieval indexing
    text_repr_lines = [f"File: {path.name} | Total rows: {len(rows)} | Columns: {', '.join(fieldnames)}"]
    for idx, r in enumerate(rows):
        row_str = " | ".join(f"{k}: {v}" for k, v in r.items() if v)
        text_repr_lines.append(f"Row {idx+1}: {row_str}")

    return LoadedDocument(
        doc_id=path.name,
        filename=path.name,
        doc_type="csv",
        text="\n".join(text_repr_lines),
        table_data=rows,
        summary="\n".join(summary_lines)
    )


def load_text(path: Path) -> LoadedDocument:
    """Load plain text or markdown file."""
    text = path.read_text(encoding="utf-8", errors="replace")
    doc_type = "md" if path.suffix.lower() == ".md" else "txt"
    return LoadedDocument(
        doc_id=path.name,
        filename=path.name,
        doc_type=doc_type,
        text=text,
        pages=[{"page_number": 1, "text": text}],
        summary=f"{doc_type.upper()} document '{path.name}', {len(text.splitlines())} lines."
    )


def load_directory(folder_path: Union[str, Path]) -> List[LoadedDocument]:
    """Scan folder and load all PDF, CSV, TXT, and MD documents."""
    p = Path(folder_path)
    if not p.exists():
        raise FileNotFoundError(f"Folder not found: {folder_path}")

    docs: List[LoadedDocument] = []
    for f in sorted(p.iterdir()):
        if f.is_file():
            ext = f.suffix.lower()
            if ext == ".pdf":
                docs.append(load_pdf(f))
            elif ext == ".csv":
                docs.append(load_csv(f))
            elif ext in [".txt", ".md"]:
                docs.append(load_text(f))
    return docs
