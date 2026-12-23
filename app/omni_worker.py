"""OmniVoice's side of the conversation. This file runs inside OmniVoice's own
Python, not the app's.

The app (omni_engine.py) starts it, keeps it running while clips are being
made, and talks to it in lines of JSON: one request in on standard input, one
answer out on standard output, marked with "@@" so that nothing a library
prints can be mistaken for an answer.

    {"op": "hear", "voice": "C:/.../voice.wav"}
        -> {"ok": true, "text": "what the recording says"}
    {"op": "speak", "text": "...", "voice": "C:/.../voice.wav", "voice_text": "...",
     "language": "hi", "steps": 32, "out": "C:/.../0001.wav"}
        -> {"ok": true, "audio": 7.9, "work": 2.1}

OmniVoice copies a voice from a recording plus the words spoken in it.
"hear" gets those words with Whisper; the app remembers them, so it happens
once per voice. Only one of the two models is in memory at a time: the other
is let go first, so the memory needed is the larger of the two and not their
sum.

When the app closes, standard input closes with it and this program ends.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time
import traceback
import wave

ASR_RATE = 16000


class Silent(Exception):
    """The model answered, but with nothing to hear."""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="folder with the OmniVoice files")
    ap.add_argument("--whisper", required=True, help="folder with the Whisper files")
    ap.add_argument("--device", choices=("mps", "cpu"), required=True)
    ap.add_argument("--threads", type=int, default=0)
    args = ap.parse_args()
    mps = args.device == "mps"

    # Answers leave on the real standard output. Everything else that prints
    # (libraries, warnings, progress bars) is sent to the log instead.
    answers = os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n")
    os.dup2(2, 1)
    sys.stdout = sys.stderr

    def say(answer: dict) -> None:
        answers.write("@@" + json.dumps(answer) + "\n")
        answers.flush()

    def note(words: str) -> None:
        print(f"[{time.strftime('%H:%M:%S')}] {words}", file=sys.stderr, flush=True)

    try:
        import numpy as np
        import torch
    except Exception as e:  # a broken install: say so instead of dying silently
        traceback.print_exc()
        say({"ready": False, "error": "import", "detail": f"{type(e).__name__}: {e}"[:400]})
        return 1

    gpu = ""
    if mps:
        if not torch.backends.mps.is_available():
            say({"ready": False, "error": "no_mps", "detail": f"PyTorch {torch.__version__}"})
            return 1
        try:
            gpu = "Apple graphics"
            float((torch.ones(64, device="mps") * 2).sum().item())
        except Exception as e:
            traceback.print_exc()
            say({"ready": False, "error": "mps_failed", "detail": f"{type(e).__name__}: {e}"[:400]})
            return 1
    if args.threads > 0:
        torch.set_num_threads(args.threads)
    note(f"PyTorch {torch.__version__} on {gpu or 'the processor'}")
    say({"ready": True, "torch": torch.__version__, "device": args.device, "gpu": gpu})

    loaded: dict = {"model": None, "whisper": None}
    prompts: dict = {}  # the voice in use, prepared once

    def let_go(what: str) -> None:
        if loaded[what] is None:
            return
        loaded[what] = None
        if what == "model":
            prompts.clear()
        gc.collect()
        if mps:
            torch.mps.empty_cache()

    half = {"on": mps}  # half precision on Apple graphics, until it is seen to go wrong

    def model():
        if loaded["model"] is None:
            let_go("whisper")
            from omnivoice import OmniVoice

            t0 = time.time()
            loaded["model"] = OmniVoice.from_pretrained(
                args.model,
                device_map="mps" if mps else "cpu",
                dtype=torch.float16 if half["on"] else torch.float32,
            )
            note(f"OmniVoice loaded in {time.time() - t0:.1f} s")
        return loaded["model"]

    def hear(voice: str) -> str:
        let_go("model")
        from omnivoice.utils.audio import load_audio, remove_silence
        from transformers import pipeline

        if loaded["whisper"] is None:
            t0 = time.time()
            loaded["whisper"] = pipeline(
                "automatic-speech-recognition",
                model=args.whisper,
                # On the processor in every case: it is a few seconds of work,
                # once per voice, and does not depend on Metal.
                dtype=torch.float32,
                device="cpu",
            )
            note(f"Whisper loaded in {time.time() - t0:.1f} s")
        # The same tidying OmniVoice gives the recording before it uses it.
        sound = load_audio(voice, ASR_RATE)
        level = float(np.sqrt(np.mean(sound**2)))
        if 0 < level < 0.1:
            sound = sound * 0.1 / level
        trimmed = remove_silence(sound, ASR_RATE, mid_sil=200, lead_sil=100, trail_sil=200)
        if trimmed.shape[-1] > ASR_RATE // 2:
            sound = trimmed
        text = loaded["whisper"]({"array": np.squeeze(sound), "sampling_rate": ASR_RATE})["text"].strip()
        note(f"heard: {text!r}")
        let_go("whisper")  # needed once per voice; no reason to keep it in memory
        return text

    def speak(req: dict) -> dict:
        m = model()
        voice = req["voice"]
        key = (voice, os.path.getmtime(voice), req["voice_text"])
        if key not in prompts:
            prompts.clear()
            # On a Mac, OmniVoice keeps its audio part on the processor by itself.
            prompts[key] = m.create_voice_clone_prompt(ref_audio=voice, ref_text=req["voice_text"])
        t0 = time.time()
        sound = m.generate(
            text=req["text"],
            language=req.get("language") or None,
            voice_clone_prompt=prompts[key],
            num_step=int(req.get("steps") or 32),
        )[0]
        sound = np.asarray(sound, dtype=np.float32).reshape(-1)
        if not sound.size or not np.isfinite(sound).all() or float(np.abs(sound).max()) < 0.002:
            if half["on"]:  # half precision overflowed on this chip: go on in full precision
                note("empty sound in half precision; loading again in full precision")
                half["on"] = False
                let_go("model")
                del m
                return speak(req)
            raise Silent("the clip has no sound in it")
        pcm = (np.clip(sound, -1.0, 1.0) * 32767.0).astype("<i2")
        out = req["out"]
        with wave.open(out + ".part", "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(int(m.sampling_rate))
            w.writeframes(pcm.tobytes())
        os.replace(out + ".part", out)
        return {"audio": round(len(pcm) / float(m.sampling_rate), 2), "work": round(time.time() - t0, 2)}

    def out_of_memory(e: Exception) -> bool:
        words = str(e).lower()
        return isinstance(e, MemoryError) or "out of memory" in words or "not enough memory" in words or "defaultcpuallocator" in words

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            op = req.get("op")
        except (ValueError, AttributeError):
            say({"ok": False, "error": "bad_request", "detail": "not a JSON object"})
            continue
        if op == "bye":
            break
        try:
            if op == "hear":
                say({"ok": True, "text": hear(req["voice"])})
            elif op == "speak":
                say({"ok": True, **speak(req)})
            else:
                say({"ok": False, "error": "bad_request", "detail": f"unknown op {op!r}"})
        except Exception as e:
            traceback.print_exc()
            full = out_of_memory(e)
            if full:  # give the memory back, so the next try starts clean
                let_go("model")
                let_go("whisper")
            say({"ok": False, "error": "memory" if full else "silent" if isinstance(e, Silent) else "failed", "detail": f"{type(e).__name__}: {e}"[:400]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
