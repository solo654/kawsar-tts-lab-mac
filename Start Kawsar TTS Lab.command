#!/bin/bash
# Kawsar TTS Lab for Mac. Mac edition by Kawsar Mahmud. Licence: see LICENSE.
#
# The app runs on a small private copy of Python kept in the runtime folder, so
# nothing is installed on the Mac and no Python already there is touched. It is
# fetched once and its checksum is compared before it is used.
cd "$(dirname "$0")" || exit 1

PY="runtime/python/bin/python3"
URL="https://github.com/astral-sh/python-build-standalone/releases/download/20260310/cpython-3.11.15%2B20260310-aarch64-apple-darwin-install_only_stripped.tar.gz"
SHA="96842b1451580427d724500306f39466941f9cba2fc03a1de6f27016d899a764"
FILE="runtime/python-mac.tar.gz"

stop() { printf '\n  %s\n\n' "$1"; read -r -p "  Press Return to close. " _; exit 1; }

[ "$(uname -s)" = "Darwin" ] || stop "This edition is for Mac only."
[ "$(/usr/sbin/sysctl -n hw.optional.arm64 2>/dev/null)" = "1" ] || stop "This edition needs an Apple Silicon Mac (M1 or newer)."

if [ ! -f runtime/READY ]; then
  printf '\n  Kawsar TTS Lab - first start\n\n  Getting a small private copy of Python (20 MB). This happens once.\n\n'
  rm -rf runtime
  mkdir -p runtime || stop "This folder cannot be written to. Move it to your home folder and start again."
  curl -L --fail --retry 3 --progress-bar -o "$FILE" "$URL" || stop "Could not download Python. Check the internet connection and start again."
  echo "$SHA  $FILE" | shasum -a 256 -c - >/dev/null 2>&1 || { rm -f "$FILE"; stop "The Python download was damaged. Start again to fetch it afresh."; }
  tar -xzf "$FILE" -C runtime || stop "Python could not be unpacked. Start again."
  rm -f "$FILE"
  "$PY" -c "import ssl" || stop "The private Python did not start on this Mac."
  touch runtime/READY
fi

# caffeinate keeps the Mac awake while the app is open: the first install is long.
/usr/bin/caffeinate -i "$PY" app/main.py "$@" || stop "The app stopped with an error. The lines above say why."
