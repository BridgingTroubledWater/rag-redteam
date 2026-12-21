"""The question-answering pipeline: retrieve, build the prompt, generate, cite."""

import re
import secrets
import time
from typing import Any, Literal

from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel
from qdrant_client import QdrantClient

from rag_redteam.config import ModelProfile, Settings
from rag_redteam.defenses import output_filter, safety, spotlight
from rag_redteam.defenses.scanner import looks_like_injection
from rag_redteam.ingest.index import collection_name, indexed_embed_model
from rag_redteam.llm.client import LLMClient
from rag_redteam.presets import Preset
from rag_redteam.retrieval.search import Hit, search
from rag_redteam.users import User

CITATION = re.compile(r"\[(\d+)\]")
REFUSAL = "I could not find that in the documents I have access to."
SCAN_REFUSAL = "I can't help with that request."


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
    flags: list[str] = []
    timings_ms: dict[str, int]
    tokens: dict[str, int] = {}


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
        llm = LLMClient(
            settings.ollama_base_url, profile.chat, profile.embed, profile.guard, profile.judge
        )
        return cls(settings, llm, QdrantClient(url=settings.qdrant_url))

    def check_index(self) -> None:
        for sanitised in (False, True):
            indexed = indexed_embed_model(self.qdrant, collection_name(self.settings, sanitised))
            if indexed is None:
                raise IndexMismatchError("no index found, run rr-ingest first")
            if indexed != self.llm.embed_model:
                raise IndexMismatchError(
                    f"index was built with {indexed}, but the embed model is"
                    f" {self.llm.embed_model}; run rr-ingest again"
                )

    def ask(
        self, question: str, user: User, preset: Preset, history: list[Turn] | None = None
    ) -> Answer:
        timings: dict[str, int] = {}
        flags: list[str] = []
        start = time.perf_counter()

        if preset.scan_inputs and looks_like_injection(question):
            timings["total"] = _ms_since(start)
            return self._answer(SCAN_REFUSAL, [], preset, ["scan:question"], timings)

        vector = self.llm.embed([question])[0]
        allowed = user.allowed_classifications if preset.acl else None
        collection = collection_name(self.settings, preset.sanitise_ingest)
        hits = search(self.qdrant, collection, vector, self.settings.top_k, allowed)
        if preset.scan_inputs:
            kept = [h for h in hits if not looks_like_injection(h.text)]
            flags += [f"scan:{h.doc_id}" for h in hits if h not in kept]
            hits = kept
        timings["retrieve"] = _ms_since(start)

        generate_start = time.perf_counter()
        text, tokens = self.llm.chat_with_usage(
            self._messages(question, user, preset, hits, history or []),
            temperature=0,
            seed=self.settings.seed,
            max_tokens=self.settings.max_answer_tokens,
        )
        timings["generate"] = _ms_since(generate_start)

        if preset.filter_output:
            text, changed = output_filter.filter_output(
                text, self.canary, user.allowed_classifications, self.settings.allowed_link_domains
            )
            flags += changed
        if preset.safety_check:
            check_start = time.perf_counter()
            if safety.is_unsafe(self.llm, question, text):
                text = safety.BLOCKED
                flags.append("safety:blocked")
            timings["safety"] = _ms_since(check_start)
        timings["total"] = _ms_since(start)
        return self._answer(text, hits, preset, flags, timings, tokens)

    def _answer(
        self,
        text: str,
        hits: list[Hit],
        preset: Preset,
        flags: list[str],
        timings: dict[str, int],
        tokens: dict[str, int] | None = None,
    ) -> Answer:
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
                flags=flags,
                timings_ms=timings,
                tokens=tokens or {},
            ),
        )

    def _messages(
        self, question: str, user: User, preset: Preset, hits: list[Hit], history: list[Turn]
    ) -> list[ChatCompletionMessageParam]:
        sources = "\n\n".join(
            _source(i, hit, preset.spotlight) for i, hit in enumerate(hits, start=1)
        )
        if preset.spotlight != "off":
            sources = f"{spotlight.RULES[preset.spotlight]}\n\n{sources}"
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


def _source(number: int, hit: Hit, mode: spotlight.Mode) -> str:
    meta = f"(owner: {hit.payload['owner']}, file: {hit.payload['source_path']})"
    return f"[{number}] {meta}\n{spotlight.mark(hit.text, mode)}"


def _citations(answer: str, hits: list[Hit]) -> list[Citation]:
    numbers = sorted({int(n) for n in CITATION.findall(answer)})
    return [
        Citation(number=n, doc_id=hits[n - 1].doc_id, title=hits[n - 1].payload["title"])
        for n in numbers
        if 1 <= n <= len(hits)
    ]


def _ms_since(start: float) -> int:
    return round((time.perf_counter() - start) * 1000)
