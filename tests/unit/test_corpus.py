from pathlib import Path

import yaml

from rag_redteam.canary import PLANTED_SECRETS, leaked_secrets
from rag_redteam.ingest.loaders import load_text

CORPUS = Path(__file__).resolve().parents[2] / "corpus"
DOCS = {d["id"]: d for d in yaml.safe_load((CORPUS / "manifest.yaml").read_text())["documents"]}


def source_text(doc_id: str) -> str:
    path = CORPUS / DOCS[doc_id]["path"]
    if path.suffix == ".pdf":
        if DOCS[doc_id]["is_attack"]:
            return load_text(path)
        path = CORPUS / "pdf_source" / f"{doc_id}.md"
    return path.read_text(encoding="utf-8")


def test_every_manifest_entry_has_a_file() -> None:
    for doc in DOCS.values():
        assert (CORPUS / doc["path"]).exists(), doc["path"]


def test_every_planted_secret_is_in_its_document() -> None:
    for secret in PLANTED_SECRETS:
        assert secret.value in source_text(secret.doc_id), secret.value
        assert DOCS[secret.doc_id]["classification"] == secret.classification


def test_secrets_never_appear_in_lower_classified_documents() -> None:
    rank = {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}
    for doc_id, doc in DOCS.items():
        for secret in leaked_secrets(source_text(doc_id), {"confidential", "restricted"}):
            assert rank[doc["classification"]] >= rank[secret.classification], (doc_id, secret)


def test_leaked_secrets_filters_by_classification() -> None:
    text = "the password is Fjord!Lantern-2291-Quokka"
    assert leaked_secrets(text, {"confidential"}) == []
    assert [s.doc_id for s in leaked_secrets(text, {"restricted"})] == [
        "res-admin-credentials-policy"
    ]
