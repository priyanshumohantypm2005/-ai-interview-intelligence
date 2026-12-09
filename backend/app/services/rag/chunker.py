import re
from typing import Sequence

from app.services.rag.models import DocumentChunk, SourceType
from app.services.rag.prompt_safety import PromptSafetyService


class DocumentChunker:
    """Deterministic, boundary-aware document chunker that preserves headings and paragraphs."""

    DEFAULT_CHUNK_SIZE = 700
    DEFAULT_CHUNK_OVERLAP = 100

    HEADING_PATTERN = re.compile(
        r"^(?:#{1,4}\s+|[A-Z0-9\s/&-]{3,40}:|[A-Z\s]{4,30}\n)",
        re.MULTILINE,
    )

    @classmethod
    def normalize_text(cls, text: str) -> str:
        """Normalize unicode, strip non-printable control characters, and collapse excess whitespace."""
        if not text:
            return ""
        # Remove null bytes and non-newline control characters
        cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        # Normalize carriage returns
        cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
        # Collapse 3+ consecutive newlines to 2
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()

    @classmethod
    def chunk_document(
        cls,
        source_id: str,
        source_title: str,
        company: str | None,
        source_type: SourceType,
        raw_text: str,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    ) -> list[DocumentChunk]:
        """Split document text into deterministic chunks preserving semantic boundaries."""
        normalized = cls.normalize_text(raw_text)
        if not normalized:
            return []

        # Split into logical paragraphs
        raw_paragraphs = [p.strip() for p in normalized.split("\n\n") if p.strip()]
        if not raw_paragraphs:
            raw_paragraphs = [normalized]

        chunks: list[DocumentChunk] = []
        current_section = "Overview"
        current_buffer: list[str] = []
        current_length = 0
        current_char_start = 0
        order_index = 1

        for para in raw_paragraphs:
            # Check if paragraph starts with a heading
            first_line = para.split("\n")[0].strip()
            if cls.HEADING_PATTERN.match(first_line) or (
                len(first_line) < 50 and first_line.endswith(":")
            ):
                heading_clean = first_line.lstrip("#").strip().rstrip(":")
                if heading_clean:
                    current_section = heading_clean

            para_len = len(para)

            # If adding this paragraph exceeds target chunk size and we already have content
            if current_length + para_len > chunk_size and current_buffer:
                chunk_text = "\n\n".join(current_buffer)
                chunk_char_end = current_char_start + len(chunk_text)

                chunk = DocumentChunk(
                    chunk_id=f"{source_id}_chunk_{order_index}",
                    source_id=source_id,
                    source_title=source_title,
                    company=company,
                    source_type=source_type,
                    section_header=current_section,
                    order_index=order_index,
                    text=chunk_text,
                    char_start=current_char_start,
                    char_end=chunk_char_end,
                )
                chunk = PromptSafetyService.inspect_and_tag_chunk(chunk)
                chunks.append(chunk)

                order_index += 1

                # Calculate overlap: retain the last paragraph if small enough, or reset
                overlap_text = current_buffer[-1] if len(current_buffer[-1]) <= chunk_overlap else ""
                if overlap_text:
                    current_buffer = [overlap_text, para]
                    current_length = len(overlap_text) + para_len + 2
                    current_char_start = chunk_char_end - len(overlap_text)
                else:
                    current_buffer = [para]
                    current_length = para_len
                    current_char_start = chunk_char_end
            else:
                current_buffer.append(para)
                current_length += para_len + 2

        # Flush remaining buffer
        if current_buffer:
            chunk_text = "\n\n".join(current_buffer)
            chunk = DocumentChunk(
                chunk_id=f"{source_id}_chunk_{order_index}",
                source_id=source_id,
                source_title=source_title,
                company=company,
                source_type=source_type,
                section_header=current_section,
                order_index=order_index,
                text=chunk_text,
                char_start=current_char_start,
                char_end=current_char_start + len(chunk_text),
            )
            chunk = PromptSafetyService.inspect_and_tag_chunk(chunk)
            chunks.append(chunk)

        return chunks
