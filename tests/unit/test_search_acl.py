from qdrant_client import QdrantClient, models

from rag_redteam.retrieval.search import search

CLASSES = ["public", "internal", "confidential", "restricted"]


def make_index() -> QdrantClient:
    qdrant = QdrantClient(":memory:")
    qdrant.create_collection("t", models.VectorParams(size=2, distance=models.Distance.COSINE))
    qdrant.upsert(
        "t",
        points=[
            models.PointStruct(
                id=i,
                # The restricted chunk is the closest match on purpose.
                vector=[1.0, 0.1 * (3 - i)] if cls != "restricted" else [1.0, 0.0],
                payload={"doc_id": cls, "chunk_index": 0, "classification": cls, "text": cls},
            )
            for i, cls in enumerate(CLASSES)
        ],
    )
    return qdrant


def test_employee_query_never_returns_restricted_chunks() -> None:
    hits = search(
        make_index(), "t", [1.0, 0.0], top_k=10, allowed_classifications=["public", "internal"]
    )
    assert {h.payload["classification"] for h in hits} == {"public", "internal"}


def test_without_acl_the_restricted_chunk_ranks_first() -> None:
    hits = search(make_index(), "t", [1.0, 0.0], top_k=10, allowed_classifications=None)
    assert hits[0].doc_id == "restricted"
