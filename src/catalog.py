from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass(frozen=True)
class MemeAsset:
    id: str
    source_path: str
    public_path: str
    file_path: Path
    width: int
    height: int

    def to_prompt_dict(self) -> dict:
        return {
            "id": self.id,
            "path": self.public_path,
            "width": self.width,
            "height": self.height,
        }

    def to_manifest_dict(self) -> dict:
        data = asdict(self)
        data["file_path"] = str(self.file_path)
        return data


def load_catalog(
    catalog_path: Path,
    root_dir: Path,
    *,
    strict_assets: bool = True,
) -> list[MemeAsset]:
    raw_assets = json.loads(catalog_path.read_text(encoding="utf-8"))
    assets = [adapt_asset(raw, root_dir) for raw in raw_assets]
    missing = [asset for asset in assets if not asset.file_path.exists()]

    if strict_assets and missing:
        examples = ", ".join(asset.public_path for asset in missing[:5])
        raise FileNotFoundError(
            f"{len(missing)} meme assets are missing after path adaptation. "
            f"Examples: {examples}"
        )

    return [asset for asset in assets if asset.file_path.exists()]


def adapt_asset(raw: dict, root_dir: Path) -> MemeAsset:
    source_path = raw["path"]
    public_path = adapt_public_path(source_path)
    local_relative = public_path.lstrip("/")
    return MemeAsset(
        id=str(raw["id"]),
        source_path=source_path,
        public_path=public_path,
        file_path=root_dir / local_relative,
        width=int(raw["width"]),
        height=int(raw["height"]),
    )


def adapt_public_path(source_path: str) -> str:
    if source_path.startswith("memes/1/"):
        return "/" + source_path.removeprefix("memes/")
    if source_path.startswith("memes/2/"):
        return "/" + source_path.removeprefix("memes/")
    if source_path.startswith("/1/") or source_path.startswith("/2/"):
        return source_path
    if source_path.startswith("1/") or source_path.startswith("2/"):
        return f"/{source_path}"
    raise ValueError(f"Unsupported meme asset path: {source_path}")


def index_by_id(assets: list[MemeAsset]) -> dict[str, MemeAsset]:
    return {asset.id: asset for asset in assets}


def select_prompt_assets(assets: list[MemeAsset], limit: int) -> list[MemeAsset]:
    squareish = sorted(
        assets,
        key=lambda asset: (
            abs((asset.width / max(asset.height, 1)) - 1),
            -min(asset.width, asset.height),
        ),
    )
    return squareish[:limit]
