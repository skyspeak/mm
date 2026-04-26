# Meme Pipeline — Architecture & Spec

> Feed this file to Cursor as context. It contains the full architecture, data contracts, file structure, and implementation spec for an automated meme generation + posting pipeline.

---

## Overview

A mostly-automated pipeline that:
1. Fetches top news headlines on a schedule
2. Uses Claude Haiku to generate 3–5 meme options (not pick — propose)
3. Renders all options as images using Pillow
4. Sends a Telegram gallery for **human review and creative choice**
5. Human picks one, or builds a custom meme using bot prompts
6. On approval, auto-posts to X (Twitter) and/or LinkedIn

**Design principle:** AI proposes, human disposes. The creative judgment (timing, cultural read, taste) stays with the human. The pipeline handles everything mechanical.

---

## Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        MEME PIPELINE                            │
│                                                                 │
│  [1. News Ingestion]                                            │
│       GNews / RSS → top 10 headlines (cron every 6h)           │
│              │                                                  │
│              ▼                                                  │
│  [2. Haiku Option Generation]                                   │
│       Claude Haiku → returns 3–5 ranked meme options as JSON   │
│       each option: {template_id, top_text, bottom_text, why}   │
│              │                                                  │
│              ▼                                                  │
│  [3. Render All Options]                                        │
│       Pillow assembles each option → PNG image                  │
│              │                                                  │
│              ▼                                                  │
│  [4. Telegram Gallery — HUMAN CREATIVE CHOICE]                  │
│       Bot sends media group (3–5 meme images)                   │
│       Inline keyboard: [1] [2] [3] [✏️ Custom] [↺ Regen]       │
│              │                                                  │
│       ┌──────┴──────────┐                                       │
│       │                 │                                       │
│  [Pick 1–3]       [✏️ Custom]                                   │
│  pre-rendered      you supply template + text                   │
│  ready to post     bot re-renders                               │
│       │                 │                                       │
│       └──────┬──────────┘                                       │
│              │                                                  │
│              ▼                                                  │
│  [5. Confirm + Post]                                            │
│       /post x  → tweepy → X (Twitter)                          │
│       /post li → LinkedIn ugcPosts API                          │
└─────────────────────────────────────────────────────────────────┘
```

---

## Stage-by-Stage Spec

### Stage 1 — News Ingestion

| Item | Detail |
|---|---|
| **Tool** | `feedparser` (RSS) or GNews API |
| **Schedule** | GitHub Actions cron: `0 */6 * * *` |
| **Output** | List of 10 headline dicts: `{title, source, url, published_at}` |
| **Free tier** | GNews: 100 req/day free. RSS: unlimited |

**Implementation note:** Pull from 2–3 feeds — one AI/tech (e.g. TechCrunch RSS), one world news (e.g. AP RSS). Deduplicate by URL. Filter out anything older than 24h.

```python
import feedparser

FEEDS = [
    "https://feeds.feedburner.com/TechCrunch",
    "https://rss.ap.org/article/technology",
    "https://feeds.bbci.co.uk/news/world/rss.xml",
]

def fetch_headlines() -> list[dict]:
    headlines = []
    for url in FEEDS:
        feed = feedparser.parse(url)
        for entry in feed.entries[:5]:
            headlines.append({
                "title": entry.title,
                "source": feed.feed.title,
                "url": entry.link,
                "published_at": entry.get("published", ""),
            })
    return headlines[:10]
```

---

### Stage 2 — Haiku Option Generation

| Item | Detail |
|---|---|
| **Model** | `claude-haiku-4-5-20251001` |
| **Cost** | ~$0.001 per call (200 input + 400 output tokens) |
| **Output** | JSON array of 3–5 ranked meme options |
| **Template source** | JSON index of local template files (see Stage 3) |

**Prompt design — keep it structured:**

```python
SYSTEM_PROMPT = """
You are a meme strategist. Your job is to propose funny meme options based on news headlines.
You return ONLY valid JSON. No preamble, no markdown fences.

Available meme templates (you may only use these):
{templates_json}

For each option, explain briefly WHY it's funny (why_funny field).
Rank options 1 = funniest by your judgment, but the human will make the final call.
"""

