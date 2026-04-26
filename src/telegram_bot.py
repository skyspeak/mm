from __future__ import annotations

import argparse
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from .ai import generate_options, trim_words
from .llm import get_provider
from .catalog import index_by_id, load_catalog, select_prompt_assets
from .inputs import EventContext, fetch_url_text, normalize_text
from .renderer import render_image_with_text, render_options


ROOT_DIR = Path(__file__).resolve().parents[1]
URL_RE = re.compile(r"https?://\S+")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Send me an image with a caption like:\n"
        "top: AI roadmap\n"
        "bottom: demo changed everything\n\n"
        "Or send /url https://example.com | meme idea here"
    )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        return

    message = update.effective_message
    caption = message.caption or ""
    top_text, bottom_text = parse_caption(caption)

    if not top_text and not bottom_text:
        await message.reply_text(
            "Add a caption with `top:` and `bottom:` lines, or use two lines of text."
        )
        return

    photo = message.photo[-1]
    run_dir = make_run_dir("telegram_upload")
    input_path = run_dir / "input.jpg"
    output_path = run_dir / "meme.png"

    file = await context.bot.get_file(photo.file_id)
    await file.download_to_drive(input_path)

    render_image_with_text(input_path, top_text, bottom_text, output_path)
    await message.reply_photo(
        photo=output_path.open("rb"),
        caption=f"top: {top_text}\nbottom: {bottom_text}",
    )


async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        return

    message = update.effective_message
    text = message.text or ""
    payload = text.removeprefix("/url").strip()
    match = URL_RE.search(payload)
    if not match:
        await message.reply_text("Usage: /url https://example.com | optional meme idea")
        return

    url = match.group(0)
    idea = payload[match.end() :].strip(" |:-")
    await message.reply_text("Fetching context and building meme candidates...")

    try:
        title, page_text = fetch_url_text(url)
        context_obj = context_from_text(url, title or url, page_text, idea)
        output_dir = make_run_dir("telegram_url")
        all_assets = load_catalog(ROOT_DIR / "memes.json", ROOT_DIR)
        prompt_assets = select_prompt_assets(all_assets, 80)
        options = generate_options(
            context_obj,
            prompt_assets,
            count=3,
            offline=bot_offline_mode(),
        )
        rendered = render_options(options, index_by_id(all_assets), output_dir)
    except Exception as exc:
        await message.reply_text(f"Could not build meme: {exc}")
        return

    for item, option in zip(rendered, options):
        await message.reply_photo(
            photo=Path(item["output_path"]).open("rb"),
            caption=f"Option {option.rank}: {option.why_funny}",
        )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        return

    text = update.effective_message.text or ""
    if URL_RE.search(text):
        await handle_url(update, context)
        return

    await update.effective_message.reply_text(
        "Send an image with top/bottom text, or use `/url https://... | meme idea`.",
        parse_mode="Markdown",
    )


def parse_caption(caption: str) -> tuple[str, str]:
    fields: dict[str, str] = {}
    for line in caption.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip().lower()] = value.strip()

    top = fields.get("top") or fields.get("top_text") or ""
    bottom = fields.get("bottom") or fields.get("bottom_text") or ""
    idea = fields.get("idea") or fields.get("meme") or ""

    if not top and not bottom:
        lines = [line.strip() for line in caption.splitlines() if line.strip()]
        if len(lines) >= 2:
            top, bottom = lines[0], lines[1]
        elif len(lines) == 1:
            top, bottom = copy_from_idea(lines[0])
    elif idea and (not top or not bottom):
        idea_top, idea_bottom = copy_from_idea(idea)
        top = top or idea_top
        bottom = bottom or idea_bottom

    return trim_words(top), trim_words(bottom)


def copy_from_idea(idea: str) -> tuple[str, str]:
    clean = normalize_text(idea)
    if " / " in clean:
        top, bottom = clean.split(" / ", 1)
        return top, bottom
    return clean, "TOTALLY NORMAL AI WEEK"


def context_from_text(source: str, title: str, text: str, idea: str) -> EventContext:
    summary = normalize_text(f"{idea}\n\n{text}" if idea else text)
    key_points = [idea] if idea else []
    key_points.extend(
        line.strip()
        for line in summary.splitlines()
        if line.strip() and line.strip() != idea
    )
    return EventContext(
        source=source,
        title=title,
        summary=summary[:1200],
        key_points=key_points[:8],
        excerpts=[summary[:280]],
    )


def make_run_dir(prefix: str) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT_DIR / "output" / prefix / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def is_allowed(update: Update) -> bool:
    allowed_user_id = os.getenv("TELEGRAM_USER_ID")
    if not allowed_user_id:
        return True
    user = update.effective_user
    return bool(user and str(user.id) == allowed_user_id)


def bot_offline_mode() -> bool:
    # Check if any LLM provider is available
    provider = get_provider()
    if provider is None:
        return True  # No provider configured, use offline mode

    # Check explicit offline setting
    offline_setting = os.getenv("MEME_BOT_OFFLINE", "auto").lower()
    if offline_setting == "auto":
        # Auto mode: use LLM if available
        return False
    return offline_setting not in {"0", "false", "no"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Telegram meme bot.")
    parser.add_argument(
        "--token",
        default=os.getenv("TELEGRAM_BOT_TOKEN"),
        help="Telegram bot token. Defaults to TELEGRAM_BOT_TOKEN.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN or pass --token.")

    app = Application.builder().token(args.token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("url", handle_url))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.run_polling()


if __name__ == "__main__":
    main()
