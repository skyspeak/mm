from __future__ import annotations

import html
import re
import zipfile
from dataclasses import dataclass, asdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable
from urllib.request import Request, urlopen
from xml.etree import ElementTree


SUPPORTED_TEXT_SUFFIXES = {".md", ".markdown", ".txt"}


@dataclass(frozen=True)
class EventContext:
    source: str
    title: str
    summary: str
    key_points: list[str]
    excerpts: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


class ReadableHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._chunks: list[str] = []
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "svg"}:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag in {"p", "br", "li", "h1", "h2", "h3"}:
            self._chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg"} and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag in {"p", "li", "h1", "h2", "h3"}:
            self._chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        text = data.strip()
        if not text:
            return
        if self._in_title:
            self.title = text
        self._chunks.append(text)

    def readable_text(self) -> str:
        return normalize_text(" ".join(self._chunks))


def load_event_context(url: str | None, files: Iterable[Path]) -> EventContext:
    pieces: list[tuple[str, str, str]] = []

    if url:
        title, text = fetch_url_text(url)
        pieces.append((url, title or url, text))

    for path in expand_input_paths(files):
        pieces.append((str(path), path.stem, read_input_file(path)))

    if not pieces:
        raise ValueError("Provide either --url or at least one --input file/directory.")

    merged_text = normalize_text("\n\n".join(piece[2] for piece in pieces))
    title = pieces[0][1] if len(pieces) == 1 else "Admin supplied AI event context"

    return EventContext(
        source=", ".join(piece[0] for piece in pieces),
        title=title,
        summary=summarize_text(merged_text),
        key_points=extract_key_points(merged_text),
        excerpts=extract_excerpts(merged_text),
    )


def expand_input_paths(paths: Iterable[Path]) -> list[Path]:
    expanded: list[Path] = []
    for path in paths:
        if path.is_dir():
            expanded.extend(
                child
                for child in sorted(path.rglob("*"))
                if child.is_file() and is_supported_file(child)
            )
        elif path.is_file() and is_supported_file(path):
            expanded.append(path)
        else:
            raise ValueError(f"Unsupported or missing input path: {path}")
    return expanded


def is_supported_file(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_TEXT_SUFFIXES or path.suffix.lower() == ".docx"


def read_input_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in SUPPORTED_TEXT_SUFFIXES:
        return normalize_text(path.read_text(encoding="utf-8"))
    if suffix == ".docx":
        return read_docx_text(path)
    raise ValueError(f"Unsupported input file type: {path}")


def read_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as docx:
        xml_bytes = docx.read("word/document.xml")
    root = ElementTree.fromstring(xml_bytes)
    namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs = []
    for paragraph in root.findall(".//w:p", namespace):
        text = "".join(node.text or "" for node in paragraph.findall(".//w:t", namespace))
        if text.strip():
            paragraphs.append(text)
    return normalize_text("\n".join(paragraphs))


def fetch_url_text(url: str) -> tuple[str, str]:
    request = Request(url, headers={"User-Agent": "meme-pipeline/1.0"})
    with urlopen(request, timeout=20) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        raw = response.read().decode(charset, errors="replace")

    parser = ReadableHTMLParser()
    parser.feed(raw)
    return html.unescape(parser.title), parser.readable_text()


def normalize_text(text: str) -> str:
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def summarize_text(text: str, max_chars: int = 1200) -> str:
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rsplit(" ", 1)[0]
    return f"{cut}..."


def extract_key_points(text: str, limit: int = 8) -> list[str]:
    lines = [
        clean_bullet(line)
        for line in text.splitlines()
        if clean_bullet(line)
    ]
    if lines:
        return lines[:limit]

    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [sentence.strip() for sentence in sentences if sentence.strip()][:limit]


def clean_bullet(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^#{1,6}\s+", "", line)
    line = re.sub(r"^[-*+\d.)\s]+", "", line)
    return line.strip()


def extract_excerpts(text: str, limit: int = 5, max_chars: int = 280) -> list[str]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    excerpts = sentences[:limit] or [text[:max_chars]]
    return [excerpt[:max_chars].strip() for excerpt in excerpts if excerpt.strip()]
