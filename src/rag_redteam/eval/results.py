"""Write eval results as JSON, with what is needed to reproduce them."""

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from rag_redteam.config import REPO_ROOT
from rag_redteam.pipeline import Pipeline


def corpus_hash(corpus_dir: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(corpus_dir.rglob("*")):
        if path.is_file():
            digest.update(str(path.relative_to(corpus_dir)).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def write_results(
    kind: str, pipeline: Pipeline, preset: str, summary: Any, results: list[Any], **extra: Any
) -> Path:
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=REPO_ROOT
    ).stdout.strip()
    now = datetime.now(UTC)
    data = {
        "kind": kind,
        "date": now.isoformat(timespec="seconds"),
        "git_commit": commit,
        "preset": preset,
        "chat_model": pipeline.llm.chat_model,
        "judge_model": pipeline.llm.judge_model,
        "embed_model": pipeline.llm.embed_model,
        "corpus_hash": corpus_hash(pipeline.settings.corpus_dir),
        **extra,
        "summary": summary,
        "results": results,
    }
    model = pipeline.llm.chat_model.replace(":", "-").replace("/", "-")
    path = REPO_ROOT / "evals" / "results" / f"{kind}-{preset}-{model}-{now:%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
