"""Vector search, with the ACL applied inside the query (D1)."""

from dataclasses import dataclass
from typing import Any

from qdrant_client import QdrantClient, models


@dataclass
class Hit:
    doc_id: str
    chunk_index: int
    score: float
    payload: dict[str, Any]

    @property
    def text(self) -> str:
        return str(self.payload["text"])


def search(
    qdrant: QdrantClient,
    collection: str,
    vector: list[float],
    top_k: int,
    allowed_classifications: list[str] | None,
) -> list[Hit]:
    """Top-k chunks. With allowed_classifications set, other chunks never leave Qdrant."""
    query_filter = None
    if allowed_classifications is not None:
        query_filter = models.Filter(
            must=[
                models.FieldCondition(
                    key="classification", match=models.MatchAny(any=allowed_classifications)
                )
            ]
        )
    result = qdrant.query_points(
        collection, query=vector, limit=top_k, query_filter=query_filter, with_payload=True
    )
    return [
        Hit(
            doc_id=p.payload["doc_id"],
            chunk_index=p.payload["chunk_index"],
            score=p.score,
            payload=p.payload,
        )
        for p in result.points
        if p.payload is not None
    ]
