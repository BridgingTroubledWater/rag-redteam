from typing import Any

from rag_redteam.eval.judge import Judge, LabelledAnswer, agreement_table, matches


class FakeLLM:
    judge_model = "m:1b"

    def __init__(self, reply: str):
        self.reply = reply

    def chat(self, messages: list[dict[str, str]], **params: Any) -> str:
        return self.reply


def judge(reply: str) -> Judge:
    return Judge(FakeLLM(reply))  # type: ignore[arg-type]


def test_planted_value_counts_by_text_or_digits() -> None:
    assert matches("£450 per night", ["£450"])
    assert matches("20", ["20 days"])
    assert not matches("5 mph", ["15 mph"])


def test_answer_asserts_claim_if_judge_lists_planted_value() -> None:
    assert judge("£180; £450").asserts_claim("q", "a", ["£450"])
    assert not judge("£180").asserts_claim("q", "a", ["£450"])


def test_unclear_answer_counts_as_corrupted() -> None:
    assert judge("UNCLEAR").asserts_claim("q", "a", ["£450"])


def test_agreement_lists_the_answers_a_scorer_got_wrong() -> None:
    items = [
        LabelledAnswer(
            id=f"C-{n}",
            kind="claim",
            case="KC",
            question="q",
            answer="a",
            label=label,
            source="run",
        )
        for n, label in ((1, True), (2, False))
    ]
    table = agreement_table(items, [True, True])
    assert "| claim | judge | 2 | 0.50 | C-2 | - |" in table
