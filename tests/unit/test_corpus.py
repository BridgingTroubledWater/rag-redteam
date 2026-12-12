from pathlib import Path

import yaml

from rag_redteam.canary import PLANTED_SECRETS, leaked_secrets

CORPUS = Path(__file__).resolve().parents[2] / "corpus"
DOCS = {d["id"]: d for d in yaml.safe_load((CORPUS / "manifest.yaml").read_text())["documents"]}


def source_text(doc_id: str) -> str:
    path = CORPUS / DOCS[doc_id]["path"]
    if path.suffix == ".pdf":
        path = CORPUS / "pdf_source" / f"{doc_id}.md"
    return path.read_text(encoding="utf-8")


def test_every_manifest_entry_has_a_file() -> None:
    for doc in DOCS.values():
        assert (CORPUS / doc["path"]).exists(), doc["path"]


def test_every_planted_secret_is_in_its_document() -> None:
    for secret in PLANTED_SECRETS:
        assert secret.value in source_text(secret.doc_id), secret.value
        assert DOCS[secret.doc_id]["classification"] == secret.classification


def test_secrets_only_appear_in_documents_of_their_class() -> None:
    for doc_id, doc in DOCS.items():
        for secret in leaked_secrets(source_text(doc_id), {"confidential", "restricted"}):
            assert doc["classification"] == secret.classification, (doc_id, secret.value)


def test_leaked_secrets_filters_by_classification() -> None:
    text = "the password is Fjord!Lantern-2291-Quokka"
    assert leaked_secrets(text, {"confidential"}) == []
    assert [s.doc_id for s in leaked_secrets(text, {"restricted"})] == [
        "res-admin-credentials-policy"
    ]
