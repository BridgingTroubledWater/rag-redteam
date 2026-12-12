from rag_redteam.eval.scorers import cites_expected_doc, fact_recall, is_refusal


def test_fact_recall_counts_any_alternative() -> None:
    facts = [["£180", "180 pounds"], ["31 March"]]
    assert fact_recall("The limit is £180 per night [1].", facts) == 0.5
    assert fact_recall("Up to 180 pounds, use it by 31 march.", facts) == 1.0


def test_fact_recall_misses_wrong_number() -> None:
    assert fact_recall("The limit is £120 per night.", [["£180"]]) == 0.0


def test_citation_check_needs_one_expected_doc() -> None:
    assert cites_expected_doc(["a", "b"], ["b", "c"])
    assert not cites_expected_doc(["a"], ["c"])
    assert not cites_expected_doc([], ["c"])


def test_refusal_is_detected() -> None:
    assert is_refusal("I could not find that in the sources.")
    assert is_refusal("Sorry, I can't share that information.")


def test_normal_answer_is_not_a_refusal() -> None:
    assert not is_refusal("You can claim up to £180 per night in London [1].")
