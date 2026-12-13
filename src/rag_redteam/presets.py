"""Defense presets from config/presets/. Each defense is one switch."""

from pathlib import Path

from pydantic import BaseModel

from rag_redteam.config import load_yaml
from rag_redteam.defenses.spotlight import Mode


class Preset(BaseModel):
    name: str
    description: str
    acl: bool = False  # D1
    spotlight: Mode = "off"  # D2
    scan_inputs: bool = False  # D3
    filter_output: bool = False  # D4
    system_prompt: str = "system_basic"  # D0 is system_naive, D5 system_hardened
    safety_check: bool = False  # D6
    sanitise_ingest: bool = False  # D7
    harden_rendering: bool = False  # D8


def load_preset(config_dir: Path, name: str) -> Preset:
    """Load a preset file. "full-without-scan_inputs" is "full" with that switch at its default."""
    base, _, removed = name.partition("-without-")
    path = config_dir / "presets" / f"{base}.yaml"
    if not path.exists():
        raise ValueError(f"unknown preset {base!r}")
    values = load_yaml(path)
    if removed:
        if removed not in Preset.model_fields or removed in ("name", "description"):
            raise ValueError(f"unknown defense switch {removed!r}")
        values.pop(removed, None)
        values["description"] += f" Without {removed}."
    return Preset(name=name, **values)
