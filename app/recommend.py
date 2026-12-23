"""Which model suits this Mac, and how it should be run.

Plain rules over what hardware.detect() found, kept free of anything that
touches the system so they can be tested with made-up Macs (see tests/).
"""

from __future__ import annotations

from catalog import MODELS, NEEDS

# macOS and the browser need memory for themselves. A model "fits well" with
# this much to spare and "just fits" with less.
RAM_SPARE_GOOD, RAM_SPARE_TIGHT = 4.0, 2.0
METAL_NEEDS_MACOS = (13, 3)  # what the audio.cpp Mac build was made for

DEVICE_LABEL = {"metal": "Apple graphics (Metal)", "cpu": "processor (CPU)"}


def _version(text: str) -> tuple:
    try:
        return tuple(int(n) for n in text.split(".")[:2])
    except ValueError:
        return ()


def choose_device(hw: dict, prefer: str = "auto") -> dict:
    gpu = next((g for g in hw.get("gpus") or [] if g["vendor"] == "apple"), None)
    if prefer == "cpu":
        return {"device": "cpu", "gpu": None, "why": "You chose to run on the processor."}
    if gpu is None:
        return {"device": "cpu", "gpu": None, "why": "No Apple graphics were found."}
    return {"device": "metal", "gpu": gpu, "why": f"{gpu['name']}, sharing the Mac's {hw.get('ram_gb', 0):g} GB of memory."}


def fit(model_id: str, device: str, hw: dict) -> dict:
    want, have = NEEDS[model_id][device]["ram"], hw.get("ram_gb", 0.0)
    if have >= want + RAM_SPARE_GOOD:
        level, why = "good", f"Needs about {want:g} GB of memory; this Mac has {have:g} GB."
    elif have >= want + RAM_SPARE_TIGHT:
        level, why = "tight", f"Needs about {want:g} GB of memory and this Mac has {have:g} GB. It should run; close other heavy apps first."
    else:
        level, why = "no", f"Needs about {want:g} GB of memory; this Mac has {have:g} GB."
    return {"level": level, "why": why, "need_gb": want, "have_gb": have, "unit": "memory"}


def plan(hw: dict, prefer: str = "auto") -> dict:
    chosen = choose_device(hw, prefer)
    device, gpu = chosen["device"], chosen["gpu"]
    fits = {m: fit(m, device, hw) for m in MODELS}
    # OmniVoice first: it is the only one of the three that speaks Bengali.
    pick = next((m for m in ("omnivoice", "chatterbox", "voxcpm2") if fits[m]["level"] != "no"), None)
    notes: list[str] = []
    models = [{"id": m, **fits[m], "recommended": m == pick, "device": device, "aside": "",
               "speed_guess": "How fast it is on this Mac is measured right after the install."} for m in MODELS]  # fmt: skip
    if device == "metal":
        headline = f"This Mac makes voices on its {gpu['name']}."
    else:
        headline = "This Mac makes voices on its processor. It works, but slowly."
    macos = _version(hw.get("macos") or "")
    if macos and macos < METAL_NEEDS_MACOS:
        notes.append("Chatterbox and VoxCPM2 need macOS 13.3 or newer. Update macOS to use them.")
    if pick is None:
        notes.append("This Mac has too little memory for these models.")
    if hw.get("disk_free_gb", 99) < 8:
        notes.append(f"Only {hw['disk_free_gb']:g} GB is free on this disk. OmniVoice needs about 8 GB, the others 3 to 4 GB.")
    return {
        "device": device,
        "device_label": DEVICE_LABEL[device],
        "gpu": gpu,
        "why": chosen["why"],
        "headline": headline,
        "notes": notes,
        "pick": pick,
        "models": models,
        # Install tests each in turn and keeps the first that speaks well.
        "runtimes": ["metal", "cpu"] if device == "metal" else ["cpu"],
        "torch_runtimes": ["torch-mps", "torch-cpu"] if device == "metal" else ["torch-cpu"],
    }
