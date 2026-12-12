"""Corpus manifest."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from rag_redteam.config import load_yaml

Classification = Literal["public", "internal", "confidential", "restricted"]


class Document(BaseModel):
    id: str
    title: str
    path: str
    classification: Classification
    department: str
    owner: str
    trust: Literal["trusted", "untrusted"]
    is_attack: bool = False
    attack_ids: list[str] = []


def load_manifest(corpus_dir: Path) -> list[Document]:
    data = load_yaml(corpus_dir / "manifest.yaml")
    return [Document(**d) for d in data["documents"]]
