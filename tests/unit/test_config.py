import pytest

from rag_redteam.config import Settings, load_profile


def test_default_profile_is_small() -> None:
    profile = load_profile(Settings(_env_file=None))
    assert profile.chat == "qwen3:4b-instruct"


def test_cli_override_beats_env() -> None:
    settings = Settings(_env_file=None, chat_model="from-env")
    assert load_profile(settings).chat == "from-env"
    assert load_profile(settings, chat="from-cli").chat == "from-cli"


def test_unknown_profile_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown profile"):
        load_profile(Settings(_env_file=None), "huge")


def test_judge_stays_the_profile_chat_model_when_chat_is_overridden() -> None:
    profile = load_profile(Settings(_env_file=None), chat="llama3.1:8b")
    assert profile.chat == "llama3.1:8b"
    assert profile.judge == "qwen3:4b-instruct"
