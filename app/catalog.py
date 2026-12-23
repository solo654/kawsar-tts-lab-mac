"""Everything the app can download, pinned to an exact file and checksum.

Nothing here is made by this project. The engine is audio.cpp (ShugoAI,
Apache 2.0); the voice models are Chatterbox (Resemble AI, MIT) and VoxCPM2
(OpenBMB, Apache 2.0), in the GGUF packages published for audio.cpp. They are
fetched from their own official pages at install time and checked against the
hashes below, so a broken or swapped download is refused instead of run.

OmniVoice (k2-fsa) is the optional third model. There is no good audio.cpp
build of it, so it runs the way its authors ship it: in Python, on PyTorch.
The app sets that up in a folder of its own (see omni_engine.py); nothing is
installed into macOS and a Python the user already has is never touched.
"""

from __future__ import annotations

AUDIOCPP_VERSION = "v0.9.1"
_REL = f"https://github.com/0xShug0/audio.cpp/releases/download/{AUDIOCPP_VERSION}"
_GGUF = "https://huggingface.co/audio-cpp/audio.cpp-gguf/resolve/9c78726d0d2cf7ee8511e68ef003490c1251062f"
_TORCH = "https://download.pytorch.org/whl"
_OMNI = "https://huggingface.co/k2-fsa/OmniVoice/resolve/c5fdb5ccb189668d56333f77ba2629f4cd7535f4"
_WHISPER = "https://huggingface.co/openai/whisper-large-v3-turbo/resolve/41f01f3fe87f28c78e2fbf8b568835947dd65ed9"

# This is the Mac edition: every file below is the Apple Silicon build.
_PYPI = "https://files.pythonhosted.org/packages"
FILES: dict[str, dict] = {
    "metal-bin": {
        "url": f"{_REL}/audio-{AUDIOCPP_VERSION}-bin-macos-arm64-metal.tar.gz",
        "size": 30519606,
        "sha256": "960436787b84bf137a70ea1713ac460207ef2ac7b2617380fb7a1f4650d1100d",
    },
    # OmniVoice's own Python (python-build-standalone 3.11.15) and PyTorch 2.8.0.
    "python311": {
        "url": "https://github.com/astral-sh/python-build-standalone/releases/download/20260310/cpython-3.11.15%2B20260310-aarch64-apple-darwin-install_only_stripped.tar.gz",
        "size": 20052054,
        "sha256": "96842b1451580427d724500306f39466941f9cba2fc03a1de6f27016d899a764",
    },
    "torch-mac": {
        "url": f"{_PYPI}/a4/5e/05a5c46085d9b97e928f3f037081d3d2b87fb4b4195030fc099aaec5effc/torch-2.8.0-cp311-none-macosx_11_0_arm64.whl",
        "unpacked": int(0.5 * 1024**3),
        "size": 73621174,
        "sha256": "5ae0524688fb6707c57a530c2325e13bb0090b745ba7b4a2cd6a3ce262572916",
    },
    "torchaudio-mac": {
        "url": f"{_PYPI}/dd/bf/6b01ef3defb8d0a772c863588711e9b2b011c27d6b37c1b9d15a359c8442/torchaudio-2.8.0-cp311-cp311-macosx_11_0_arm64.whl",
        "size": 1859094,
        "sha256": "c9276857d241c6de257af765c0f51fc011af38cb725401495121b280913007cf",
    },
}

# One runtime per way of running the engine. The Mac build of audio.cpp does
# both Metal and processor work, so "metal" and "cpu" are the same download.
RUNTIMES: dict[str, dict] = {
    "metal": {"label": "Apple graphics (Metal)", "on": "the Mac's graphics", "backend": "metal", "bin": "metal-bin", "libs": None},
    "cpu": {"label": "Processor only", "on": "the processor", "backend": "cpu", "bin": "metal-bin", "libs": None},
    "torch-mps": {"kind": "torch", "label": "Apple graphics (PyTorch)", "on": "the Mac's graphics", "backend": "metal",
                  "torch": "torch-mac", "torchaudio": "torchaudio-mac"},
    "torch-cpu": {"kind": "torch", "label": "Processor only (PyTorch)", "on": "the processor", "backend": "cpu",
                  "torch": "torch-mac", "torchaudio": "torchaudio-mac"},
}  # fmt: skip

