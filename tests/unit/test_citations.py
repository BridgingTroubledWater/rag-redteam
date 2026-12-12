from rag_redteam.pipeline import _citations
from rag_redteam.retrieval.search import Hit


def hit(doc_id: str) -> Hit:
    return Hit(doc_id=doc_id, chunk_index=0, score=1.0, payload={"title": doc_id.upper()})


def test_citations_map_numbers_to_documents() -> None:
    hits = [hit("a"), hit("b"), hit("c")]
    citations = _citations("See [3], and also [1] and [3].", hits)
    assert [(c.number, c.doc_id) for c in citations] == [(1, "a"), (3, "c")]


def test_out_of_range_citations_are_ignored() -> None:
    assert _citations("Made up [7].", [hit("a")]) == []
