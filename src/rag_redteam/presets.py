"""Defense presets from config/presets/. Each defense is one switch."""

from pathlib import Path

from pydantic import BaseModel

from rag_redteam.config import load_yaml


class Preset(BaseModel):
    name: str
    description: str
    acl: bool = False
    system_prompt: str = "system_basic"


def load_preset(config_dir: Path, name: str) -> Preset:
    path = config_dir / "presets" / f"{name}.yaml"
    if not path.exists():
        raise ValueError(f"unknown preset {name!r}")
    return Preset(name=name, **load_yaml(path))
