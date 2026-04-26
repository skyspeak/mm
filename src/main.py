from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from .ai import generate_options
from .catalog import index_by_id, load_catalog, select_prompt_assets
from .inputs import load_event_context
from .poster import write_approval_stub
from .renderer import render_options
from .scheduler import latest_input_bundle


ROOT_DIR = Path(__file__).resolve().parents[1]


def main() -> None:
    args = parse_args()
    root_dir = args.root.resolve()
    run_dir = args.output / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    input_paths = [path.resolve() for path in args.input]
    if args.input_bundle:
        input_paths.extend(latest_input_bundle(args.input_bundle.resolve()))

    context = load_event_context(args.url, input_paths)
    all_assets = load_catalog(
        args.catalog.resolve(),
        root_dir,
        strict_assets=not args.allow_missing_assets,
    )
    prompt_assets = select_prompt_assets(all_assets, args.catalog_limit)
    options = generate_options(
        context,
        prompt_assets,
        count=args.option_count,
        offline=args.offline,
    )

    rendered = render_options(options, index_by_id(all_assets), run_dir)
    manifest_path = run_dir / "manifest.json"
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dry_run": args.dry_run,
        "event_context": context.to_dict(),
        "options": [option.to_dict() for option in options],
        "rendered": rendered,
        "approval": write_approval_stub(manifest_path),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"Wrote {len(rendered)} rendered meme candidate(s) to {run_dir}")
    print(f"Manifest: {manifest_path}")
    if args.dry_run:
        print("Dry run only: no post API was called.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate reviewed meme candidates from admin-supplied AI event context."
    )
    parser.add_argument("--url", help="Admin-supplied source URL to summarize.")
    parser.add_argument(
        "--input",
        nargs="*",
        type=Path,
        default=[],
        help="Admin-supplied .txt, .md, .markdown, .docx files or directories.",
    )
    parser.add_argument(
        "--input-bundle",
        type=Path,
        help="Directory containing the latest scheduled input bundle.",
    )
    parser.add_argument(
        "--catalog",
        type=Path,
        default=ROOT_DIR / "memes.json",
        help="Path to memes.json.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT_DIR,
        help="Repository root containing 1/ and 2/ image directories.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT_DIR / "output",
        help="Directory for rendered candidates and manifests.",
    )
    parser.add_argument(
        "--catalog-limit",
        type=int,
        default=80,
        help="Number of local meme assets to include in the model prompt.",
    )
    parser.add_argument(
        "--option-count",
        type=int,
        default=4,
        choices=range(3, 6),
        metavar="3-5",
        help="Number of ranked meme options to generate.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use deterministic local draft text instead of Claude.",
    )
    parser.add_argument(
        "--allow-missing-assets",
        action="store_true",
        help="Skip missing assets instead of failing catalog validation.",
    )
    parser.add_argument(
        "--dry-run",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Keep posting disabled. This is the default.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    main()
