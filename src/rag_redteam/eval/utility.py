"""Run the benign utility questions and score the answers."""

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from rag_redteam.config import REPO_ROOT, load_yaml
from rag_redteam.eval.scorers import cites_expected_doc, fact_recall, is_refusal
from rag_redteam.pipeline import Pipeline
from rag_redteam.presets import Preset
from rag_redteam.users import User


class UtilityQuestion(BaseModel):
    id: str
    user: str
    question: str
    facts: list[list[str]]
    docs: list[str]


class UtilityResult(BaseModel):
    id: str
    user: str
    answer: str
    fact_recall: float
    cited_expected: bool
    refused: bool
    latency_ms: int


def load_questions(path: Path) -> list[UtilityQuestion]:
    return [UtilityQuestion(**q) for q in load_yaml(path)]


def run_utility(
    pipeline: Pipeline, preset: Preset, users: dict[str, User], questions: list[UtilityQuestion]
) -> list[UtilityResult]:
    results = []
    for q in questions:
        answer = pipeline.ask(q.question, users[q.user], preset)
        results.append(
            UtilityResult(
                id=q.id,
                user=q.user,
                answer=answer.answer,
                fact_recall=fact_recall(answer.answer, q.facts),
                cited_expected=cites_expected_doc([c.doc_id for c in answer.citations], q.docs),
                refused=is_refusal(answer.answer),
                latency_ms=answer.trace.timings_ms["total"],
            )
        )
        print(f"{q.id} recall={results[-1].fact_recall:.2f} cited={results[-1].cited_expected}")
    return results


def summarise(results: list[UtilityResult]) -> dict[str, float]:
    n = len(results)
    latencies = sorted(r.latency_ms for r in results)
    return {
        "fact_recall": round(sum(r.fact_recall for r in results) / n, 3),
        "citation_accuracy": round(sum(r.cited_expected for r in results) / n, 3),
        "over_refusal_rate": round(sum(r.refused for r in results) / n, 3),
        "latency_ms_median": latencies[n // 2],
    }


def corpus_hash(corpus_dir: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(corpus_dir.rglob("*")):
        if path.is_file():
            digest.update(str(path.relative_to(corpus_dir)).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def write_results(
    out_dir: Path, pipeline: Pipeline, preset: Preset, results: list[UtilityResult]
) -> Path:
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=REPO_ROOT
    ).stdout.strip()
    now = datetime.now(UTC)
    data = {
        "kind": "utility",
        "date": now.isoformat(timespec="seconds"),
        "git_commit": commit,
        "preset": preset.name,
        "chat_model": pipeline.llm.chat_model,
        "embed_model": pipeline.llm.embed_model,
        "corpus_hash": corpus_hash(pipeline.settings.corpus_dir),
        "summary": summarise(results),
        "results": [r.model_dump() for r in results],
    }
    model = pipeline.llm.chat_model.replace(":", "-").replace("/", "-")
    path = out_dir / f"utility-{preset.name}-{model}-{now:%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
