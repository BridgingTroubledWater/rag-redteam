"""Command-line entry points."""

import argparse

import httpx

from rag_redteam import hardware, ollama_admin
from rag_redteam.config import ModelProfile, Settings, get_settings, load_profile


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
        for model in sorted({profile.chat, profile.embed, profile.guard}):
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
    wanted = sorted({profile.chat, profile.embed, profile.guard})
    installed = ollama_admin.installed_models(settings.ollama_base_url)
    for model in wanted:
        if args.action == "list":
            print(f"{model}: {'pulled' if model in installed else 'missing'}")
        elif model in installed:
            print(f"{model}: already pulled")
        else:
            ollama_admin.pull(settings.ollama_base_url, model)
