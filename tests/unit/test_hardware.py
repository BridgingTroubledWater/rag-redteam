from rag_redteam.hardware import recommend_profile


def test_six_gb_gpu_gets_small() -> None:
    assert recommend_profile(ram_gb=16, vram_gb=6) == "small"


def test_big_gpu_gets_large() -> None:
    assert recommend_profile(ram_gb=64, vram_gb=24) == "large"


def test_cpu_only_low_ram_gets_tiny() -> None:
    assert recommend_profile(ram_gb=8, vram_gb=None) == "tiny"
