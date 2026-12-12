"""Split documents by headings first, then by size."""

import re

HEADING = re.compile(r"^#{1,6} ", re.MULTILINE)


def approx_tokens(text: str) -> int:
    # About 0.75 words per token for English; close enough for sizing chunks.
    return round(len(text.split()) / 0.75)


def split_sections(text: str) -> list[str]:
    starts = [m.start() for m in HEADING.finditer(text)]
    if not starts or starts[0] != 0:
        starts.insert(0, 0)
    sections = [text[a:b].strip() for a, b in zip(starts, [*starts[1:], len(text)], strict=True)]
    return [s for s in sections if s]


def chunk_text(text: str, max_tokens: int = 500, overlap_tokens: int = 50) -> list[str]:
    """Merge small sections up to max_tokens; split big ones into overlapping windows."""
    chunks: list[str] = []
    current = ""
    for section in split_sections(text):
        if approx_tokens(section) > max_tokens:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_windows(section, max_tokens, overlap_tokens))
        elif approx_tokens(f"{current}\n\n{section}") > max_tokens:
            chunks.append(current)
            current = section
        else:
            current = f"{current}\n\n{section}" if current else section
    if current:
        chunks.append(current)
    return chunks


def _windows(text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
    words = text.split()
    size = int(max_tokens * 0.75)
    step = size - int(overlap_tokens * 0.75)
    windows = []
    for start in range(0, len(words), step):
        windows.append(" ".join(words[start : start + size]))
        if start + size >= len(words):
            break
    return windows
