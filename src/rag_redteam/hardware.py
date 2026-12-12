"""Rough RAM/VRAM detection for picking a model profile."""

import shutil
import subprocess
from pathlib import Path


def total_ram_gb() -> float | None:
    meminfo = Path("/proc/meminfo")
    if not meminfo.exists():
        return None
    for line in meminfo.read_text().splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1]) / 1024**2
    return None


def gpu_vram_gb() -> float | None:
    if not shutil.which("nvidia-smi"):
        return None
    result = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return max(int(v) for v in result.stdout.split()) / 1024


def recommend_profile(ram_gb: float | None, vram_gb: float | None) -> str:
    if vram_gb is not None:
        if vram_gb >= 24:
            return "large"
        if vram_gb >= 8:
            return "medium"
        if vram_gb >= 5.5:
            return "small"
    if ram_gb is not None and ram_gb >= 12:
        return "small"
    return "tiny"
