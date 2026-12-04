"""Shared CSS palette embedded in standalone HTML reports."""

from pathlib import Path

THEME_CSS = Path(__file__).with_suffix(".css").read_text(encoding="utf-8")
