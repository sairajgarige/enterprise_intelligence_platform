"""Configurable boundary-aware text chunker preserving source metadata."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from nlp_engine.preprocessing.cleaner import clean_text, estimate_token_count
from nlp_engine.preprocessing.extractors import ExtractedSection

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n{2,}")


@dataclass
class TextChunk:
    """Chunk ready for embedding generation and vector persistence."""

    chunk_index: int
    content: str
    char_count: int
    token_count: int
    metadata: dict[str, Any] = field(default_factory=dict)


def chunk_sections(
    sections: list[ExtractedSection],
    *,
    chunk_size: int = 600,
    chunk_overlap: int = 100,
    base_metadata: dict[str, Any] | None = None,
) -> list[TextChunk]:
    """Split extracted document sections into overlapping boundary-aware chunks."""
    if chunk_size < 50:
        raise ValueError("chunk_size must be at least 50 characters.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and strictly less than chunk_size.")

    chunks: list[TextChunk] = []
    global_idx = 0

    for section in sections:
        cleaned = clean_text(section.text)
        if not cleaned:
            continue

        segments = _split_long_segments(_SENTENCE_SPLIT_RE.split(cleaned), chunk_size)
        current_parts: list[str] = []
        current_len = 0

        section_meta = {**(base_metadata or {}), **section.metadata}

        for segment in segments:
            seg = segment.strip()
            if not seg:
                continue

            added_len = len(seg) + (1 if current_parts else 0)
            if current_parts and current_len + added_len > chunk_size:
                text = " ".join(current_parts).strip()
                chunks.append(
                    TextChunk(
                        chunk_index=global_idx,
                        content=text,
                        char_count=len(text),
                        token_count=estimate_token_count(text),
                        metadata=dict(section_meta),
                    )
                )
                global_idx += 1

                # Carry trailing overlap into the next chunk.
                overlap_parts: list[str] = []
                overlap_len = 0
                for part in reversed(current_parts):
                    if overlap_len + len(part) + (1 if overlap_parts else 0) <= chunk_overlap:
                        overlap_parts.insert(0, part)
                        overlap_len += len(part) + (1 if len(overlap_parts) > 1 else 0)
                    else:
                        break
                current_parts = overlap_parts
                current_len = overlap_len

            current_parts.append(seg)
            current_len += len(seg) + (1 if len(current_parts) > 1 else 0)

        if current_parts:
            text = " ".join(current_parts).strip()
            chunks.append(
                TextChunk(
                    chunk_index=global_idx,
                    content=text,
                    char_count=len(text),
                    token_count=estimate_token_count(text),
                    metadata=dict(section_meta),
                )
            )
            global_idx += 1

    return chunks


def _split_long_segments(segments: list[str], max_len: int) -> list[str]:
    """Break any single segment longer than `max_len` on whitespace boundaries."""
    result: list[str] = []
    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        if len(seg) <= max_len:
            result.append(seg)
            continue

        start = 0
        while start < len(seg):
            end = min(len(seg), start + max_len)
            if end < len(seg):
                space_idx = seg.rfind(" ", start, end)
                if space_idx > start + max_len // 2:
                    end = space_idx
            piece = seg[start:end].strip()
            if piece:
                result.append(piece)
            start = end
    return result
