from __future__ import annotations

from pathlib import Path


SUPPORTED_INPUT_SUFFIXES = {".txt", ".md", ".markdown", ".docx"}


def latest_input_bundle(input_dir: Path) -> list[Path]:
    if not input_dir.exists():
        raise FileNotFoundError(f"Input bundle directory does not exist: {input_dir}")
    files = [
        path
        for path in input_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_INPUT_SUFFIXES
    ]
    if not files:
        raise FileNotFoundError(f"No input files found in: {input_dir}")
    return sorted(files, key=lambda path: path.stat().st_mtime, reverse=True)
