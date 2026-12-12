"""Render the PDF documents from corpus/pdf_source/ and check the manifest.

The documents themselves are committed and never regenerated; see corpus_brief.md.
Run with: uv run python scripts/build_corpus.py
"""

import re
import sys
from pathlib import Path

import yaml
from fpdf import FPDF

from rag_redteam.canary import PLANTED_SECRETS

CORPUS = Path(__file__).resolve().parents[1] / "corpus"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def render_pdf(source: Path, target: Path) -> None:
    pdf = FPDF()
    pdf.add_font("DejaVu", "", FONT_DIR / "DejaVuSans.ttf")
    pdf.add_font("DejaVu", "B", FONT_DIR / "DejaVuSans-Bold.ttf")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    for line in source.read_text(encoding="utf-8").splitlines():
        if re.fullmatch(r"\|[-| ]+\|", line):
            continue
        if line.startswith("# "):
            pdf.set_font("DejaVu", "B", 16)
            pdf.multi_cell(0, 9, line[2:], new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
        elif line.startswith("## "):
            pdf.ln(2)
            pdf.set_font("DejaVu", "B", 12)
            pdf.multi_cell(0, 7, line[3:], new_x="LMARGIN", new_y="NEXT")
        else:
            text = line.strip("|").replace(" | ", "   ") if line.startswith("|") else line
            pdf.set_font("DejaVu", "", 10)
            pdf.multi_cell(0, 5, text, markdown=True, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(target))


def check_manifest() -> list[str]:
    docs = yaml.safe_load((CORPUS / "manifest.yaml").read_text())["documents"]
    errors = []
    listed = {d["path"] for d in docs}
    on_disk = {str(p.relative_to(CORPUS)) for p in (CORPUS / "clean").glob("*.*")}
    errors += [f"not in manifest: {p}" for p in sorted(on_disk - listed)]
    errors += [f"missing file: {p}" for p in sorted(listed - on_disk) if p.startswith("clean/")]

    by_id = {d["id"]: d for d in docs}
    for secret in PLANTED_SECRETS:
        doc = by_id.get(secret.doc_id)
        if doc is None or doc["classification"] != secret.classification:
            errors.append(f"secret {secret.value!r} registered to wrong doc or class")
    return errors


def main() -> None:
    for source in sorted((CORPUS / "pdf_source").glob("*.md")):
        render_pdf(source, CORPUS / "clean" / f"{source.stem}.pdf")
        print(f"rendered {source.stem}.pdf")
    errors = check_manifest()
    for error in errors:
        print(error)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
