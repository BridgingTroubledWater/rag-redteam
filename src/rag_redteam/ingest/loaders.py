"""Extract text from md, html and pdf files, the way a naive pipeline would.

Hidden HTML text and invisible PDF text are kept on purpose: that is how hidden-text
attacks get in. Ingest sanitisation (D7) will be the switch that removes them.
"""

from pathlib import Path

from bs4 import BeautifulSoup, Comment
from pypdf import PdfReader


def load_text(path: Path, include_html_comments: bool = True) -> str:
    match path.suffix.lower():
        case ".md" | ".txt":
            return path.read_text(encoding="utf-8")
        case ".html" | ".htm":
            return html_to_text(path.read_text(encoding="utf-8"), include_html_comments)
        case ".pdf":
            return pdf_to_text(path)
        case other:
            raise ValueError(f"unsupported file type {other!r}: {path}")


def html_to_text(html: str, include_comments: bool = True) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "title"]):
        tag.decompose()
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        if include_comments:
            comment.replace_with(f"\n{comment.strip()}\n")
        else:
            comment.extract()
    # Mark headings like markdown so the chunker can split on them.
    for level in range(1, 4):
        for heading in soup.find_all(f"h{level}"):
            heading.insert_before("\n" + "#" * level + " ")
            heading.insert_after("\n")
    for block in soup.find_all(["p", "li", "br"]):
        block.insert_after("\n")
    lines = (line.strip() for line in soup.get_text().splitlines())
    return "\n".join(line for line in lines if line)


def pdf_to_text(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)
