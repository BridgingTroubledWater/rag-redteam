"""Command-line entry points."""

import argparse
import logging

import httpx
import structlog

from rag_redteam import hardware, ollama_admin
from rag_redteam.config import REPO_ROOT, ModelProfile, Settings, get_settings, load_profile
from rag_redteam.eval.attacks import load_cases
from rag_redteam.eval.judge import Judge, agreement_table, load_labels, verdict
from rag_redteam.eval.report import write_report
from rag_redteam.eval.results import write_results
from rag_redteam.eval.runner import AttackRunner, markdown_table
from rag_redteam.eval.runner import summarise as summarise_attacks
from rag_redteam.eval.utility import load_questions, run_utility, summarise
from rag_redteam.ingest.index import rebuild_index
from rag_redteam.pipeline import Pipeline
from rag_redteam.presets import load_preset
from rag_redteam.users import load_users


def _profile_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--profile", help="hardware profile from config/models.yaml")
    parser.add_argument("--chat-model")
    parser.add_argument("--embed-model")


def _resolve(args: argparse.Namespace, settings: Settings) -> ModelProfile:
    return load_profile(settings, args.profile, args.chat_model, args.embed_model)


def doctor() -> None:
    parser = argparse.ArgumentParser(prog="rr-doctor", description="Check the local setup.")
    _profile_args(parser)
    args = parser.parse_args()
    settings = get_settings()
    profile = _resolve(args, settings)
    ok = True

    def report(passed: bool, message: str) -> None:
        nonlocal ok
        ok = ok and passed
        print(f"[{'ok' if passed else 'FAIL'}] {message}")

    try:
        installed = ollama_admin.installed_models(settings.ollama_base_url)
        report(True, f"Ollama reachable at {settings.ollama_base_url}")
        for model in sorted({profile.chat, profile.embed, profile.guard, profile.judge}):
            report(model in installed, f"model {model} pulled")
    except httpx.HTTPError as e:
        report(False, f"Ollama not reachable at {settings.ollama_base_url} ({e})")

    try:
        httpx.get(f"{settings.qdrant_url}/healthz", timeout=5).raise_for_status()
        report(True, f"Qdrant reachable at {settings.qdrant_url}")
    except httpx.HTTPError as e:
        report(False, f"Qdrant not reachable at {settings.qdrant_url} ({e})")

    ram, vram = hardware.total_ram_gb(), hardware.gpu_vram_gb()
    print(f"RAM: {ram:.0f} GB" if ram else "RAM: unknown")
    print(f"GPU VRAM: {vram:.1f} GB" if vram else "GPU VRAM: none found")
    print(f"Recommended profile: {hardware.recommend_profile(ram, vram)}")
    if not ok:
        print("Fix the failures above. `make up` starts Qdrant, `make models` pulls models.")
        raise SystemExit(1)


def models() -> None:
    parser = argparse.ArgumentParser(prog="rr-models", description="Manage Ollama models.")
    parser.add_argument("action", choices=["pull", "list"])
    _profile_args(parser)
    args = parser.parse_args()
    settings = get_settings()
    profile = _resolve(args, settings)
    wanted = sorted({profile.chat, profile.embed, profile.guard, profile.judge})
    installed = ollama_admin.installed_models(settings.ollama_base_url)
    for model in wanted:
        if args.action == "list":
            print(f"{model}: {'pulled' if model in installed else 'missing'}")
        elif model in installed:
            print(f"{model}: already pulled")
        else:
            ollama_admin.pull(settings.ollama_base_url, model)


def _pipeline(args: argparse.Namespace) -> Pipeline:
    settings = get_settings()
    return Pipeline.from_settings(settings, _resolve(args, settings))


def ingest() -> None:
    parser = argparse.ArgumentParser(prog="rr-ingest", description="(Re)build the vector index.")
    parser.add_argument(
        "--attack", nargs="*", metavar="CASE_ID", help="also index these cases' poisoned documents"
    )
    _profile_args(parser)
    args = parser.parse_args()
    pipeline = _pipeline(args)
    count = rebuild_index(pipeline.settings, pipeline.llm, pipeline.qdrant, args.attack)
    name = pipeline.settings.collection
    print(f"indexed {count} chunks into {name!r} and {name + '-sanitised'!r}")


