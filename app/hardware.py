"""What this Mac has: chip and memory.

Read once at start and again when the user asks. Nothing here loads a model
or touches the graphics card; it only asks macOS what is there.
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


def _sysctl(name: str) -> str:
    try:
        return subprocess.run(["/usr/sbin/sysctl", "-n", name], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _int(text: str) -> int:
    try:
        return int(text)
    except ValueError:
        return 0


def _ram_gb() -> float:
    return round(_int(_sysctl("hw.memsize")) / 1024**3, 1)


def free_ram_gb() -> float:
    """Memory macOS could hand out right now, in GB. 0.0 when it cannot be read.

    kern.memorystatus_level is the percentage the memory_pressure tool shows.
    It counts memory macOS can take back at once, which plain "free" does not.
    """
    level = _int(_sysctl("kern.memorystatus_level"))
    if 0 < level <= 100:
        return round(_ram_gb() * level / 100, 1)
    try:
        out = subprocess.run(["/usr/bin/vm_stat"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return 0.0
    size = re.search(r"page size of (\d+)", out)
    pages = sum(int(n) for n in re.findall(r"Pages (?:free|inactive|speculative|purgeable):\s+(\d+)", out))
    return round(pages * int(size.group(1)) / 1024**3, 1) if size else 0.0


def fast_cores() -> int:
    """The performance cores. Adding the efficiency cores makes the engine wait for them."""
    return _int(_sysctl("hw.perflevel0.physicalcpu")) or max(1, (os.cpu_count() or 2) // 2)


def detect() -> dict:
    chip, ram = _sysctl("machdep.cpu.brand_string") or "Unknown processor", _ram_gb()
    apple = platform.system() == "Darwin" and platform.machine() == "arm64"
    gpus = [{"name": f"{chip} graphics", "vendor": "apple", "vram_gb": ram, "driver": "", "integrated": False}] if apple else []
    try:
        free = round(shutil.disk_usage(Path(__file__).resolve().parents[1]).free / 1024**3, 1)
    except OSError:
        free = 0.0
    release = platform.mac_ver()[0]
    return {
        "os": f"macOS {release}" if release else f"{platform.system()} {platform.release()}",
        "windows": False,
        "macos": release,
        "cpu": {"name": chip, "threads": os.cpu_count() or 1},
        "ram_gb": ram,
        "gpus": gpus,
        "disk_free_gb": free,
    }


if __name__ == "__main__":
    json.dump(detect(), sys.stdout, indent=2)
