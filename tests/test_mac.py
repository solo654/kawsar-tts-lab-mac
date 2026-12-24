"""Rules of the Mac edition, checked with made-up Macs. Run: python3 -m unittest discover tests"""
import os, sys, tarfile, tempfile, unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("KAWSAR_TTS_LAB_DATA", tempfile.mkdtemp(prefix="fitl-test-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import catalog, engines, hardware, omni_engine, paths, recommend  # noqa: E402

SYS = {"machdep.cpu.brand_string": "Apple M2", "hw.memsize": str(8 * 1024**3), "kern.memorystatus_level": "50", "hw.perflevel0.physicalcpu": "4"}


def mac(gb=16, version="15.5"):
    return {"ram_gb": gb, "macos": version, "disk_free_gb": 100, "gpus": [{"name": "Apple M2 graphics", "vendor": "apple", "vram_gb": gb}]}


class Job:
    cancelled = staticmethod(lambda: False)
    def report(self, *a, **k): pass


class Mac(unittest.TestCase):
    def test_detect(self):
        with mock.patch.object(hardware, "_sysctl", lambda n: SYS.get(n, "")), mock.patch("platform.system", lambda: "Darwin"), mock.patch("platform.machine", lambda: "arm64"):
            hw = hardware.detect()
            self.assertEqual((hw["ram_gb"], hw["gpus"][0]["vendor"], hardware.free_ram_gb(), engines.threads()), (8.0, "apple", 4.0, 4))

    def test_plans(self):
        p = recommend.plan(mac(16))
        self.assertEqual((p["device"], p["pick"], p["torch_runtimes"], p["runtimes"]), ("metal", "omnivoice", ["torch-mps", "torch-cpu"], ["metal", "cpu"]))
        fits = {m["id"]: m["level"] for m in recommend.plan(mac(8))["models"]}
        self.assertEqual(fits, {"omnivoice": "tight", "chatterbox": "tight", "voxcpm2": "no"})
        self.assertEqual(recommend.plan(mac(16), "cpu")["runtimes"], ["cpu"])
        self.assertTrue(recommend.plan(mac(16, "12.6"))["notes"])

    def test_every_runtime_is_complete(self):
        for rt, spec in catalog.RUNTIMES.items():
            for key in ("bin", "torch", "torchaudio"):
                if spec.get(key):
                    self.assertIn(spec[key], catalog.FILES)
            for m in catalog.NEEDS.values():
                self.assertIn(spec["backend"], m)

    def test_engine_is_unpacked_and_can_be_run(self):
        paths.ensure()
        def fetch(url, dest, *a):
            src = Path(tempfile.mkdtemp()) / "audiocpp_cli"
            src.write_text("#!/bin/sh\n")
            with tarfile.open(dest, "w:gz") as t:
                t.add(src, "./audiocpp_cli")
        with mock.patch.object(engines, "fetch", fetch):
            engines.install_runtime("metal", Job(), 0, 1)
        self.assertTrue(engines.runtime_ready("metal"))
        self.assertTrue(os.access(engines.runtime_dir("metal") / "audiocpp_cli", os.X_OK))

    def test_an_8_gb_mac_in_normal_use_is_let_through(self):
        with mock.patch.object(hardware, "free_ram_gb", lambda: 2.3):
            engines.check_memory("omnivoice", "metal")
            with self.assertRaises(engines.UserError):
                engines.check_memory("omnivoice", "cpu")
        with mock.patch.object(hardware, "free_ram_gb", lambda: 1.0), self.assertRaises(engines.UserError):
            engines.check_memory("omnivoice", "metal")

    def test_the_sample_voice_and_typed_words_need_no_whisper(self):
        paths.ensure()
        self.assertTrue(omni_engine.words_of(engines.SAMPLE_VOICE))
        v = Path(tempfile.mkdtemp()) / "v.wav"
        v.write_bytes(b"voice")
        self.assertEqual(omni_engine.words_of(v), "")
        omni_engine.set_words(v, "  আমার   ভয়েস ")
        self.assertEqual(omni_engine._heard("torch-mps", v), "আমার ভয়েস")

    def test_killed_for_memory_is_said(self):
        self.assertIn("memory", engines._explain(-9 & 0xFFFFFFFF, ""))


if __name__ == "__main__":
    unittest.main()
