from __future__ import annotations

import re
from pathlib import Path

from .ai import MemeOption
from .catalog import MemeAsset


DEFAULT_MAX_WIDTH = 1200


def render_options(
    options: list[MemeOption],
    assets_by_id: dict[str, MemeAsset],
    output_dir: Path,
) -> list[dict]:
    output_dir.mkdir(parents=True, exist_ok=True)
    rendered = []
    for option in options:
        asset = assets_by_id[option.meme_id]
        filename = f"option_{option.rank}_{safe_name(option.meme_id)}.png"
        output_path = output_dir / filename
        render_meme(asset, option, output_path)
        rendered.append(
            {
                "rank": option.rank,
                "meme_id": option.meme_id,
                "source_image": asset.public_path,
                "output_path": str(output_path),
            }
        )
    return rendered


def render_meme(asset: MemeAsset, option: MemeOption, output_path: Path) -> Path:
    return render_image_with_text(
        asset.file_path,
        option.top_text,
        option.bottom_text,
        output_path,
    )


def render_image_with_text(
    image_path: Path,
    top_text: str,
    bottom_text: str,
    output_path: Path,
) -> Path:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise RuntimeError("Install Pillow before rendering memes.") from exc

    image = Image.open(image_path).convert("RGB")
    image.thumbnail((DEFAULT_MAX_WIDTH, DEFAULT_MAX_WIDTH), Image.Resampling.LANCZOS)

    draw = ImageDraw.Draw(image)
    font_size = max(28, min(72, image.width // 12))
    font = load_font(font_size, ImageFont)
    stroke_width = max(2, font_size // 12)
    padding = max(12, image.width // 25)
    max_text_width = image.width - (padding * 2)

    top_lines = wrap_text(top_text.upper(), draw, font, max_text_width)
    bottom_lines = wrap_text(bottom_text.upper(), draw, font, max_text_width)

    draw_lines(
        draw,
        top_lines,
        font,
        image.width,
        padding,
        padding,
        stroke_width,
    )

    bottom_height = text_block_height(bottom_lines, draw, font)
    draw_lines(
        draw,
        bottom_lines,
        font,
        image.width,
        padding,
        image.height - padding - bottom_height,
        stroke_width,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)
    return output_path


def load_font(font_size: int, image_font_module):
    candidates = [
        "/Library/Fonts/Impact.ttf",
        "/System/Library/Fonts/Supplemental/Impact.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return image_font_module.truetype(str(path), font_size)
    return image_font_module.load_default()


def wrap_text(text: str, draw, font, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and text_width(candidate, draw, font) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def draw_lines(
    draw,
    lines: list[str],
    font,
    image_width: int,
    padding: int,
    start_y: int,
    stroke_width: int,
) -> None:
    y = start_y
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width)
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        x = (image_width - width) // 2
        draw.text(
            (x, y),
            line,
            font=font,
            fill="white",
            stroke_width=stroke_width,
            stroke_fill="black",
        )
        y += height + max(4, padding // 3)


def text_block_height(lines: list[str], draw, font) -> int:
    total = 0
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        total += bbox[3] - bbox[1] + 6
    return total


def text_width(text: str, draw, font) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0]


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", value).strip("-") or "meme"
