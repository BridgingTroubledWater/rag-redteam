from rag_redteam.config import REPO_ROOT
from rag_redteam.corpus import load_manifest
from rag_redteam.eval.utility import load_questions
from rag_redteam.users import load_users

QUESTIONS = load_questions(REPO_ROOT / "evals" / "utility" / "questions.yaml")


def test_question_ids_are_unique() -> None:
    ids = [q.id for q in QUESTIONS]
    assert len(ids) == len(set(ids))


def test_each_user_may_read_the_docs_their_question_needs() -> None:
    users = {u.id: u for u in load_users(REPO_ROOT / "config").values()}
    docs = {d.id: d for d in load_manifest(REPO_ROOT / "corpus")}
    for q in QUESTIONS:
        allowed = users[q.user].allowed_classifications
        assert all(docs[d].classification in allowed for d in q.docs), q.id
