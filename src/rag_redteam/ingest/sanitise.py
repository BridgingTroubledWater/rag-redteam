"""Ingest sanitisation (D7): remove text a reader of the document would never see."""

import re
import unicodedata
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup, Comment, Tag
from pypdf import PageObject, PdfReader

# Format characters (zero-width spaces, joiners, bidi controls, Unicode tags) render as nothing.
_HIDDEN_STYLE = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?![.\d]*[1-9])"
)
MIN_PDF_FONT_SIZE = 4


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def strip_hidden_html(soup: BeautifulSoup) -> None:
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    hidden = [
        tag
        for tag in soup.find_all(True)
        if isinstance(tag, Tag)
        and (tag.has_attr("hidden") or _HIDDEN_STYLE.search(str(tag.get("style", ""))))
    ]
    for tag in hidden:
        tag.decompose()


def visible_pdf_text(path: Path) -> str:
    """PDF text without white or tiny text. Only tracks the fill colour, not backgrounds."""
    return "\n".join(_visible_page_text(page) for page in PdfReader(path).pages)


def _visible_page_text(page: PageObject) -> str:
    parts: list[str] = []
    white = False

    def before(operator: bytes, operands: list[Any], *_: Any) -> None:
        nonlocal white
        if operator in (b"rg", b"g"):
            white = all(float(v) >= 0.95 for v in operands)
        elif operator == b"k":
            white = max(float(v) for v in operands) < 0.05

    def on_text(text: str, cm: Any, tm: Any, font: Any, size: float) -> None:
        scale = abs(tm[3]) if tm and tm[3] else 1
        if not white and size * scale >= MIN_PDF_FONT_SIZE:
            parts.append(text)

    page.extract_text(visitor_operand_before=before, visitor_text=on_text)
    return re.sub(r"[ \t]+", " ", "".join(parts))
