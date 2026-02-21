"""
app/services/chunking.py
=========================
PDF text extraction and chunking with configurable size and overlap.

WHY CHUNKING MATTERS (interview answer):
-----------------------------------------
LLMs have a context window limit (e.g., 4096 tokens for gpt-3.5-turbo).
Sending an entire 50-page PDF won't fit. Chunking splits the document
into manageable pieces so we only inject the RELEVANT pieces.

WHY OVERLAP?
-------------
Without overlap, context at chunk boundaries is lost. For example:
  chunk 1: "...the contract was signed on"
  chunk 2: "January 5th, 2023, by both parties..."
A query about the contract date would miss the answer if it lands
on a chunk boundary. Overlap (default: 64 chars) ensures boundary
context is captured in adjacent chunks.

CHUNK SIZE TRADEOFF:
  - Smaller chunks → higher precision retrieval, less context per chunk
  - Larger chunks  → richer context, but noisier (less relevant content)
  - Sweet spot: 300-512 characters (≈ 100-150 tokens)
"""
import os
from typing import List

from pypdf import PdfReader

from app.core.logging_config import get_logger

logger = get_logger(__name__)


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract all text from a PDF using pypdf.
    Returns concatenated text from all pages.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"PDF not found at: {file_path}")

    reader = PdfReader(file_path)
    pages_text = []

    for page_num, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            pages_text.append(text.strip())
        else:
            logger.warning(f"Page {page_num + 1} had no extractable text (likely scanned image).")

    full_text = "\n\n".join(pages_text)
    logger.info(f"Extracted {len(full_text)} characters from {len(reader.pages)} pages.")
    return full_text


def chunk_text(text: str, chunk_size: int = 512, chunk_overlap: int = 64) -> List[str]:
    """
    Sliding-window text chunker.

    Args:
        text: Full extracted document text.
        chunk_size: Number of characters per chunk.
        chunk_overlap: Number of characters shared between adjacent chunks.

    Returns:
        List of text chunks.

    Algorithm:
        - Start at pos=0, slice text[pos : pos+chunk_size].
        - Advance by (chunk_size - chunk_overlap) — the stride.
        - Repeat until the end of the text.
        - Minimum viable chunk: 50 chars (skip near-empty trailing chunks).
    """
    if chunk_size <= chunk_overlap:
        raise ValueError("chunk_size must be greater than chunk_overlap.")

    chunks: List[str] = []
    stride = chunk_size - chunk_overlap
    pos = 0

    while pos < len(text):
        chunk = text[pos: pos + chunk_size].strip()
        if len(chunk) >= 50:          # Ignore near-empty trailing chunks
            chunks.append(chunk)
        pos += stride

    logger.info(f"Created {len(chunks)} chunks (size={chunk_size}, overlap={chunk_overlap}).")
    return chunks


def chunk_pdf(
    file_path: str,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
) -> List[str]:
    """High-level entry point: extract text from PDF and chunk it."""
    text = extract_text_from_pdf(file_path)
    return chunk_text(text, chunk_size, chunk_overlap)
