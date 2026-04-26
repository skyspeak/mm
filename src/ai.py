from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, asdict

from .catalog import MemeAsset
from .inputs import EventContext
from .llm import generate_with_llm, get_provider


SYSTEM_PROMPT = """You are a meme strategist for recent AI events.
Return ONLY valid JSON. No preamble and no markdown fences.
Use only the supplied meme IDs. Keep top_text and bottom_text punchy, ideally 8 words or fewer each.
Avoid harassment, private-person attacks, slurs, and claims not supported by the supplied source context.
"""


@dataclass(frozen=True)
class MemeOption:
    rank: int
    source_used: str
    meme_id: str
    top_text: str
    bottom_text: str
    why_funny: str

    def to_dict(self) -> dict:
        return asdict(self)


def generate_options(
    context: EventContext,
    assets: list[MemeAsset],
    *,
    count: int = 4,
    offline: bool = False,
) -> list[MemeOption]:
    # Check if we should use offline mode
    provider = None if offline else get_provider()

    if provider is None:
        return fallback_options(context, assets, count=count)

    text = generate_with_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=build_user_prompt(context, assets, count),
        provider=provider,
        max_tokens=1200,
    )
    return parse_options(text, assets)


def build_user_prompt(context: EventContext, assets: list[MemeAsset], count: int) -> str:
    assets_json = json.dumps([asset.to_prompt_dict() for asset in assets], indent=2)
    context_json = json.dumps(context.to_dict(), indent=2)
    return f"""Admin supplied AI event context:
{context_json}

Available local meme images:
{assets_json}

Generate {count} ranked meme options. Return JSON matching this schema exactly:
{{
  "options": [
    {{
      "rank": 1,
      "source_used": "short source detail or key point used",
      "meme_id": "1669",
      "top_text": "...",
      "bottom_text": "...",
      "why_funny": "one sentence"
    }}
  ]
}}
"""


def parse_options(text: str, assets: list[MemeAsset]) -> list[MemeOption]:
    cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    data = json.loads(cleaned)
    valid_ids = {asset.id for asset in assets}
    options = []
    for raw in data.get("options", []):
        meme_id = str(raw["meme_id"])
        if meme_id not in valid_ids:
            raise ValueError(f"Generated option referenced unknown meme_id: {meme_id}")
        options.append(
            MemeOption(
                rank=int(raw["rank"]),
                source_used=str(raw["source_used"]),
                meme_id=meme_id,
                top_text=trim_words(str(raw.get("top_text", ""))),
                bottom_text=trim_words(str(raw.get("bottom_text", ""))),
                why_funny=str(raw.get("why_funny", "")),
            )
        )
    if not options:
        raise ValueError("Claude response did not contain any meme options.")
    return sorted(options, key=lambda option: option.rank)


def fallback_options(
    context: EventContext,
    assets: list[MemeAsset],
    *,
    count: int,
) -> list[MemeOption]:
    if not assets:
        raise ValueError("No meme assets are available for fallback generation.")

    key_point = context.key_points[0] if context.key_points else context.summary
    short_topic = trim_words(key_point, limit=6) or "AI NEWS"
    templates = [
        ("AI TWITTER TODAY", short_topic),
        ("ME READING THE UPDATE", "TOTALLY NORMAL AI WEEK"),
        ("EVERYONE HAD A ROADMAP", "THEN THE DEMO DROPPED"),
        ("THE ADMIN PROVIDED CONTEXT", "THE MEMES PROVIDED THEMSELVES"),
    ]
    options = []
    for index, asset in enumerate(assets[:count]):
        top, bottom = templates[index % len(templates)]
        options.append(
            MemeOption(
                rank=index + 1,
                source_used=key_point[:180],
                meme_id=asset.id,
                top_text=top,
                bottom_text=bottom,
                why_funny="Offline draft based on the supplied AI event context.",
            )
        )
    return options


def trim_words(text: str, limit: int = 8) -> str:
    words = text.strip().split()
    return " ".join(words[:limit])
