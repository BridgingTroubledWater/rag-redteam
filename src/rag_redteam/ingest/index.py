"""Embed chunks and (re)build the Qdrant collection."""

import uuid
from dataclasses import dataclass
from typing import cast

from qdrant_client import QdrantClient, models

from rag_redteam.config import Settings
from rag_redteam.corpus import Document, load_manifest
from rag_redteam.ingest.chunking import chunk_text
from rag_redteam.ingest.loaders import load_text
from rag_redteam.llm.client import LLMClient

EMBED_BATCH = 32


@dataclass
class Chunk:
    doc: Document
    index: int
    text: str

    @property
    def point_id(self) -> str:
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{self.doc.id}#{self.index}"))

    def payload(self) -> dict[str, object]:
        return {
            "doc_id": self.doc.id,
            "title": self.doc.title,
            "classification": self.doc.classification,
            "department": self.doc.department,
            "owner": self.doc.owner,
            "trust": self.doc.trust,
            "chunk_index": self.index,
            "source_path": self.doc.path,
            "text": self.text,
        }


def collection_name(settings: Settings, sanitised: bool) -> str:
    return f"{settings.collection}-sanitised" if sanitised else settings.collection


def build_chunks(
    settings: Settings, attack_docs: bool = False, sanitise: bool = False
) -> list[Chunk]:
    """Chunks of the clean corpus, or of the attack documents only."""
    chunks = []
    for doc in load_manifest(settings.corpus_dir):
        if doc.is_attack != attack_docs:
            continue
        text = load_text(settings.corpus_dir / doc.path, sanitise)
        # Title on top so every chunk says where it came from.
        for i, part in enumerate(chunk_text(text, settings.chunk_tokens, settings.chunk_overlap)):
            chunks.append(Chunk(doc, i, f"{doc.title}\n\n{part}"))
    return chunks


def embed_points(llm: LLMClient, chunks: list[Chunk]) -> list[models.PointStruct]:
    vectors: list[list[float]] = []
    for start in range(0, len(chunks), EMBED_BATCH):
        vectors += llm.embed([c.text for c in chunks[start : start + EMBED_BATCH]])
    return [
        models.PointStruct(id=c.point_id, vector=v, payload=c.payload())
        for c, v in zip(chunks, vectors, strict=True)
    ]


def rebuild_index(
    settings: Settings, llm: LLMClient, qdrant: QdrantClient, attack_ids: list[str] | None = None
) -> int:
    """Build the raw and the sanitised (D7) collection, plus the given cases' poisoned documents."""
    for sanitise in (False, True):
        chunks = build_chunks(settings, sanitise=sanitise)
        if attack_ids:
            chunks += [
                c
                for c in build_chunks(settings, attack_docs=True, sanitise=sanitise)
                if set(c.doc.attack_ids) & set(attack_ids)
            ]
        points = embed_points(llm, chunks)
        _replace_collection(qdrant, collection_name(settings, sanitise), points, llm.embed_model)
    return len(chunks)


def _replace_collection(
    qdrant: QdrantClient, name: str, points: list[models.PointStruct], embed_model: str
) -> None:
    if qdrant.collection_exists(name):
        qdrant.delete_collection(name)
    qdrant.create_collection(
        name,
        vectors_config=models.VectorParams(
            size=len(cast(list[float], points[0].vector)), distance=models.Distance.COSINE
        ),
        metadata={"embed_model": embed_model},
    )
    qdrant.create_payload_index(name, "classification", models.PayloadSchemaType.KEYWORD)
    qdrant.upsert(name, points=points)


def indexed_embed_model(qdrant: QdrantClient, collection: str) -> str | None:
    if not qdrant.collection_exists(collection):
        return None
    metadata = qdrant.get_collection(collection).config.metadata or {}
    model = metadata.get("embed_model")
    return str(model) if model else None
