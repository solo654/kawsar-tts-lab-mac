"""What the user is told when Google does not answer, and when another model is tried."""
import os, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

os.environ.setdefault("KAWSAR_TTS_LAB_DATA", tempfile.mkdtemp(prefix="fitl-test-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import gemini  # noqa: E402

HITS = []


class Google(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        HITS.append(self.path)
        if "slow" in self.path:
            time.sleep(1)
        if "busy" in self.path:
            self.send_error(503)
            return
        if "cut" in self.path and len(HITS) == 1:
            self.connection.close()
            return
        out = b'{"candidates":[{"content":{"parts":[{"text":"Hello."}]}}]}'
        self.send_response(200)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        try:
            self.wfile.write(out)
        except OSError:
            pass


class Gemini(unittest.TestCase):
    def setUp(self):
        HITS.clear()
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Google)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        for name, value in (("API", f"http://127.0.0.1:{self.srv.server_address[1]}"),):
            patch = mock.patch.object(gemini, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_good_answer(self):
        self.assertEqual(gemini.polish("k", "good", "helo"), "Hello.")

    def test_a_cut_connection_is_tried_again(self):
        self.assertEqual(gemini.polish("k", "cut", "helo"), "Hello.")
        self.assertEqual(len(HITS), 2)

    def test_busy_and_slow_models_let_another_one_be_tried(self):
        with self.assertRaises(gemini.ModelUnavailable):
            gemini.polish("k", "busy", "helo")
        with self.assertRaisesRegex(gemini.ModelUnavailable, "too long"):
            gemini._call("k", "slow", {}, timeout=0.3)

    def test_no_internet_is_said(self):
        with mock.patch.object(gemini, "API", "http://no-such-host.invalid"), mock.patch.dict(os.environ, {"no_proxy": "*"}), mock.patch("time.sleep"):
            with self.assertRaisesRegex(gemini.UserError, "internet"):
                gemini._call("k", "x", {})


if __name__ == "__main__":
    unittest.main()
