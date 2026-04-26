from __future__ import annotations

from pathlib import Path


def write_approval_stub(manifest_path: Path) -> str:
    return (
        "Posting is intentionally gated. Review the rendered images and manifest, "
        f"then wire an approved manifest into a platform adapter: {manifest_path}"
    )
