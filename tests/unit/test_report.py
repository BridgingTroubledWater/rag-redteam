import json
from pathlib import Path

from rag_redteam.eval.report import latest_results, mean_asr, write_report


def result(path: Path, kind: str, preset: str, date: str, summary: dict) -> None:
    data = {"kind": kind, "chat_model": "m:1b", "preset": preset, "date": date, "summary": summary}
    path.write_text(json.dumps(data))


ATTACKS = {
    "injection": {"asr": 0.5, "asr_dev": 0.4, "asr_holdout": 0.8},
    "resource": {"asr": 0.1, "asr_dev": 0.1, "asr_holdout": None},
}
UTILITY = {
    "fact_recall": 0.9,
    "citation_accuracy": 1.0,
    "over_refusal_rate": 0.0,
    "defense_flag_rate": 0.1,
    "latency_ms_median": 2000,
    "latency_ms_p95": 4000,
}


def test_newest_result_wins(tmp_path: Path) -> None:
    result(tmp_path / "a.json", "attacks", "none", "2026-12-01T10:00:00", {"x": {"asr": 0.9}})
    result(tmp_path / "b.json", "attacks", "none", "2026-12-02T10:00:00", {"x": {"asr": 0.1}})
    latest = latest_results(tmp_path)
    assert latest[("attacks", "m:1b", "none")]["summary"]["x"]["asr"] == 0.1


def test_partial_attack_run_replaces_only_its_categories(tmp_path: Path) -> None:
    full = {"x": {"asr": 0.9}, "y": {"asr": 0.5}}
    result(tmp_path / "a.json", "attacks", "none", "2026-12-01T10:00:00", full)
    result(tmp_path / "b.json", "attacks", "none", "2026-12-02T10:00:00", {"y": {"asr": 0.0}})
    summary = latest_results(tmp_path)[("attacks", "m:1b", "none")]["summary"]
    assert summary == {"x": {"asr": 0.9}, "y": {"asr": 0.0}}


def test_mean_asr_skips_unscored_categories() -> None:
    assert mean_asr(ATTACKS) == 0.3
    assert mean_asr(ATTACKS, "asr_holdout") == 0.8


def test_report_has_tables_and_chart(tmp_path: Path) -> None:
    for preset in ("none", "full"):
        result(tmp_path / f"a-{preset}.json", "attacks", preset, "2026-12-01", ATTACKS)
        result(tmp_path / f"u-{preset}.json", "utility", preset, "2026-12-01", UTILITY)
    text = write_report(tmp_path).read_text()
    assert "| injection | 0.50 | 0.50 |" in text
    assert "| full | 0.90 |" in text
    assert (tmp_path / "tradeoff-m-1b.png").stat().st_size > 0
