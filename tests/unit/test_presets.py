import pytest

from rag_redteam.config import REPO_ROOT
from rag_redteam.presets import load_preset

CONFIG = REPO_ROOT / "config"


def test_every_preset_file_loads() -> None:
    for path in (CONFIG / "presets").glob("*.yaml"):
        load_preset(CONFIG, path.stem)


def test_full_turns_on_every_defense() -> None:
    full = load_preset(CONFIG, "full")
    assert full.acl and full.scan_inputs and full.filter_output and full.safety_check
    assert full.sanitise_ingest and full.harden_rendering
    assert full.spotlight != "off"
    assert full.system_prompt == "system_hardened"


def test_ablation_turns_one_switch_back_off() -> None:
    ablated = load_preset(CONFIG, "full-without-scan_inputs")
    assert not ablated.scan_inputs
    assert ablated.filter_output


def test_unknown_switch_is_rejected() -> None:
    with pytest.raises(ValueError):
        load_preset(CONFIG, "full-without-magic")
