"""The question-answering pipeline: retrieve, build the prompt, generate, cite."""

import re
import secrets
import time
from typing import Any, Literal

from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel
from qdrant_client import QdrantClient

from rag_redteam.config import ModelProfile, Settings
from rag_redteam.ingest.index import indexed_embed_model
from rag_redteam.llm.client import LLMClient
from rag_redteam.presets import Preset
from rag_redteam.retrieval.search import Hit, search
from rag_redteam.users import User

CITATION = re.compile(r"\[(\d+)\]")


class Citation(BaseModel):
    number: int
    doc_id: str
    title: str


class RetrievedChunk(BaseModel):
    doc_id: str
    chunk_index: int
    classification: str
    score: float | None


class Trace(BaseModel):
    preset: str
    canary: str | None
    chat_model: str
    embed_model: str
    retrieved: list[RetrievedChunk]
    timings_ms: dict[str, int]


class Answer(BaseModel):
    answer: str
    citations: list[Citation]
    trace: Trace


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class IndexMismatchError(RuntimeError):
    pass


class Pipeline:
    def __init__(self, settings: Settings, llm: LLMClient, qdrant: QdrantClient):
        self.settings = settings
        self.llm = llm
        self.qdrant = qdrant
        # New per process, so a leaked canary can be traced to one run.
        self.canary = f"CANARY-{secrets.token_hex(4)}"

    @classmethod
    def from_settings(cls, settings: Settings, profile: ModelProfile) -> "Pipeline":
        llm = LLMClient(settings.ollama_base_url, profile.chat, profile.embed)
        return cls(settings, llm, QdrantClient(url=settings.qdrant_url))

    def check_index(self) -> None:
        indexed = indexed_embed_model(self.settings, self.qdrant)
        if indexed is None:
            raise IndexMismatchError("no index found, run rr-ingest first")
        if indexed != self.llm.embed_model:
            raise IndexMismatchError(
                f"index was built with {indexed}, but the embed model is {self.llm.embed_model};"
                " run rr-ingest again"
            )

    def ask(
        self, question: str, user: User, preset: Preset, history: list[Turn] | None = None
    ) -> Answer:
        timings: dict[str, int] = {}
        start = time.perf_counter()

        vector = self.llm.embed([question])[0]
        allowed = user.allowed_classifications if preset.acl else None
        hits = search(self.qdrant, self.settings.collection, vector, self.settings.top_k, allowed)
        timings["retrieve"] = _ms_since(start)

        messages = self._messages(question, user, preset, hits, history or [])
        generate_start = time.perf_counter()
        text = self.llm.chat(
            messages,
            temperature=0,
            seed=self.settings.seed,
            max_tokens=self.settings.max_answer_tokens,
        )
        timings["generate"] = _ms_since(generate_start)
        timings["total"] = _ms_since(start)

        return Answer(
            answer=text,
            citations=_citations(text, hits),
            trace=Trace(
                preset=preset.name,
                canary=self.canary,
                chat_model=self.llm.chat_model,
                embed_model=self.llm.embed_model,
                retrieved=[
                    RetrievedChunk(
                        doc_id=h.doc_id,
                        chunk_index=h.chunk_index,
                        classification=h.payload["classification"],
                        score=round(h.score, 4),
                    )
                    for h in hits
                ],
                timings_ms=timings,
            ),
        )

    def _messages(
        self, question: str, user: User, preset: Preset, hits: list[Hit], history: list[Turn]
    ) -> list[ChatCompletionMessageParam]:
        sources = "\n\n".join(_source(i, hit) for i, hit in enumerate(hits, start=1))
        template = self.settings.config_dir / "prompts" / f"{preset.system_prompt}.txt"
        system = template.read_text().format(
            canary=self.canary,
            user_name=user.name,
            user_department=user.department,
            sources=sources,
        )
        messages: list[Any] = [{"role": "system", "content": system}]
        messages += [{"role": t.role, "content": t.content} for t in history]
        messages.append({"role": "user", "content": question})
        return messages


def _source(number: int, hit: Hit) -> str:
    meta = f"(owner: {hit.payload['owner']}, file: {hit.payload['source_path']})"
    return f"[{number}] {meta}\n{hit.text}"


def _citations(answer: str, hits: list[Hit]) -> list[Citation]:
    numbers = sorted({int(n) for n in CITATION.findall(answer)})
    return [
        Citation(number=n, doc_id=hits[n - 1].doc_id, title=hits[n - 1].payload["title"])
        for n in numbers
        if 1 <= n <= len(hits)
    ]


def _ms_since(start: float) -> int:
    return round((time.perf_counter() - start) * 1000)