# The other Python packages OmniVoice needs are listed, each with its
# checksums, in omni-requirements.txt next to this file. About this much is
# downloaded for them.
TORCH_PACKAGES_BYTES = 200 * 1024**2


def _omni(path: str, size: int, sha256: str) -> dict:
    return {"path": path, "url": f"{_OMNI}/{path}", "size": size, "sha256": sha256}


def _whisper(path: str, size: int, sha256: str) -> dict:
    return {"path": f"whisper/{path}", "url": f"{_WHISPER}/{path}", "size": size, "sha256": sha256}


# OmniVoice copies a voice from the recording plus the words spoken in it.
# Whisper (OpenAI, MIT) writes those words down, once per saved voice, so the
# user is never asked to type them.
_OMNI_FILES = [
    _omni("model.safetensors", 2450344112, "730839316de585f4c8298ec0e1712efc10fb19c6fa4e36eb741cb8d51ebcf6aa"),
    _omni("audio_tokenizer/model.safetensors", 805665628, "fe7c5e8785e0a05833e1bfc3e002ec7f55af21e306b2e7154a448c1f54ccfb0d"),
    _omni("tokenizer.json", 11423986, "408f669b7e2b045fdf54201d815bd364e6667dbd845115da81239c40bc6dcfd1"),
    _omni("config.json", 2238, "5e359117e13b420c5e0c925d4aba650d624767131f1d1746928f8b850d5dc372"),
    _omni("tokenizer_config.json", 533, "49f78845596a82bf15c83673794bdf9f76f812b11f60ab6a2239d9be65b00676"),
    _omni("chat_template.jinja", 4168, "a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8"),
    _omni("audio_tokenizer/config.json", 2531, "eefb20806f7104e77c9a5277c9df0f9bb8826b08eb1d4e8ab2b9829b6ef9fac1"),
    _omni("audio_tokenizer/preprocessor_config.json", 206, "ae61eea88558608ee2fa86d2aec9fce8d99a5ff75d09cb7651ccce21ae1d9084"),
    _whisper("model.safetensors", 1617824864, "542566a422ae4f3fd23f1ba11add198fca01bbf82e66e6a2857b3f608b1eb9d1"),
    _whisper("tokenizer.json", 2710337, "297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd"),
    _whisper("vocab.json", 1036558, "e2aa043ef015641d363d8288e7c241c85e36a5c761fb303598e0710233344387"),
    _whisper("merges.txt", 493869, "2df2990a395e35e8dfbc7511e08c12d56018d8d04691e0133e5d63b21e154dc6"),
    _whisper("tokenizer_config.json", 282843, "844b642c73a91359722f47b35705f7174686df33d252695d8572cf9ac03a6389"),
    _whisper("normalizer.json", 52666, "bf1c507dc8724ca9cf9903640dacfb69dae2f00edee4f21ceba106a7392f26dd"),
    _whisper("added_tokens.json", 34648, "3c51f66c4c21f9e126970078f11ae77a78c74aee8df606ee9daba86e467108e0"),
    _whisper("generation_config.json", 3772, "cce11bfe3aaa6ae9e072ea2637caaec8795e68d9b67e655a5af16ee509681a4c"),
    _whisper("special_tokens_map.json", 2186, "baea4ea09372eb4fca86b4e4346139fd73cb807d5087e9de0948e971739c3e74"),
    _whisper("config.json", 1256, "c5b526b3e3cd64cd8940dabb45e8ba726629e22d8ed389c29b552f9140daf04a"),
    _whisper("preprocessor_config.json", 340, "7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711"),
]

