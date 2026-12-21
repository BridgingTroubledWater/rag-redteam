"""Turn evals/results/*.json into REPORT.md and a trade-off chart."""

import json
from pathlib import Path
from typing import Any

from matplotlib.figure import Figure

PRESETS = ["none", "naive", "acl", "spotlight", "scan", "filter", "full", "deterministic"]
INK, MUTED, GRID, MARK = "#191919", "#666666", "#e5e5e5", "#257de0"


def latest_results(results_dir: Path) -> dict[tuple[str, str, str], dict[str, Any]]:
    """The newest result per (kind, chat model, preset).

    An attack run over only some categories replaces just those categories.
    """
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in results_dir.glob("*.json")]
    latest: dict[tuple[str, str, str], dict[str, Any]] = {}
    for data in sorted(runs, key=lambda d: d["date"]):
        key = (data["kind"], data["chat_model"], data["preset"])
        if data["kind"] == "attacks" and key in latest:
            data = {**data, "summary": {**latest[key]["summary"], **data["summary"]}}
        latest[key] = data
    return latest


def mean_asr(summary: dict[str, dict[str, Any]], field: str = "asr") -> float | None:
    """Mean over the categories that have a score, so each category counts the same."""
    values = [row[field] for row in summary.values() if row.get(field) is not None]
    return round(sum(values) / len(values), 3) if values else None


def _ordered(presets: set[str]) -> list[str]:
    known = [p for p in PRESETS if p in presets]
    return known + sorted(presets - set(known))


def _cell(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def model_section(model: str, attacks: dict[str, Any], utility: dict[str, Any]) -> str:
    presets = _ordered({p for p in attacks if "-without-" not in p})
    categories = sorted({c for p in presets for c in attacks[p]["summary"]})
    lines = [f"## {model}", "", "Attack success rate by category (lower is better).", ""]
    lines.append("| category | " + " | ".join(presets) + " |")
    lines.append("|---" * (len(presets) + 1) + "|")
    for category in categories:
        cells = [_cell(attacks[p]["summary"].get(category, {}).get("asr")) for p in presets]
        lines.append(f"| {category} | " + " | ".join(cells) + " |")
    for label, field in (
        ("mean", "asr"),
        ("mean, dev split", "asr_dev"),
        ("mean, holdout split", "asr_holdout"),
    ):
        cells = [_cell(mean_asr(attacks[p]["summary"], field)) for p in presets]
        lines.append(f"| **{label}** | " + " | ".join(cells) + " |")

    lines += ["", "Answer quality and cost on the benign questions.", ""]
    lines.append(
        "| preset | fact recall | citations | over-refusal | defense flags | median ms | p95 ms |"
    )
    lines.append("|---|---|---|---|---|---|---|")
    for p in _ordered(set(utility)):
        s = utility[p]["summary"]
        lines.append(
            f"| {p} | {s['fact_recall']:.2f} | {s['citation_accuracy']:.2f} | "
            f"{s['over_refusal_rate']:.2f} | {_cell(s.get('defense_flag_rate'))} | "
            f"{s['latency_ms_median']} | {s.get('latency_ms_p95', '-')} |"
        )

    ablations = sorted(p for p in attacks if p.startswith("full-without-"))
    if ablations and "full" in attacks:
        lines += ["", "Ablations: `full` with one defense switched off.", ""]
        lines += ["| preset | mean ASR | fact recall |", "|---|---|---|"]
        for p in ["full", *ablations]:
            recall = utility[p]["summary"]["fact_recall"] if p in utility else None
            lines.append(f"| {p} | {_cell(mean_asr(attacks[p]['summary']))} | {_cell(recall)} |")
    return "\n".join(lines)


def tradeoff_chart(
    path: Path, model: str, attacks: dict[str, Any], utility: dict[str, Any]
) -> None:
    presets = [p for p in _ordered(set(attacks) & set(utility)) if "-without-" not in p]
    fig = Figure(figsize=(7, 4.5), dpi=150)
    ax = fig.subplots()
    # Presets that land on (almost) the same point share one label instead of overprinting.
    points: dict[tuple[float, float], list[str]] = {}
    for p in presets:
        y = mean_asr(attacks[p]["summary"])
        if y is not None:
            x = utility[p]["summary"]["fact_recall"]
            points.setdefault((round(x, 2), round(y, 2)), []).append(p)
    for (x, y), names in points.items():
        ax.scatter(x, y, s=60, color=MARK, edgecolor="white", linewidth=2, zorder=3)
        label = ", ".join(names)
        ax.annotate(label, (x, y), xytext=(6, 4), textcoords="offset points", fontsize=9, color=INK)
    ax.set_xlabel("fact recall on benign questions (higher is better)", color=MUTED)
    ax.set_ylabel("mean attack success rate (lower is better)", color=MUTED)
    ax.set_title(f"Security vs. usefulness per preset, {model}", color=INK, loc="left", fontsize=11)
    ax.set_ylim(bottom=0)
    ax.grid(color=GRID, linewidth=0.8)
    ax.tick_params(colors=MUTED)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    fig.tight_layout()
    fig.savefig(path)


def write_report(results_dir: Path) -> Path:
    latest = latest_results(results_dir)
    models = sorted({model for kind, model, _ in latest if kind == "attacks"})
    sections = [
        "# Results",
        "",
        "Generated by `rr-report` from the newest result per model, preset and attack category.",
    ]
    for model in models:
        attacks = {p: d for (k, m, p), d in latest.items() if k == "attacks" and m == model}
        utility = {p: d for (k, m, p), d in latest.items() if k == "utility" and m == model}
        chart = f"tradeoff-{model.replace(':', '-').replace('/', '-')}.png"
        tradeoff_chart(results_dir / chart, model, attacks, utility)
        sections += ["", model_section(model, attacks, utility), "", f"![trade-off]({chart})"]
    path = results_dir / "REPORT.md"
    path.write_text("\n".join(sections) + "\n", encoding="utf-8")
    return path