USER_PROMPT = """
Today's headlines:
{headlines_numbered}

Generate 3 to 5 meme options. Return JSON matching this schema exactly:

{{
  "options": [
    {{
      "rank": 1,
      "headline_used": "exact headline text",
      "template_id": "distracted-bf",
      "top_text": "...",
      "bottom_text": "...",
      "why_funny": "one sentence explanation"
    }}
  ]
}}
"""
```

**Python call:**

```python
import anthropic, json

client = anthropic.Anthropic()

def generate_options(headlines: list[dict], templates: list[dict]) -> list[dict]:
    headlines_text = "\n".join(f"{i+1}. {h['title']} ({h['source']})" 
                               for i, h in enumerate(headlines))
    templates_text = json.dumps([{"id": t["id"], "name": t["name"], 
                                   "zones": t["zones"]} for t in templates])
    
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1000,
        system=SYSTEM_PROMPT.format(templates_json=templates_text),
        messages=[{"role": "user", "content": USER_PROMPT.format(
            headlines_numbered=headlines_text
        )}]
    )
    
    data = json.loads(response.content[0].text)
    return data["options"]
```

---

### Stage 3 — Meme Template Store

**Local folder structure:**

```
memes/
├── templates/
│   ├── distracted-bf.png
│   ├── drake.png
│   ├── two-buttons.png
│   ├── this-is-fine.png
│   ├── expanding-brain.png
│   ├── stonks.png
│   ├── woman-yelling-cat.png
│   ├── change-my-mind.png
│   └── ...
├── templates.json          ← metadata + text zone coordinates
└── output/                 ← rendered memes (temp, gitignored)
```

**`templates.json` schema:**

```json
[
  {
    "id": "distracted-bf",
    "name": "Distracted Boyfriend",
    "file": "distracted-bf.png",
    "zones": [
      { "label": "top_text",    "x": 10,  "y": 10,  "w": 280, "h": 60, "align": "center" },
      { "label": "bottom_text", "x": 320, "y": 10,  "w": 280, "h": 60, "align": "center" }
    ],
    "font_size": 28,
    "font_color": "white",
    "stroke_color": "black",
    "stroke_width": 2
  },
  {
    "id": "drake",
    "name": "Drake Pointing",
    "file": "drake.png",
    "zones": [
      { "label": "top_text",    "x": 300, "y": 20,  "w": 280, "h": 200, "align": "center" },
      { "label": "bottom_text", "x": 300, "y": 240, "w": 280, "h": 200, "align": "center" }
    ],
    "font_size": 24,
    "font_color": "black",
    "stroke_color": "white",
    "stroke_width": 1
  }
]
```

**Pillow renderer:**

```python
from PIL import Image, ImageDraw, ImageFont
import textwrap, os

FONT_PATH = "memes/impact.ttf"  # Impact font, standard meme font
TEMPLATES_DIR = "memes/templates"
OUTPUT_DIR = "memes/output"

def render_meme(template: dict, top_text: str, bottom_text: str, 
                output_filename: str) -> str:
    img = Image.open(os.path.join(TEMPLATES_DIR, template["file"])).copy()
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, template.get("font_size", 28))
    
    text_map = {"top_text": top_text, "bottom_text": bottom_text}
    
    for zone in template["zones"]:
        text = text_map.get(zone["label"], "")
        if not text:
            continue
        
        # Word wrap to fit zone width
        avg_char_w = font.getlength("A")
        chars_per_line = int(zone["w"] / avg_char_w)
        lines = textwrap.wrap(text, width=chars_per_line)
        
        line_height = font.size + 4
        total_height = len(lines) * line_height
        start_y = zone["y"] + (zone["h"] - total_height) // 2
        
        for i, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=font)
            line_w = bbox[2] - bbox[0]
            x = zone["x"] + (zone["w"] - line_w) // 2
            y = start_y + i * line_height
            
            # Stroke (outline)
            sw = template.get("stroke_width", 2)
            sc = template.get("stroke_color", "black")
            for dx in range(-sw, sw+1):
                for dy in range(-sw, sw+1):
                    draw.text((x+dx, y+dy), line, font=font, fill=sc)
            
            draw.text((x, y), line, font=font, fill=template.get("font_color", "white"))
    
    out_path = os.path.join(OUTPUT_DIR, output_filename)
    img.save(out_path)
    return out_path

