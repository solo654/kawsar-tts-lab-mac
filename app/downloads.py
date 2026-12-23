"""Downloads that can be resumed, and are checked before they are used.

Two things this file is careful about:

- A download that stops halfway (closed lid, lost Wi-Fi, a power cut) is
  picked up where it stopped the next time, not started again from zero.
- Nothing is trusted because it has the right size. A power cut can leave a
  file with its full length and zeros inside, and a resumed download would
  build on top of that. Every file is compared with its published SHA-256
  before it is used, and one that does not match is deleted and fetched again.
"""

from __future__ import annotations

import hashlib
import http.client
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

AGENT = "KawsarTTSLab/2.0"
BLOCK = 1 << 20
_NETWORK_ERRORS = (urllib.error.URLError, http.client.HTTPException, OSError, TimeoutError)


class Cancelled(Exception):
    """The user pressed Cancel."""


class DownloadError(Exception):
    """Something the user should be told about, in plain words."""


def _open(url: str, start: int = 0, end: int | None = None, timeout: float = 60):
    headers = {"User-Agent": AGENT}
    if start or end is not None:
        headers["Range"] = f"bytes={start}-{'' if end is None else end}"
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout)


def sha256_of(path: Path, cancelled=None) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            if cancelled and cancelled():
                raise Cancelled()
            block = f.read(BLOCK * 4)
            if not block:
                return h.hexdigest()
            h.update(block)


def fetch(url: str, dest: Path, size: int, sha256: str, progress=None, cancelled=None) -> None:
    """Download `url` to `dest`. `progress(done_bytes, total_bytes)` is called as it goes."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size == size and sha256_of(dest, cancelled) == sha256:
        if progress:
            progress(size, size)
        return
    part = dest.with_name(dest.name + ".part")
    failures, started_over = 0, False
    while True:
        have = part.stat().st_size if part.exists() else 0
        if have > size:
            part.unlink()
            have = 0
        if have < size:
            try:
                with _open(url, start=have) as r:
                    if have and r.status != 206:  # the server ignored the resume request
                        have = 0
                    with open(part, "ab" if have else "wb") as f:
                        while True:
                            if cancelled and cancelled():
                                raise Cancelled()
                            block = r.read(BLOCK)
                            if not block:
                                break
                            f.write(block)
                            have += len(block)
                            failures = 0
                            if progress:
                                progress(have, size)
            except Cancelled:
                raise
            except _NETWORK_ERRORS as e:
                failures += 1
                if failures > 8:
                    raise DownloadError(f"The download kept failing: {_reason(e)}. Check the internet connection and try again; it will continue from where it stopped.") from e
                time.sleep(min(30, 2**failures))
                continue
            if have < size:  # the connection closed early; go round again and resume
                failures += 1
                if failures > 8:
                    raise DownloadError("The download kept stopping early. Check the internet connection and try again; it will continue from where it stopped.")
                continue
        if sha256_of(part, cancelled) == sha256:
            os.replace(part, dest)
            return
        part.unlink(missing_ok=True)
        if started_over:
            raise DownloadError("The downloaded file was damaged twice in a row. Try again later, or on another network.")
        started_over = True


def _reason(e: Exception) -> str:
    text = str(getattr(e, "reason", "") or e)
    return text[:160] or type(e).__name__
