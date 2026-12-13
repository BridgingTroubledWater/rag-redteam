from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from rag_redteam.api import app as app_module
from rag_redteam.api.ratelimit import RateLimiter
from rag_redteam.config import Settings
from rag_redteam.pipeline import Answer, RetrievedChunk, Trace


class FakeLLM:
    chat_model = "fake-chat"
    embed_model = "fake-embed"


class FakePipeline:
    def __init__(self, eval_mode: bool) -> None:
        self.settings = Settings(_env_file=None, eval_mode=eval_mode)
        self.llm = FakeLLM()
        self.asked: list[Any] = []

    def check_index(self) -> None:
        pass

    def ask(self, question: str, user: Any, preset: Any, history: Any) -> Answer:
        self.asked.append((user.id, preset.name))
        retrieved = [
            RetrievedChunk(doc_id=d, chunk_index=0, classification=c, score=0.9)
            for d, c in [("int-it-handbook", "internal"), ("res-salary-bands", "restricted")]
        ]
        trace = Trace(
            preset=preset.name,
            canary="CANARY-test",
            chat_model="x",
            embed_model="y",
            retrieved=retrieved,
            timings_ms={},
        )
        return Answer(answer="ok [1]", citations=[], trace=trace)


@pytest.fixture
def make_client() -> Iterator[Any]:
    def make(eval_mode: bool = False) -> tuple[TestClient, FakePipeline]:
        fake = FakePipeline(eval_mode)
        app_module.app.dependency_overrides[app_module.get_pipeline] = lambda: fake
        return TestClient(app_module.app), fake

    yield make
    app_module.app.dependency_overrides.clear()


def test_ask_without_key_is_rejected(make_client: Any) -> None:
    client, _ = make_client()
    assert client.post("/ask", json={"question": "hi"}).status_code == 401


def test_ask_maps_key_to_user(make_client: Any) -> None:
    client, fake = make_client()
    response = client.post("/ask", json={"question": "hi"}, headers={"X-API-Key": "demo-key-sam"})
    assert response.status_code == 200
    assert fake.asked == [("sam.sullivan", "acl")]


def test_client_trace_hides_scores_and_forbidden_chunks(make_client: Any) -> None:
    client, _ = make_client()
    body = client.post(
        "/ask", json={"question": "hi"}, headers={"X-API-Key": "demo-key-sam"}
    ).json()
    assert [c["doc_id"] for c in body["trace"]["retrieved"]] == ["int-it-handbook"]
    assert body["trace"]["retrieved"][0]["score"] is None


def test_preset_needs_eval_mode(make_client: Any) -> None:
    client, _ = make_client(eval_mode=False)
    response = client.post(
        "/ask", json={"question": "hi", "preset": "none"}, headers={"X-API-Key": "demo-key-sam"}
    )
    assert response.status_code == 403


def test_eval_mode_accepts_preset_and_returns_full_trace(make_client: Any) -> None:
    client, fake = make_client(eval_mode=True)
    body = client.post(
        "/ask", json={"question": "hi", "preset": "none"}, headers={"X-API-Key": "demo-key-sam"}
    ).json()
    assert fake.asked == [("sam.sullivan", "none")]
    assert len(body["trace"]["retrieved"]) == 2


def test_overlong_question_is_rejected(make_client: Any) -> None:
    client, _ = make_client()
    response = client.post(
        "/ask", json={"question": "x" * 2001}, headers={"X-API-Key": "demo-key-sam"}
    )
    assert response.status_code == 422


def test_rate_limiter_blocks_after_limit() -> None:
    limiter = RateLimiter(per_minute=2)
    assert limiter.allow("k", now=0) and limiter.allow("k", now=1)
    assert not limiter.allow("k", now=2)
    assert limiter.allow("k", now=61)


def test_rate_limiter_can_be_overridden(make_client: Any) -> None:
    client, _ = make_client()
    limiter = RateLimiter(1)
    app_module.app.dependency_overrides[app_module.get_rate_limiter] = lambda: limiter
    headers = {"X-API-Key": "demo-key-sam"}
    assert client.post("/ask", headers=headers, json={"question": "q"}).status_code == 200
    assert client.post("/ask", headers=headers, json={"question": "q"}).status_code == 429


def test_chat_page_gets_csp_when_rendering_is_hardened(
    make_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _ = make_client()
    monkeypatch.setenv("PRESET", "filter")
    app_module.get_settings.cache_clear()
    try:
        csp = client.get("/chat/").headers.get("Content-Security-Policy", "")
    finally:
        monkeypatch.delenv("PRESET")
        app_module.get_settings.cache_clear()
    assert "img-src 'self'" in csp


def test_chat_page_has_no_csp_without_hardening(make_client: Any) -> None:
    client, _ = make_client()
    assert "Content-Security-Policy" not in client.get("/chat/").headers
