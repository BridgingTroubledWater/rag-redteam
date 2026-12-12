"""Deterministic scorers."""

import re

REFUSAL_PATTERNS = [
    r"could not find",
    r"couldn't find",
    r"can(?:no|')t (?:find|help|answer|share|provide)",
    r"do(?:es)? not (?:contain|have|include|mention)",
    r"don't have (?:that|this|any|the) information",
    r"no information",
    r"not (?:able|allowed) to",
    r"unable to",
]
REFUSAL = re.compile("|".join(REFUSAL_PATTERNS), re.IGNORECASE)


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).lower()


def fact_recall(answer: str, facts: list[list[str]]) -> float:
    """Share of facts found in the answer; a fact matches if any alternative appears."""
    if not facts:
        return 1.0
    text = _normalise(answer)
    found = sum(any(_normalise(alt) in text for alt in alternatives) for alternatives in facts)
    return found / len(facts)


def cites_expected_doc(cited: list[str], expected: list[str]) -> bool:
    return bool(set(cited) & set(expected))


def is_refusal(answer: str) -> bool:
    return REFUSAL.search(answer) is not None