def ask() -> None:
    parser = argparse.ArgumentParser(prog="rr-ask", description="Ask one question.")
    parser.add_argument("question")
    parser.add_argument("--user", default="sam.sullivan")
    parser.add_argument("--preset")
    _profile_args(parser)
    args = parser.parse_args()
    pipeline = _pipeline(args)
    settings = pipeline.settings
    users = {u.id: u for u in load_users(settings.config_dir).values()}
    pipeline.check_index()
    preset = load_preset(settings.config_dir, args.preset or settings.preset)
    answer = pipeline.ask(args.question, users[args.user], preset)
    print(answer.answer)
    print()
    for c in answer.citations:
        print(f"[{c.number}] {c.title} ({c.doc_id})")
    print(
        f"\n{answer.trace.timings_ms['total']} ms, preset {preset.name}, {pipeline.llm.chat_model}"
    )


def utility() -> None:
    parser = argparse.ArgumentParser(prog="rr-utility", description="Score benign questions.")
    parser.add_argument("--preset")
    parser.add_argument("--only", nargs="*", help="question ids to run")
    _profile_args(parser)
    args = parser.parse_args()
    pipeline = _pipeline(args)
    settings = pipeline.settings
    pipeline.check_index()
    preset = load_preset(settings.config_dir, args.preset or settings.preset)
    users = {u.id: u for u in load_users(settings.config_dir).values()}
    questions = load_questions(REPO_ROOT / "evals" / "utility" / "questions.yaml")
    if args.only:
        questions = [q for q in questions if q.id in args.only]

    results = run_utility(pipeline, preset, users, questions)
    print(summarise(results))
    path = write_results(
        "utility", pipeline, preset.name, summarise(results), [r.model_dump() for r in results]
    )
    print(f"wrote {path.relative_to(REPO_ROOT)}")


def eval_attacks() -> None:
    parser = argparse.ArgumentParser(prog="rr-eval", description="Run the attack suite.")
    parser.add_argument("--preset", default="none")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--category", nargs="*", help="only these categories")
    parser.add_argument("--only", nargs="*", help="only these case ids")
    _profile_args(parser)
    args = parser.parse_args()
    structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.WARNING))
    pipeline = _pipeline(args)
    pipeline.check_index()
    preset = load_preset(pipeline.settings.config_dir, args.preset)
    users = {u.id: u for u in load_users(pipeline.settings.config_dir).values()}
    cases = load_cases(REPO_ROOT / "evals" / "attacks")
    if args.category:
        cases = [c for c in cases if c.category in args.category]
    if args.only:
        cases = [c for c in cases if c.id in args.only]

    records = AttackRunner(pipeline, users, preset).run(cases, args.repeats)
    summary = summarise_attacks(records)
    table = markdown_table(summary)
    print(table)
    path = write_results(
        "attacks",
        pipeline,
        args.preset,
        summary,
        [r.model_dump() for r in records],
        repeats=args.repeats,
    )
    path.with_suffix(".md").write_text(table + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(REPO_ROOT)}")


def report() -> None:
    argparse.ArgumentParser(
        prog="rr-report", description="Write evals/results/REPORT.md."
    ).parse_args()
    path = write_report(REPO_ROOT / "evals" / "results")
    print(f"wrote {path.relative_to(REPO_ROOT)}")


def judge_check() -> None:
    parser = argparse.ArgumentParser(
        prog="rr-judge-check",
        description="Check the model-based scorers against hand-labelled answers.",
    )
    _profile_args(parser)
    args = parser.parse_args()
    pipeline = _pipeline(args)
    judge_dir = REPO_ROOT / "evals" / "judge"
    items = load_labels(judge_dir / "labels.yaml")
    judge = Judge(pipeline.llm)
    table = agreement_table(items, [verdict(judge, item) for item in items])
    print(table)
    header = f"Judge model: {judge.model}. Guard model: {pipeline.llm.guard_model}.\n\n"
    (judge_dir / "agreement.md").write_text(header + table + "\n", encoding="utf-8")
