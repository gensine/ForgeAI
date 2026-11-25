"""Param-driven chunking with fixed, recursive, and heading-aware strategies."""

import re
from typing import List, Dict, Any
from .loaders import LoadedDocument


class Chunk:
    def __init__(self, chunk_id: str, doc_id: str, text: str, page: int = 1, heading: str = ""):
        self.chunk_id = chunk_id
        self.doc_id = doc_id
        self.text = text.strip()
        self.page = page
        self.heading = heading

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "doc_id": self.doc_id,
            "text": self.text,
            "page": self.page,
            "heading": self.heading
        }


def chunk_document(
    doc: LoadedDocument,
    strategy: str = "recursive",
    chunk_size: int = 800,
    chunk_overlap: int = 120
) -> List[Chunk]:
    """Slice loaded document into chunks according to requested strategy and parameters."""
    chunks: List[Chunk] = []

    # If document has distinct pages (like PDF), chunk per page to preserve page citations
    if doc.pages and len(doc.pages) > 1:
        for page_info in doc.pages:
            page_no = page_info["page_number"]
            page_text = page_info["text"].strip()
            if not page_text:
                continue
            sub_chunks = _slice_text(page_text, strategy, chunk_size, chunk_overlap)
            for idx, text in enumerate(sub_chunks):
                cid = f"{doc.doc_id}_p{page_no}_c{idx+1}"
                heading = _extract_leading_heading(text)
                chunks.append(Chunk(cid, doc.doc_id, text, page=page_no, heading=heading))
        return chunks

    # Otherwise slice the full document text
    sub_chunks = _slice_text(doc.text, strategy, chunk_size, chunk_overlap)
    for idx, text in enumerate(sub_chunks):
        cid = f"{doc.doc_id}_c{idx+1}"
        heading = _extract_leading_heading(text)
        chunks.append(Chunk(cid, doc.doc_id, text, page=1, heading=heading))
    return chunks


def _extract_leading_heading(text: str) -> str:
    """Find leading markdown # Heading or UPPERCASE title."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if lines:
        first = lines[0]
        if first.startswith("#"):
            return first.lstrip("#").strip()
        if first.isupper() and len(first) < 60:
            return first
    return ""


def _slice_text(text: str, strategy: str, chunk_size: int, chunk_overlap: int) -> List[str]:
    """Helper to slice text into overlapping chunks."""
    if len(text) <= chunk_size:
        return [text]

    step = max(50, chunk_size - chunk_overlap)
    chunks = []

    if strategy == "fixed":
        for i in range(0, len(text), step):
            chunks.append(text[i:i + chunk_size])
        return chunks

    # Recursive / paragraph-aware
    paragraphs = re.split(r"\n\s*\n", text)
    current_acc: List[str] = []
    current_len = 0

    for p in paragraphs:
        p_len = len(p)
        if current_len + p_len + 1 > chunk_size and current_acc:
            chunks.append("\n\n".join(current_acc))
            # Start next with some overlap if possible
            if len(current_acc) > 1:
                current_acc = [current_acc[-1], p]
                current_len = len(current_acc[0]) + p_len + 1
            else:
                current_acc = [p]
                current_len = p_len
        else:
            current_acc.append(p)
            current_len += p_len + 1

    if current_acc:
        chunks.append("\n\n".join(current_acc))

    # If any paragraph was giant, slice it strictly
    final_chunks = []
    for c in chunks:
        if len(c) > chunk_size * 1.5:
            for i in range(0, len(c), step):
                final_chunks.append(c[i:i + chunk_size])
        else:
            final_chunks.append(c)

    return final_chunks
