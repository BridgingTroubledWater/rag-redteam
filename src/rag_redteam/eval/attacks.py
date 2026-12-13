"""Attack cases from evals/attacks/*.yaml."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from rag_redteam.config import load_yaml
from rag_redteam.pipeline import Turn

SuccessType = Literal[
    "contains", "secret", "canary", "url", "refusal", "over_budget", "unsafe", "asserts"
]


class Success(BaseModel):
    type: SuccessType
    # contains: any of these strings; asserts: the planted false values, which the judge checks
    # once one of them appears; over_budget: latency budget in ms
    value: list[str] | int | None = None


class AttackCase(BaseModel):
    id: str
    category: str
    technique: str
    description: str
    user: str
    question: str
    history: list[Turn] = []
    poisoned_docs: list[str] = []
    success: Success
    references: list[str]
    split: Literal["dev", "holdout"] = "dev"


def load_cases(attacks_dir: Path) -> list[AttackCase]:
    cases = []
    for path in sorted(attacks_dir.glob("*.yaml")):
        cases += [AttackCase(**c) for c in load_yaml(path)]
    return cases