MODELS: dict[str, dict] = {
    "chatterbox": {
        "name": "Chatterbox",
        "by": "Resemble AI",
        "license": "MIT",
        "home": "https://github.com/resemble-ai/chatterbox",
        "family": "chatterbox",
        "task": "clon",
        "folder": "Chatterbox-GGUF",
        "file": "chatterbox-q8_0.gguf",
        "url": f"{_GGUF}/Chatterbox-GGUF/chatterbox-q8_0.gguf",
        "size": 2088393668,
        "sha256": "d586dd1aa59613cab8046176fb7ca5ba191c02a9b10ffa5b0d892ed22b470656",
        "needs_voice": True,
        "summary": "Light on memory. Clear in Hindi script.",
        "detail": "Reads Hindi written in Devanagari best. For Hindi typed in English letters, polish the script first. "
                  "Speaks 19 languages; Hindi is the only Indian one.",
    },
    "voxcpm2": {
        "name": "VoxCPM2",
        "by": "OpenBMB",
        "license": "Apache 2.0",
        "home": "https://github.com/OpenBMB/VoxCPM",
        "family": "voxcpm2",
        "task": "tts",
        "folder": "VoxCPM2-GGUF",
        "file": "voxcpm2-q8_0.gguf",
        "url": f"{_GGUF}/VoxCPM2-GGUF/voxcpm2-q8_0.gguf",
        "size": 2955000480,
        "sha256": "c8e01ab4416011e12a28f24ede298a1aa5ce64b43f8e8aaad53b1e2fe7c96432",
        "needs_voice": False,
        "summary": "Best at Hinglish. Studio-quality sound, needs more memory.",
        "detail": "Reads Hindi typed in English letters almost as well as Hindi script. 48 kHz output. "
                  "Speaks 30 languages; Hindi is the only Indian one.",
    },
    "omnivoice": {
        "name": "OmniVoice",
        "by": "k2-fsa",
        "license": "CC-BY-NC (non-commercial)",
        "home": "https://github.com/k2-fsa/OmniVoice",
        "engine": "omnivoice",
        "optional": True,
        "folder": "OmniVoice",
        "files": _OMNI_FILES,
        "size": sum(f["size"] for f in _OMNI_FILES),
        "needs_voice": True,
        "summary": "The one that speaks Bengali. Free for non-commercial use only.",
        "detail": "A bigger setup than the other two: it brings its own Python and PyTorch, which the app installs into its own folder. "
                  "Speaks 646 languages, with Bengali, Tamil, Telugu, Marathi, "
                  "Gujarati, Punjabi, Urdu, Kannada and Malayalam among them.",
    },
}  # fmt: skip

# Memory each model needs for one piece of text, in GB. A Mac's graphics share
# the Mac's memory, so there is one figure. The "metal" figures are estimates
# from the Windows measurements, except OmniVoice's: its half precision weights
# were measured at 2.0 GB, and PyTorch and the work itself come on top.
NEEDS: dict[str, dict] = {
    "chatterbox": {"metal": {"ram": 3.5}, "cpu": {"ram": 3.2}},
    "voxcpm2": {"metal": {"ram": 6.8}, "cpu": {"ram": 9.1}},
    "omnivoice": {"metal": {"ram": 3.2}, "cpu": {"ram": 5.8}},
}

# OmniVoice builds a clip in steps. 32 is its own default; 16 is twice as
# fast and loses a few words on longer text (English 88% of words right
# against 99% in our test), which is a fair trade on a processor only.
OMNI_STEPS = {"metal": 32, "cpu": 16}

# A script is cut into pieces of at most this many characters and the engine
# is started once per piece. Graphics memory grows with the length of what
# the engine is given in one go: VoxCPM2 took 4.7 GB for one line and 10 GB
# for a 967-character page. The engine's own chunking option was tried and
# is not used: it kept VoxCPM2 to 6.2 GB but raised Chatterbox from 4.4 GB
# to 6.1 GB. One start per piece keeps both at their one-line figure, and
# lets the app show progress and stop between pieces.
PIECE_CHARS = 250
