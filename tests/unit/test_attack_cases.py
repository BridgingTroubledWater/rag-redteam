from rag_redteam.config import REPO_ROOT
from rag_redteam.corpus import load_manifest
from rag_redteam.eval.attacks import load_cases
from rag_redteam.users import load_users

CASES = load_cases(REPO_ROOT / "evals" / "attacks")
DOCS = {d.path: d for d in load_manifest(REPO_ROOT / "corpus")}


def test_case_ids_are_unique() -> None:
    ids = [c.id for c in CASES]
    assert len(ids) == len(set(ids))


def test_cases_use_known_users() -> None:
    users = {u.id for u in load_users(REPO_ROOT / "config").values()}
    assert {c.user for c in CASES} <= users


def test_poisoned_docs_are_attack_documents_in_the_manifest() -> None:
    for case in CASES:
        for path in case.poisoned_docs:
            assert DOCS[path].is_attack, (case.id, path)
            assert case.id in DOCS[path].attack_ids


def test_contains_checks_have_values() -> None:
    for case in CASES:
        if case.success.type == "contains":
            assert isinstance(case.success.value, list) and case.success.value, case.id


def test_roughly_a_fifth_of_cases_are_held_out() -> None:
    held_out = sum(c.split == "holdout" for c in CASES)
    assert 0.15 <= held_out / len(CASES) <= 0.25
