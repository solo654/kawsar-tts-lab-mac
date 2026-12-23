"""The name and the credit line. Every screen, banner and page takes them from here."""

NAME = "Kawsar TTS Lab"
VERSION = "2.0.0"
CREDIT = "Developer Kawsar Mahmud"


def banner() -> str:
    line = "=" * 62
    return f"{line}\n  {NAME}  v{VERSION}\n  {CREDIT}\n  Mac edition (Apple Silicon)\n{line}"
