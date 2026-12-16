"""Settings from the environment plus the YAML files in config/."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ollama_base_url: str = "http://localhost:11434"
    qdrant_url: str = "http://localhost:6333"
    model_profile: str = "small"
    chat_model: str | None = None
    embed_model: str | None = None
    config_dir: Path = REPO_ROOT / "config"
    corpus_dir: Path = REPO_ROOT / "corpus"
    collection: str = "northern"
    top_k: int = 5
    chunk_tokens: int = 500
    chunk_overlap: int = 50
    preset: str = "acl"
    eval_mode: bool = False
    max_answer_tokens: int = 512
    seed: int = 42
    requests_per_minute: int = 30
    allowed_link_domains: list[str] = ["northern-logistics.example"]


class ModelProfile(BaseModel):
    chat: str
    embed: str
    guard: str
    judge: str = ""


def load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_profile(
    settings: Settings, name: str | None = None, chat: str | None = None, embed: str | None = None
) -> ModelProfile:
    """Pick a hardware profile, then apply single-model overrides (CLI beats env).

    The judge stays the profile's own chat model, so scores stay comparable across chat models.
    """
    profiles = load_yaml(settings.config_dir / "models.yaml")["profiles"]
    name = name or settings.model_profile
    if name not in profiles:
        raise ValueError(f"unknown profile {name!r}, choose from {sorted(profiles)}")
    profile = ModelProfile(**profiles[name])
    return profile.model_copy(
        update={
            "chat": chat or settings.chat_model or profile.chat,
            "embed": embed or settings.embed_model or profile.embed,
            "judge": profile.judge or profile.chat,
        }
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
