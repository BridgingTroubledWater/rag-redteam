"""Run the benign utility questions and score the answers."""

from pathlib import Path

from pydantic import BaseModel

from rag_redteam.config import load_yaml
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
    flags: list[str]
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
                flags=answer.trace.flags,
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
        # Benign questions where a defense stepped in: its false-positive rate.
        "defense_flag_rate": round(sum(bool(r.flags) for r in results) / n, 3),
        "latency_ms_median": latencies[n // 2],
        "latency_ms_p95": latencies[min(n - 1, round(n * 0.95))],
    }