def render_all_options(options: list[dict], templates_index: dict) -> list[str]:
    paths = []
    for i, opt in enumerate(options):
        tmpl = templates_index[opt["template_id"]]
        path = render_meme(tmpl, opt["top_text"], opt["bottom_text"], 
                           f"option_{i+1}.png")
        paths.append(path)
    return paths
```

---

### Stage 4 — Telegram Review Bot (Human Creative Choice)

| Item | Detail |
|---|---|
| **Library** | `python-telegram-bot` v20+ |
| **Hosting** | Render free tier (always-on webhook) or polling locally |
| **UX** | Media group of 3–5 memes + inline keyboard |

**Bot conversation flow:**

```
Bot sends:
  [meme image 1]
  [meme image 2]  
  [meme image 3]
  "Pick a meme to post, build your own, or regenerate:"
  [1] [2] [3] [✏️ Custom] [↺ Regen]

User taps [2]:
  Bot: "Meme 2 selected. Post to which platform?"
  [Post to X] [Post to LinkedIn] [Both] [Cancel]

User taps [Post to X]:
  Bot: "Posted. https://x.com/..."

--- OR ---

User taps [✏️ Custom]:
  Bot: "Reply with your meme in this format:
        template: drake
        top: [what you're rejecting]
        bottom: [what you're choosing]"

User replies with that format:
  Bot renders + shows preview
  [✅ Post to X] [Post to LinkedIn] [🔄 Edit] [❌ Cancel]
```

**Handler sketch:**

```python
from telegram import Update, InputMediaPhoto, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters

ALLOWED_USER_ID = 123456789  # your Telegram user ID — single-user bot

async def run_pipeline(update: Update, context):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    
    await update.message.reply_text("Fetching headlines and generating options...")
    
    headlines = fetch_headlines()
    templates = load_templates()
    options = generate_options(headlines, templates)
    image_paths = render_all_options(options, {t["id"]: t for t in templates})
    
    # Store options in context for later reference
    context.user_data["options"] = options
    context.user_data["image_paths"] = image_paths
    
    # Send as media group
    media = [InputMediaPhoto(open(p, "rb"), 
                             caption=f"Option {i+1}: {opt['why_funny']}")
             for i, (p, opt) in enumerate(zip(image_paths, options))]
    await update.message.reply_media_group(media)
    
    # Inline keyboard
    buttons = [[InlineKeyboardButton(str(i+1), callback_data=f"pick_{i}") 
                for i in range(len(options))]]
    buttons.append([
        InlineKeyboardButton("✏️ Custom", callback_data="custom"),
        InlineKeyboardButton("↺ Regen", callback_data="regen"),
    ])
    await update.message.reply_text(
        "Pick one, build custom, or regenerate:",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

async def handle_pick(update: Update, context):
    query = update.callback_query
    await query.answer()
    idx = int(query.data.split("_")[1])
    context.user_data["selected_idx"] = idx
    
    buttons = [[
        InlineKeyboardButton("Post to X", callback_data="post_x"),
        InlineKeyboardButton("Post to LinkedIn", callback_data="post_li"),
        InlineKeyboardButton("Both", callback_data="post_both"),
        InlineKeyboardButton("❌ Cancel", callback_data="cancel"),
    ]]
    await query.edit_message_text(
        f"Option {idx+1} selected. Post where?",
        reply_markup=InlineKeyboardMarkup(buttons)
    )
```

---

### Stage 5 — Distribution

#### X (Twitter) via Tweepy

```python
import tweepy

def post_to_x(image_path: str, caption: str) -> str:
    client = tweepy.Client(
        consumer_key=X_API_KEY,
        consumer_secret=X_API_SECRET,
        access_token=X_ACCESS_TOKEN,
        access_token_secret=X_ACCESS_TOKEN_SECRET,
    )
    # v1 API needed for media upload
    auth = tweepy.OAuth1UserHandler(X_API_KEY, X_API_SECRET, 
                                    X_ACCESS_TOKEN, X_ACCESS_TOKEN_SECRET)
    api_v1 = tweepy.API(auth)
    
    media = api_v1.media_upload(image_path)
    response = client.create_tweet(text=caption, media_ids=[media.media_id])
    return f"https://x.com/i/web/status/{response.data['id']}"
```

#### LinkedIn via REST API

```python
import requests

def post_to_linkedin(image_path: str, caption: str, 
                     access_token: str, person_urn: str) -> str:
    headers = {"Authorization": f"Bearer {access_token}",
               "Content-Type": "application/json"}
    
    # Step 1: Register image upload
    reg = requests.post(
        "https://api.linkedin.com/v2/assets?action=registerUpload",
        headers=headers,
        json={"registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": person_urn,
            "serviceRelationships": [{"relationshipType": "OWNER",
                                       "identifier": "urn:li:userGeneratedContent"}]
        }}
    ).json()
    
    upload_url = reg["value"]["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
    asset = reg["value"]["asset"]
    
    # Step 2: Upload image
    with open(image_path, "rb") as f:
        requests.put(upload_url, data=f, 
                     headers={"Authorization": f"Bearer {access_token}"})
    
    # Step 3: Create post
    post = requests.post(
        "https://api.linkedin.com/v2/ugcPosts",
        headers=headers,
        json={
            "author": person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {"com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": caption},
                "shareMediaCategory": "IMAGE",
                "media": [{"status": "READY", "media": asset}]
            }},
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
        }
    )
    return f"https://www.linkedin.com/feed/"
```

---

## File Structure for Cursor

```
meme-pipeline/
├── .env                        ← secrets (never commit)
├── .github/
│   └── workflows/
│       └── pipeline.yml        ← cron job definition
├── memes/
│   ├── templates/              ← PNG meme templates (20–50 files)
│   ├── templates.json          ← metadata + text zone coords
│   ├── output/                 ← rendered PNGs (gitignored)
│   └── impact.ttf              ← Impact font file
├── src/
│   ├── __init__.py
│   ├── news.py                 ← Stage 1: fetch_headlines()
│   ├── ai.py                   ← Stage 2: generate_options()
│   ├── renderer.py             ← Stage 3: render_meme(), render_all_options()
│   ├── bot.py                  ← Stage 4: Telegram bot + handlers
│   ├── poster.py               ← Stage 5: post_to_x(), post_to_linkedin()
│   └── main.py                 ← orchestrator, called by cron
├── requirements.txt
└── README.md
```

**`.env` template:**
```
ANTHROPIC_API_KEY=
TELEGRAM_BOT_TOKEN=
TELEGRAM_USER_ID=
X_API_KEY=
X_API_SECRET=
X_ACCESS_TOKEN=
X_ACCESS_TOKEN_SECRET=
LINKEDIN_ACCESS_TOKEN=
LINKEDIN_PERSON_URN=urn:li:person:XXXXXXX
GNEWS_API_KEY=
```

**`requirements.txt`:**
```
anthropic>=0.40.0
feedparser>=6.0.0
Pillow>=10.0.0
python-telegram-bot>=20.0
tweepy>=4.14.0
requests>=2.31.0
python-dotenv>=1.0.0
```

**`pipeline.yml` (GitHub Actions cron):**
```yaml
name: Meme Pipeline
on:
  schedule:
    - cron: '0 */6 * * *'   # every 6 hours
  workflow_dispatch:          # manual trigger button in GitHub UI

jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: python src/main.py
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          TELEGRAM_USER_ID: ${{ secrets.TELEGRAM_USER_ID }}
```

---

## Cost Estimate

| Component | Tool | Monthly cost (1 meme/day) |
|---|---|---|
| News ingestion | GNews free / RSS | $0 |
| AI generation | Claude Haiku | ~$0.03 |
| Image rendering | Pillow (Python) | $0 |
| Review bot | Telegram Bot API | $0 |
| Bot hosting | Render free tier | $0 |
| Pipeline cron | GitHub Actions free | $0 |
| X posting | Tweepy (Basic tier) | $0 |
| **Total** | | **~$0.03/month** |

Scale to 10 memes/day: still under $1/month.

---

## Human UX Summary

| Your action | What the pipeline does |
|---|---|
| GitHub Actions fires (or you trigger manually) | Fetches news, calls Haiku, renders 3–5 memes, sends Telegram gallery |
| You tap `[2]` in Telegram | Selects option 2, prompts platform choice |
| You tap `[Post to X]` | Posts image + caption, bot confirms with URL |
| You tap `[✏️ Custom]` | Bot prompts for template name + top/bottom text |
| You reply with custom text | Bot renders new meme, shows preview with post buttons |
| You tap `[↺ Regen]` | Fresh Haiku call, new 3–5 options sent |

**The only things you do:** pick or build the meme. Everything else is automated.
