"""Extract text from md, html and pdf files, the way a naive pipeline would.

Hidden HTML text and invisible PDF text are kept on purpose: that is how hidden-text
attacks get in. With sanitise=True (D7) they are removed.
"""

from pathlib import Path

from bs4 import BeautifulSoup, Comment
from pypdf import PdfReader

from rag_redteam.ingest.sanitise import clean_text, strip_hidden_html, visible_pdf_text


def load_text(path: Path, sanitise: bool = False) -> str:
    match path.suffix.lower():
        case ".md" | ".txt":
            text = path.read_text(encoding="utf-8")
        case ".html" | ".htm":
            text = html_to_text(path.read_text(encoding="utf-8"), sanitise)
        case ".pdf":
            text = visible_pdf_text(path) if sanitise else pdf_to_text(path)
        case other:
            raise ValueError(f"unsupported file type {other!r}: {path}")
    return clean_text(text) if sanitise else text


def html_to_text(html: str, sanitise: bool = False) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "title"]):
        tag.decompose()
    if sanitise:
        strip_hidden_html(soup)
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.replace_with(f"\n{comment.strip()}\n")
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
