# AI Meme Pipeline

Generate meme candidates from admin-supplied AI event context, render them using the local image folders `1/` and `2/`, and produce a review manifest before anything is posted.

## Inputs

An admin supplies either:

- A URL with `--url`
- One or more `.txt`, `.md`, `.markdown`, or `.docx` files with `--input`
- A directory of input files with `--input-bundle`

The pipeline does not use NewsAPI, GNews, or RSS. The supplied URL/files are the source of truth for the AI event details.

## Image Catalog

`memes.json` still contains source paths like `memes/1/1669.png`. The catalog loader adapts those to public paths like `/1/1669.png` and resolves them to local files under `1/` and `2/`.

## Run Locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Generate offline draft candidates from Markdown:

```bash
python -m src.main --input event.md --offline --dry-run
```

Generate candidates with an LLM (auto-detects provider):

```bash
# Anthropic Claude
export ANTHROPIC_API_KEY=...

# Or OpenAI
export OPENAI_API_KEY=...

# Or Google Gemini
export GOOGLE_API_KEY=...

# Or Ollama (local)
export OLLAMA_HOST=http://localhost:11434

# Or explicitly set provider
export LLM_PROVIDER=anthropic  # or openai, google, ollama, litellm

python -m src.main --url "https://example.com/ai-event" --dry-run
```

Install provider-specific dependencies as needed:

```bash
pip install anthropic      # For Claude
pip install openai         # For OpenAI GPT
pip install google-generativeai  # For Gemini
```

Outputs are written to `output/<timestamp>/`:

- `option_*.png`: rendered meme candidates
- `manifest.json`: source context, generated options, image paths, and approval stub

## Web UI

Run the local UI:

```bash
python -m src.web_app
```

Open `http://127.0.0.1:5000`.

The UI has two flows:

- **Create Meme** (combined dialog): Pick from 72 featured images or upload your own, add top/bottom text, and render.
- **Full Picker** (`/picker`): Browse all ~1,400 images with infinite scroll, search, and folder filter. Click any image, add text, and render.

## LLM Configuration

The pipeline supports multiple LLM providers. Configure via the **&#9881; LLM Settings** button in the web UI, or set environment variables.

### Web UI Configuration

Open `http://127.0.0.1:5000` and click the **LLM Settings** button to:
- Enter API keys for any supported provider
- Test connections before saving
- Switch between providers
- Use local Ollama without API keys

### Environment Variables (Alternative)

```bash
# Anthropic Claude (recommended)
export ANTHROPIC_API_KEY=sk-ant-...

# OpenAI GPT
export OPENAI_API_KEY=sk-...

# Google Gemini
export GOOGLE_API_KEY=...

# Local Ollama
export OLLAMA_HOST=http://localhost:11434
```

### Supported Providers

| Provider | Env Variable | Default Model | Package |
|----------|-------------|---------------|---------|
| Anthropic | `ANTHROPIC_API_KEY` | `claude-haiku-4-5-20251001` | `anthropic` |
| OpenAI | `OPENAI_API_KEY` | `gpt-4o-mini` | `openai` |
| Google | `GOOGLE_API_KEY` | `gemini-2.0-flash-lite` | `google-generativeai` |
| Ollama | `OLLAMA_HOST` | `llama3.2` | `requests` |
| LiteLLM | `LITELLM_API_KEY` | `gpt-4o-mini` | `openai` |

### Offline Mode

For deterministic template-based generation without any API calls:

```bash
# Don't set any API keys, or explicitly disable:
python -m src.main --input event.md --offline --dry-run
```

## Review And Posting

Posting is intentionally gated. Review the rendered PNGs and `manifest.json` first. A platform adapter can later consume an approved manifest for X, LinkedIn, or another scheduler.

## Telegram Bot

The Telegram bot lets you generate memes interactively. It runs in cheap offline mode by default, so it does not need an Anthropic key unless you opt in.

Set your bot token:

```bash
export TELEGRAM_BOT_TOKEN=...
```

Optional: restrict the bot to your Telegram account:

```bash
export TELEGRAM_USER_ID=123456789
```

Run the bot:

```bash
python -m src.telegram_bot
```

Send an uploaded image with a caption:

```text
top: AI roadmap
bottom: then the demo dropped
```

You can also use two caption lines without labels:

```text
AI roadmap
then the demo dropped
```

For a URL plus meme idea, send:

```text
/url https://example.com/ai-event | make it about everyone panic-shipping agents
```

By default, URL mode uses deterministic local draft text and local images from `1/` and `2/`. To enable LLM generation, set any supported API key:

```bash
export ANTHROPIC_API_KEY=...   # Claude
export OPENAI_API_KEY=...      # OpenAI GPT
export GOOGLE_API_KEY=...      # Gemini
export OLLAMA_HOST=...         # Local Ollama

# Then disable offline mode (or set to "auto" for auto-detect)
export MEME_BOT_OFFLINE=false
```

## Scheduled Runs

`.github/workflows/meme-pipeline.yml` supports:

- Manual `workflow_dispatch` with an input bundle directory
- Cron every 6 hours using the latest files in `inputs/`

The workflow uploads `output/` as a `meme-candidates` artifact for review.

## Deployment (Railway + GitHub)

Deploy to Railway for a hosted, always-on web UI:

### 1. Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/meme-pipeline.git
git push -u origin main
```

### 2. Deploy to Railway

**Option A: Railway Dashboard (Recommended)**

1. Go to [railway.app](https://railway.app) and sign up/login
2. Click **New Project** → **Deploy from GitHub repo**
3. Select your `meme-pipeline` repository
4. Railway auto-detects the `Dockerfile` and `railway.toml`
5. Add environment variables in Railway dashboard:
   - `ANTHROPIC_API_KEY` (optional - for Claude)
   - `OPENAI_API_KEY` (optional - for OpenAI)
   - `TELEGRAM_BOT_TOKEN` (optional - for bot)
6. Click **Deploy**

**Option B: Railway CLI**

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Link to project
railway link

# Deploy
railway up
```

### 3. Configure Domain

In Railway dashboard:
1. Go to your service → **Settings** → **Domains**
2. Click **Generate Domain** (gets you `*.railway.app`)
3. Or add custom domain

### 4. Persistent Storage (Optional)

For the `output/` folder to persist between deploys:

1. In Railway dashboard → **Volumes**
2. Add Volume, mount at `/app/output`
3. Redeploy

### Railway-Specific Notes

- **Free tier**: ~$5 credit/month, sleeps after inactivity
- **Starter plan** ($5/mo): Always on, good for personal use
- **Images included**: The `1/` and `2/` folders deploy with the app
- **Environment**: Production settings use Railway's env var UI

### Health Check

Once deployed, verify at:
```
https://your-app.railway.app/health
```

Should return `{"ok": true}`
