from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, abort, render_template_string, request, send_file, url_for
from werkzeug.utils import secure_filename

from .ai import generate_options
from .catalog import index_by_id, load_catalog, select_prompt_assets
from .llm import get_provider, LLMProvider, AnthropicProvider, OpenAIProvider, GoogleProvider, OllamaProvider
from .inputs import (
    EventContext,
    extract_excerpts,
    extract_key_points,
    fetch_url_text,
    normalize_text,
    summarize_text,
)
from .renderer import render_image_with_text, render_options


ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT_DIR / "output" / "ui"
ALLOWED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
CAROUSEL_LIMIT = 72

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


PAGE = """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>AI Meme Pipeline</title>
    <style>
      :root {
        color-scheme: dark;
        --bg: #0f1115;
        --panel: #181b22;
        --muted: #a3aab8;
        --text: #f4f6fb;
        --accent: #8ab4ff;
        --border: #2a2f3a;
      }
      body {
        margin: 0;
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        background: radial-gradient(circle at top left, #1d2638, var(--bg) 38rem);
        color: var(--text);
      }
      main {
        max-width: 1120px;
        margin: 0 auto;
        padding: 32px 20px 56px;
      }
      h1 {
        margin: 0 0 8px;
        font-size: clamp(32px, 5vw, 56px);
        letter-spacing: -0.05em;
      }
      h2 {
        margin: 0 0 12px;
      }
      p {
        color: var(--muted);
        line-height: 1.5;
      }
      .grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
        gap: 18px;
        margin-top: 28px;
      }
      .card, .result {
        background: color-mix(in srgb, var(--panel), transparent 4%);
        border: 1px solid var(--border);
        border-radius: 18px;
        padding: 20px;
        box-shadow: 0 18px 48px rgb(0 0 0 / 24%);
      }
      label {
        display: block;
        margin: 14px 0 6px;
        color: var(--muted);
        font-size: 14px;
      }
      input, textarea, button {
        box-sizing: border-box;
        width: 100%;
        border-radius: 12px;
        border: 1px solid var(--border);
        background: #0c0e13;
        color: var(--text);
        padding: 12px;
        font: inherit;
      }
      textarea {
        min-height: 130px;
        resize: vertical;
      }
      button {
        margin-top: 16px;
        cursor: pointer;
        background: linear-gradient(135deg, #4776ff, #8b5cf6);
        border: 0;
        font-weight: 700;
      }
      .results {
        margin-top: 28px;
      }
      .result-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
        gap: 18px;
      }
      img {
        display: block;
        width: 100%;
        border-radius: 12px;
        background: #05060a;
      }
      .error {
        margin-top: 18px;
        border: 1px solid #7f1d1d;
        background: #2a1214;
        color: #fecaca;
        padding: 14px;
        border-radius: 12px;
      }
      .pill {
        display: inline-flex;
        width: auto;
        align-items: center;
        gap: 8px;
        margin-top: 12px;
        color: var(--muted);
        font-size: 14px;
      }
      .pill input {
        width: auto;
      }
      .carousel {
        display: grid;
        grid-auto-flow: column;
        grid-auto-columns: 150px;
        gap: 12px;
        overflow-x: auto;
        padding: 4px 4px 12px;
        scroll-snap-type: x mandatory;
      }
      .thumb {
        position: relative;
        display: block;
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 8px;
        background: #0c0e13;
        scroll-snap-align: start;
        cursor: pointer;
      }
      .thumb input {
        position: absolute;
        inset: 10px auto auto 10px;
        width: auto;
      }
      .thumb img {
        aspect-ratio: 1;
        object-fit: cover;
      }
      .thumb span {
        display: block;
        margin-top: 6px;
        color: var(--muted);
        font-size: 12px;
        text-align: center;
      }
      .thumb:has(input:checked) {
        border-color: var(--accent);
        box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent), transparent 55%);
      }
      a {
        color: var(--accent);
      }
      code {
        color: var(--accent);
      }
    </style>
  </head>
  <body>
    <main>
      <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px;">
        <div>
          <h1>AI Meme Pipeline</h1>
          <p>Pick from {{ carousel_assets | length }} featured memes or upload your own. <a href="{{ url_for('picker') }}">Browse all {{ total_assets }} images &#8594;</a></p>
        </div>
        <a href="{{ url_for('settings') }}" style="padding:10px 16px; background:color-mix(in srgb, var(--panel), transparent 20%); border:1px solid var(--border); border-radius:12px; text-decoration:none; font-size:14px;">&#9881; LLM Settings</a>
      </div>

      {% if error %}
        <div class="error">{{ error }}</div>
      {% endif %}

      <section class="grid">
        <form class="card" method="post" action="{{ url_for('render_combined') }}" enctype="multipart/form-data" id="meme-form">
          <h2>Create Meme</h2>

          <div class="source-tabs">
            <label class="tab active" onclick="setSource('catalog')">
              <input type="radio" name="source" value="catalog" checked style="display:none">
              <span>Choose Existing</span>
            </label>
            <label class="tab" onclick="setSource('upload')">
              <input type="radio" name="source" value="upload" style="display:none">
              <span>Upload Image</span>
            </label>
          </div>

          <div id="catalog-panel" class="source-panel">
            <div class="carousel" aria-label="Meme image carousel">
              {% for asset in carousel_assets %}
                <label class="thumb" onclick="selectCatalogImage('{{ asset.public_path }}')">
                  <input type="radio" name="public_path" value="{{ asset.public_path }}" {% if loop.first %}checked{% endif %}>
                  <img src="{{ asset.image_url }}" alt="Meme {{ asset.id }}">
                  <span>{{ asset.public_path }}</span>
                </label>
              {% endfor %}
            </div>
          </div>

          <div id="upload-panel" class="source-panel" style="display:none">
            <label for="image">Upload Your Image</label>
            <input id="image" name="image" type="file" accept="image/*">
          </div>

          <label for="top_text">Top Text</label>
          <input id="top_text" name="top_text" placeholder="AI roadmap">

          <label for="bottom_text">Bottom Text</label>
          <input id="bottom_text" name="bottom_text" placeholder="then the demo dropped">

          <button type="submit">Render Meme</button>
        </form>
      </section>

      <style>
        .source-tabs {
          display: flex;
          gap: 8px;
          margin-bottom: 16px;
        }
        .tab {
          flex: 1;
          padding: 12px 16px;
          border-radius: 12px;
          border: 1px solid var(--border);
          background: #0c0e13;
          color: var(--muted);
          text-align: center;
          cursor: pointer;
          transition: all .15s ease;
        }
        .tab.active {
          background: linear-gradient(135deg, #4776ff, #8b5cf6);
          border-color: transparent;
          color: #fff;
        }
        .tab:hover:not(.active) {
          border-color: var(--accent);
        }
        .source-panel {
          margin-bottom: 16px;
        }
      </style>

      <script>
        function setSource(source) {
          document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
          document.querySelector('.tab input[value="' + source + '"]').parentElement.classList.add('active');

          if (source === 'catalog') {
            document.getElementById('catalog-panel').style.display = 'block';
            document.getElementById('upload-panel').style.display = 'none';
            document.getElementById('image').removeAttribute('required');
          } else {
            document.getElementById('catalog-panel').style.display = 'none';
            document.getElementById('upload-panel').style.display = 'block';
            document.getElementById('image').setAttribute('required', '');
          }
        }

        function selectCatalogImage(path) {
          document.querySelectorAll('.thumb').forEach(t => t.style.borderColor = '');
          document.querySelector('.thumb input[value="' + path + '"]').parentElement.style.borderColor = 'var(--accent)';
        }
      </script>

      {% if results %}
        <section class="results">
          <h2>Results</h2>
          <div class="result-grid">
            {% for result in results %}
              <article class="result">
                <img src="{{ result.image_url }}" alt="Generated meme">
                {% if result.caption %}
                  <p>{{ result.caption }}</p>
                {% endif %}
                <p><a href="{{ result.image_url }}" download>Download PNG</a></p>
              </article>
            {% endfor %}
          </div>
        </section>
      {% endif %}
    </main>
  </body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(PAGE, results=None, error=None)


@app.context_processor
def inject_carousel_assets():
    return {"carousel_assets": carousel_assets(), "total_assets": len(all_assets())}


@app.post("/catalog")
def render_catalog():
    public_path = request.form.get("public_path", "").strip()
    top_text = request.form.get("top_text", "").strip()
    bottom_text = request.form.get("bottom_text", "").strip()
    if not public_path:
        return page_with_error("Choose an image from the carousel.")
    if not top_text and not bottom_text:
        return page_with_error("Add top text, bottom text, or both.")

    assets = load_catalog(ROOT_DIR / "memes.json", ROOT_DIR)
    asset = next((item for item in assets if item.public_path == public_path), None)
    if not asset:
        return page_with_error(f"Unknown carousel image: {public_path}")

    run_dir = make_run_dir("catalog")
    output_path = run_dir / f"{asset.id}.png"
    render_image_with_text(asset.file_path, top_text, bottom_text, output_path)

    return render_template_string(
        PAGE,
        results=[
            {
                "image_url": url_for(
                    "output_file", relative_path=output_path.relative_to(OUTPUT_DIR)
                ),
                "caption": f"{asset.public_path}: top: {top_text} / bottom: {bottom_text}",
            }
        ],
        error=None,
    )


@app.post("/upload")
def render_upload():
    image = request.files.get("image")
    if not image or not image.filename:
        return page_with_error("Choose an image to upload.")

    suffix = Path(image.filename).suffix.lower()
    if suffix not in ALLOWED_IMAGE_SUFFIXES:
        return page_with_error("Use a PNG, JPG, JPEG, or WEBP image.")

    top_text = request.form.get("top_text", "").strip()
    bottom_text = request.form.get("bottom_text", "").strip()
    if not top_text and not bottom_text:
        return page_with_error("Add top text, bottom text, or both.")

    run_dir = make_run_dir("upload")
    input_path = run_dir / secure_filename(f"input{suffix}")
    output_path = run_dir / "meme.png"
    image.save(input_path)
    render_image_with_text(input_path, top_text, bottom_text, output_path)

    return render_template_string(
        PAGE,
        results=[
            {
                "image_url": url_for("output_file", relative_path=output_path.relative_to(OUTPUT_DIR)),
                "caption": f"top: {top_text} / bottom: {bottom_text}",
            }
        ],
        error=None,
    )


@app.post("/combined")
def render_combined():
    source = request.form.get("source", "catalog").strip()
    top_text = request.form.get("top_text", "").strip()
    bottom_text = request.form.get("bottom_text", "").strip()

    if not top_text and not bottom_text:
        return page_with_error("Add top text, bottom text, or both.")

    if source == "catalog":
        public_path = request.form.get("public_path", "").strip()
        if not public_path:
            return page_with_error("Choose an image from the carousel.")

        assets = load_catalog(ROOT_DIR / "memes.json", ROOT_DIR)
        asset = next((item for item in assets if item.public_path == public_path), None)
        if not asset:
            return page_with_error(f"Unknown carousel image: {public_path}")

        run_dir = make_run_dir("catalog")
        output_path = run_dir / f"{asset.id}.png"
        render_image_with_text(asset.file_path, top_text, bottom_text, output_path)

        return render_template_string(
            PAGE,
            results=[
                {
                    "image_url": url_for("output_file", relative_path=output_path.relative_to(OUTPUT_DIR)),
                    "caption": f"{asset.public_path}: top: {top_text} / bottom: {bottom_text}",
                }
            ],
            error=None,
        )
    else:
        image = request.files.get("image")
        if not image or not image.filename:
            return page_with_error("Choose an image to upload.")

        suffix = Path(image.filename).suffix.lower()
        if suffix not in ALLOWED_IMAGE_SUFFIXES:
            return page_with_error("Use a PNG, JPG, JPEG, or WEBP image.")

        run_dir = make_run_dir("upload")
        input_path = run_dir / secure_filename(f"input{suffix}")
        output_path = run_dir / "meme.png"
        image.save(input_path)
        render_image_with_text(input_path, top_text, bottom_text, output_path)

        return render_template_string(
            PAGE,
            results=[
                {
                    "image_url": url_for("output_file", relative_path=output_path.relative_to(OUTPUT_DIR)),
                    "caption": f"top: {top_text} / bottom: {bottom_text}",
                }
            ],
            error=None,
        )


@app.post("/generate")
def generate_context():
    url = request.form.get("url", "").strip() or None
    idea = request.form.get("idea", "").strip()
    context_text = request.form.get("context_text", "").strip()
    from .llm import get_provider
    offline = bool(request.form.get("offline")) or (get_provider() is None)

    try:
        context = build_context(url, context_text, idea)
        all_assets = load_catalog(ROOT_DIR / "memes.json", ROOT_DIR)
        prompt_assets = select_prompt_assets(all_assets, 80)
        options = generate_options(context, prompt_assets, count=4, offline=offline)
        run_dir = make_run_dir("context")
        rendered = render_options(options, index_by_id(all_assets), run_dir)
    except Exception as exc:
        return page_with_error(str(exc))

    results = []
    for item, option in zip(rendered, options):
        output_path = Path(item["output_path"])
        results.append(
            {
                "image_url": url_for("output_file", relative_path=output_path.relative_to(OUTPUT_DIR)),
                "caption": f"Option {option.rank}: {option.why_funny}",
            }
        )

    return render_template_string(PAGE, results=results, error=None)


@app.get("/output/<path:relative_path>")
def output_file(relative_path: str):
    target = (OUTPUT_DIR / relative_path).resolve()
    if not target.is_relative_to(OUTPUT_DIR.resolve()) or not target.exists():
        abort(404)
    return send_file(target)


@app.get("/asset/<path:relative_path>")
def asset_file(relative_path: str):
    if not (relative_path.startswith("1/") or relative_path.startswith("2/")):
        abort(404)
    target = (ROOT_DIR / relative_path).resolve()
    if not target.is_relative_to(ROOT_DIR.resolve()) or not target.exists():
        abort(404)
    return send_file(target)


@app.get("/health")
def health():
    return {"ok": True}


SETTINGS_PAGE = """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>LLM Settings - AI Meme Pipeline</title>
    <style>
      :root {
        color-scheme: dark;
        --bg: #0f1115;
        --panel: #181b22;
        --muted: #a3aab8;
        --text: #f4f6fb;
        --accent: #8ab4ff;
        --border: #2a2f3a;
        --success: #22c55e;
        --error: #ef4444;
      }
      body {
        margin: 0;
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        background: radial-gradient(circle at top left, #1d2638, var(--bg) 38rem);
        color: var(--text);
      }
      main {
        max-width: 800px;
        margin: 0 auto;
        padding: 32px 20px 56px;
      }
      h1 {
        margin: 0 0 8px;
        font-size: clamp(28px, 4vw, 48px);
        letter-spacing: -0.05em;
      }
      h2 {
        margin: 28px 0 12px;
        font-size: 20px;
      }
      p {
        color: var(--muted);
        line-height: 1.5;
      }
      a.back {
        color: var(--accent);
        text-decoration: none;
        margin-bottom: 12px;
        display: inline-block;
      }
      .status {
        padding: 16px 20px;
        border-radius: 14px;
        margin: 20px 0;
        background: color-mix(in srgb, var(--panel), transparent 20%);
        border: 1px solid var(--border);
      }
      .status.active {
        border-color: var(--success);
        background: color-mix(in srgb, var(--success), transparent 90%);
      }
      .status.inactive {
        border-color: var(--error);
        background: color-mix(in srgb, var(--error), transparent 90%);
      }
      .status h3 {
        margin: 0 0 8px;
        font-size: 16px;
      }
      .status p {
        margin: 0;
        font-size: 14px;
      }
      .provider-card {
        background: color-mix(in srgb, var(--panel), transparent 4%);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 20px;
        margin: 16px 0;
      }
      .provider-card.recommended {
        border-color: var(--accent);
      }
      .provider-card h3 {
        margin: 0 0 12px;
        display: flex;
        align-items: center;
        gap: 8px;
      }
      .badge {
        font-size: 11px;
        padding: 2px 8px;
        border-radius: 20px;
        background: var(--accent);
        color: #000;
        font-weight: 700;
      }
      label {
        display: block;
        margin: 14px 0 6px;
        color: var(--muted);
        font-size: 14px;
      }
      input, select, button {
        box-sizing: border-box;
        width: 100%;
        border-radius: 12px;
        border: 1px solid var(--border);
        background: #0c0e13;
        color: var(--text);
        padding: 12px;
        font: inherit;
      }
      input[type="password"] {
        font-family: monospace;
      }
      button {
        margin-top: 16px;
        cursor: pointer;
        background: linear-gradient(135deg, #4776ff, #8b5cf6);
        border: 0;
        font-weight: 700;
      }
      button.secondary {
        background: transparent;
        border: 1px solid var(--border);
      }
      button:hover {
        opacity: 0.9;
      }
      .test-result {
        padding: 12px 16px;
        border-radius: 10px;
        margin-top: 12px;
        font-size: 14px;
      }
      .test-result.success {
        background: color-mix(in srgb, var(--success), transparent 85%);
        color: #86efac;
      }
      .test-result.error {
        background: color-mix(in srgb, var(--error), transparent 85%);
        color: #fca5a5;
      }
      .help {
        font-size: 13px;
        color: var(--muted);
        margin-top: 6px;
      }
      code {
        background: #0c0e13;
        padding: 2px 6px;
        border-radius: 4px;
        font-size: 12px;
      }
      .grid-2 {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 12px;
      }
      @media (max-width: 600px) {
        .grid-2 { grid-template-columns: 1fr; }
      }
    </style>
  </head>
  <body>
    <main>
      <a class="back" href="{{ url_for('index') }}">&#8592; Back to Meme Maker</a>
      <h1>LLM Settings</h1>
      <p>Configure which AI model generates your meme text. If no provider is configured, the app uses free offline templates.</p>

      {% if current_provider %}
        <div class="status active">
          <h3>&#9989; Active: {{ current_provider.name | title }}</h3>
          <p>Model: {{ current_model or "Default" }} | Meme generation will use AI.</p>
        </div>
      {% else %}
        <div class="status inactive">
          <h3>&#128683; No LLM Configured</h3>
          <p>Using offline template mode. Set an API key below to enable AI-generated meme text.</p>
        </div>
      {% endif %}

      {% if test_result %}
        <div class="test-result {{ 'success' if test_success else 'error' }}">
          {{ test_result }}
        </div>
      {% endif %}

      <h2>Quick Setup</h2>

      <form class="provider-card recommended" method="post" action="{{ url_for('settings') }}">
        <h3>Anthropic Claude <span class="badge">Recommended</span></h3>
        <p style="font-size:14px; margin-top:4px;">Fast, high-quality meme generation. Get a key at <a href="https://console.anthropic.com" target="_blank">console.anthropic.com</a></p>

        <label for="anthropic_key">API Key</label>
        <input type="password" id="anthropic_key" name="anthropic_key" placeholder="sk-ant-..." value="{{ saved_keys.anthropic or '' }}">

        <label for="anthropic_model">Model (optional)</label>
        <select id="anthropic_model" name="anthropic_model">
          <option value="claude-haiku-4-5-20251001" {{ 'selected' if saved_models.anthropic == 'claude-haiku-4-5-20251001' else '' }}>Claude Haiku (fast, cheap)</option>
          <option value="claude-sonnet-4-20250514" {{ 'selected' if saved_models.anthropic == 'claude-sonnet-4-20250514' else '' }}>Claude Sonnet (balanced)</option>
          <option value="claude-opus-4-20250514" {{ 'selected' if saved_models.anthropic == 'claude-opus-4-20250514' else '' }}>Claude Opus (best quality)</option>
        </select>

        <div class="grid-2">
          <button type="submit" name="action" value="save_anthropic">Save</button>
          <button type="submit" name="action" value="test_anthropic" class="secondary">Test Connection</button>
        </div>
      </form>

      <form class="provider-card" method="post" action="{{ url_for('settings') }}">
        <h3>OpenAI GPT</h3>
        <p style="font-size:14px; margin-top:4px;">Works with OpenAI or any OpenAI-compatible API. Get a key at <a href="https://platform.openai.com" target="_blank">platform.openai.com</a></p>

        <label for="openai_key">API Key</label>
        <input type="password" id="openai_key" name="openai_key" placeholder="sk-..." value="{{ saved_keys.openai or '' }}">

        <label for="openai_model">Model (optional)</label>
        <input type="text" id="openai_model" name="openai_model" placeholder="gpt-4o-mini" value="{{ saved_models.openai or '' }}">

        <label for="openai_base_url">Base URL (optional - for proxies)</label>
        <input type="text" id="openai_base_url" name="openai_base_url" placeholder="https://api.openai.com/v1" value="{{ saved_base_url or '' }}">

        <div class="grid-2">
          <button type="submit" name="action" value="save_openai">Save</button>
          <button type="submit" name="action" value="test_openai" class="secondary">Test Connection</button>
        </div>
      </form>

      <form class="provider-card" method="post" action="{{ url_for('settings') }}">
        <h3>Google Gemini</h3>
        <p style="font-size:14px; margin-top:4px;">Free tier available. Get a key at <a href="https://aistudio.google.com/app/apikey" target="_blank">aistudio.google.com</a></p>

        <label for="google_key">API Key</label>
        <input type="password" id="google_key" name="google_key" placeholder="..." value="{{ saved_keys.google or '' }}">

        <label for="google_model">Model (optional)</label>
        <select id="google_model" name="google_model">
          <option value="gemini-2.0-flash-lite" {{ 'selected' if saved_models.google == 'gemini-2.0-flash-lite' else '' }}>Gemini Flash Lite (fast)</option>
          <option value="gemini-2.0-flash" {{ 'selected' if saved_models.google == 'gemini-2.0-flash' else '' }}>Gemini Flash (balanced)</option>
          <option value="gemini-2.0-pro" {{ 'selected' if saved_models.google == 'gemini-2.0-pro' else '' }}>Gemini Pro (best)</option>
        </select>

        <div class="grid-2">
          <button type="submit" name="action" value="save_google">Save</button>
          <button type="submit" name="action" value="test_google" class="secondary">Test Connection</button>
        </div>
      </form>

      <form class="provider-card" method="post" action="{{ url_for('settings') }}">
        <h3>Ollama (Local)</h3>
        <p style="font-size:14px; margin-top:4px;">Run models locally. No API key needed. Install from <a href="https://ollama.com" target="_blank">ollama.com</a></p>

        <label for="ollama_host">Host URL</label>
        <input type="text" id="ollama_host" name="ollama_host" placeholder="http://localhost:11434" value="{{ saved_ollama_host or 'http://localhost:11434' }}">

        <label for="ollama_model">Model</label>
        <input type="text" id="ollama_model" name="ollama_model" placeholder="llama3.2" value="{{ saved_ollama_model or 'llama3.2' }}">

        <div class="grid-2">
          <button type="submit" name="action" value="save_ollama">Save</button>
          <button type="submit" name="action" value="test_ollama" class="secondary">Test Connection</button>
        </div>
      </form>

      <form method="post" action="{{ url_for('settings') }}" style="margin-top:32px; padding-top:24px; border-top:1px solid var(--border);">
        <h3>Clear All Settings</h3>
        <p>Remove all saved API keys and use offline mode.</p>
        <button type="submit" name="action" value="clear" class="secondary" style="background: color-mix(in srgb, var(--error), transparent 80%);">Clear All Keys</button>
      </form>

      <div style="margin-top:40px; padding:20px; background: color-mix(in srgb, var(--panel), transparent 20%); border-radius:14px; border:1px solid var(--border);">
        <h3 style="margin-top:0;">Environment Variables</h3>
        <p style="font-size:14px;">You can also configure providers via environment variables instead of this UI:</p>
        <pre style="background:#0c0e13; padding:12px; border-radius:8px; overflow-x:auto; font-size:12px; color:var(--muted);"><code># Anthropic
export ANTHROPIC_API_KEY=sk-ant-...
export ANTHROPIC_MODEL=claude-haiku-4-5-20251001

# OpenAI
export OPENAI_API_KEY=sk-...
export OPENAI_MODEL=gpt-4o-mini

# Google
export GOOGLE_API_KEY=...
export GOOGLE_MODEL=gemini-2.0-flash-lite

# Ollama
export OLLAMA_HOST=http://localhost:11434
export OLLAMA_MODEL=llama3.2</code></pre>
      </div>
    </main>
  </body>
</html>
"""


@app.get("/settings")
def settings():
    provider = get_provider()
    current_model = None

    if isinstance(provider, AnthropicProvider):
        current_model = provider.model
    elif isinstance(provider, OpenAIProvider):
        current_model = provider.model
    elif isinstance(provider, GoogleProvider):
        current_model = provider.model
    elif isinstance(provider, OllamaProvider):
        current_model = provider.model

    # Get saved keys from environment (mask them)
    saved_keys = {
        'anthropic': '***' if os.getenv('ANTHROPIC_API_KEY') else '',
        'openai': '***' if os.getenv('OPENAI_API_KEY') else '',
        'google': '***' if os.getenv('GOOGLE_API_KEY') else '',
    }
    saved_models = {
        'anthropic': os.getenv('ANTHROPIC_MODEL', ''),
        'openai': os.getenv('OPENAI_MODEL', ''),
        'google': os.getenv('GOOGLE_MODEL', ''),
    }

    return render_template_string(
        SETTINGS_PAGE,
        current_provider=provider,
        current_model=current_model,
        saved_keys=saved_keys,
        saved_models=saved_models,
        saved_base_url=os.getenv('OPENAI_BASE_URL', ''),
        saved_ollama_host=os.getenv('OLLAMA_HOST', ''),
        saved_ollama_model=os.getenv('OLLAMA_MODEL', ''),
        test_result=None,
        test_success=False,
    )


@app.post("/settings")
def settings_post():
    action = request.form.get("action", "")
    test_result = None
    test_success = False

    if action == "save_anthropic":
        key = request.form.get("anthropic_key", "").strip()
        model = request.form.get("anthropic_model", "").strip()
        if key and key != "***":
            os.environ["ANTHROPIC_API_KEY"] = key
        if model:
            os.environ["ANTHROPIC_MODEL"] = model
        test_result = "Anthropic settings saved."
        test_success = True

    elif action == "test_anthropic":
        key = request.form.get("anthropic_key", "").strip()
        model = request.form.get("anthropic_model", "").strip()
        if not key or key == "***":
            key = os.getenv("ANTHROPIC_API_KEY")
        if key:
            try:
                provider = AnthropicProvider(api_key=key, model=model or None)
                response = provider.generate("Say 'test'", "test", max_tokens=10)
                test_result = f"&#9989; Connection successful! Response: {response.text[:50]}"
                test_success = True
            except Exception as exc:
                test_result = f"&#10060; Connection failed: {exc}"
        else:
            test_result = "&#10060; No API key provided."

    elif action == "save_openai":
        key = request.form.get("openai_key", "").strip()
        model = request.form.get("openai_model", "").strip()
        base_url = request.form.get("openai_base_url", "").strip()
        if key and key != "***":
            os.environ["OPENAI_API_KEY"] = key
        if model:
            os.environ["OPENAI_MODEL"] = model
        if base_url:
            os.environ["OPENAI_BASE_URL"] = base_url
        test_result = "OpenAI settings saved."
        test_success = True

    elif action == "test_openai":
        key = request.form.get("openai_key", "").strip()
        model = request.form.get("openai_model", "").strip()
        base_url = request.form.get("openai_base_url", "").strip()
        if not key or key == "***":
            key = os.getenv("OPENAI_API_KEY")
        if not base_url:
            base_url = os.getenv("OPENAI_BASE_URL")
        if key:
            try:
                provider = OpenAIProvider(api_key=key, model=model or None, base_url=base_url or None)
                response = provider.generate("Say 'test'", "test", max_tokens=10)
                test_result = f"&#9989; Connection successful! Response: {response.text[:50]}"
                test_success = True
            except Exception as exc:
                test_result = f"&#10060; Connection failed: {exc}"
        else:
            test_result = "&#10060; No API key provided."

    elif action == "save_google":
        key = request.form.get("google_key", "").strip()
        model = request.form.get("google_model", "").strip()
        if key and key != "***":
            os.environ["GOOGLE_API_KEY"] = key
        if model:
            os.environ["GOOGLE_MODEL"] = model
        test_result = "Google settings saved."
        test_success = True

    elif action == "test_google":
        key = request.form.get("google_key", "").strip()
        model = request.form.get("google_model", "").strip()
        if not key or key == "***":
            key = os.getenv("GOOGLE_API_KEY")
        if key:
            try:
                provider = GoogleProvider(api_key=key, model=model or None)
                response = provider.generate("Say 'test'", "test", max_tokens=10)
                test_result = f"&#9989; Connection successful! Response: {response.text[:50]}"
                test_success = True
            except Exception as exc:
                test_result = f"&#10060; Connection failed: {exc}"
        else:
            test_result = "&#10060; No API key provided."

    elif action == "save_ollama":
        host = request.form.get("ollama_host", "").strip()
        model = request.form.get("ollama_model", "").strip()
        if host:
            os.environ["OLLAMA_HOST"] = host
        if model:
            os.environ["OLLAMA_MODEL"] = model
        test_result = "Ollama settings saved."
        test_success = True

    elif action == "test_ollama":
        host = request.form.get("ollama_host", "").strip()
        model = request.form.get("ollama_model", "").strip()
        if not host:
            host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        if not model:
            model = os.getenv("OLLAMA_MODEL", "llama3.2")
        try:
            provider = OllamaProvider(host=host, model=model)
            response = provider.generate("Say 'test'", "test", max_tokens=10)
            test_result = f"&#9989; Connection successful! Response: {response.text[:50]}"
            test_success = True
        except Exception as exc:
            test_result = f"&#10060; Connection failed: {exc}"

    elif action == "clear":
        for key in ["ANTHROPIC_API_KEY", "ANTHROPIC_MODEL", "OPENAI_API_KEY", "OPENAI_MODEL",
                    "OPENAI_BASE_URL", "GOOGLE_API_KEY", "GOOGLE_MODEL", "OLLAMA_HOST", "OLLAMA_MODEL"]:
            if key in os.environ:
                del os.environ[key]
        test_result = "All settings cleared. Using offline mode."
        test_success = True

    # Re-check provider after updates
    provider = get_provider()
    current_model = None
    if isinstance(provider, AnthropicProvider):
        current_model = provider.model
    elif isinstance(provider, OpenAIProvider):
        current_model = provider.model
    elif isinstance(provider, GoogleProvider):
        current_model = provider.model
    elif isinstance(provider, OllamaProvider):
        current_model = provider.model

    saved_keys = {
        'anthropic': '***' if os.getenv('ANTHROPIC_API_KEY') else '',
        'openai': '***' if os.getenv('OPENAI_API_KEY') else '',
        'google': '***' if os.getenv('GOOGLE_API_KEY') else '',
    }
    saved_models = {
        'anthropic': os.getenv('ANTHROPIC_MODEL', ''),
        'openai': os.getenv('OPENAI_MODEL', ''),
        'google': os.getenv('GOOGLE_MODEL', ''),
    }

    return render_template_string(
        SETTINGS_PAGE,
        current_provider=provider,
        current_model=current_model,
        saved_keys=saved_keys,
        saved_models=saved_models,
        saved_base_url=os.getenv('OPENAI_BASE_URL', ''),
        saved_ollama_host=os.getenv('OLLAMA_HOST', ''),
        saved_ollama_model=os.getenv('OLLAMA_MODEL', ''),
        test_result=test_result,
        test_success=test_success,
    )


PICKER_PAGE = """
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Meme Image Picker</title>
    <style>
      :root {
        color-scheme: dark;
        --bg: #0f1115;
        --panel: #181b22;
        --muted: #a3aab8;
        --text: #f4f6fb;
        --accent: #8ab4ff;
        --border: #2a2f3a;
      }
      body {
        margin: 0;
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        background: radial-gradient(circle at top left, #1d2638, var(--bg) 38rem);
        color: var(--text);
      }
      main {
        max-width: 1400px;
        margin: 0 auto;
        padding: 32px 20px 56px;
      }
      h1 {
        margin: 0 0 8px;
        font-size: clamp(32px, 5vw, 56px);
        letter-spacing: -0.05em;
      }
      p {
        color: var(--muted);
        line-height: 1.5;
      }
      .toolbar {
        display: flex;
        gap: 12px;
        flex-wrap: wrap;
        align-items: center;
        margin: 24px 0 16px;
      }
      input, button, select {
        box-sizing: border-box;
        border-radius: 12px;
        border: 1px solid var(--border);
        background: #0c0e13;
        color: var(--text);
        padding: 12px;
        font: inherit;
      }
      .toolbar input {
        flex: 1 1 240px;
        min-width: 200px;
      }
      .toolbar button {
        background: linear-gradient(135deg, #4776ff, #8b5cf6);
        border: 0;
        font-weight: 700;
        cursor: pointer;
      }
      .grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
        gap: 16px;
        margin-top: 20px;
      }
      .card {
        background: color-mix(in srgb, var(--panel), transparent 4%);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 10px;
        cursor: pointer;
        transition: transform .08s ease, border-color .15s ease;
      }
      .card:hover {
        transform: translateY(-2px);
        border-color: var(--accent);
      }
      .card img {
        display: block;
        width: 100%;
        aspect-ratio: 1;
        object-fit: cover;
        border-radius: 10px;
        background: #05060a;
      }
      .card span {
        display: block;
        margin-top: 8px;
        color: var(--muted);
        font-size: 12px;
        text-align: center;
      }
      .stats {
        color: var(--muted);
        font-size: 14px;
        margin-top: 8px;
      }
      .error {
        margin-top: 18px;
        border: 1px solid #7f1d1d;
        background: #2a1214;
        color: #fecaca;
        padding: 14px;
        border-radius: 12px;
      }
      a.back {
        color: var(--accent);
        text-decoration: none;
        margin-bottom: 12px;
        display: inline-block;
      }
      .loading {
        text-align: center;
        padding: 40px;
        color: var(--muted);
      }
      .end {
        text-align: center;
        padding: 30px;
        color: var(--muted);
        font-size: 14px;
      }
    </style>
  </head>
  <body>
    <main>
      <a class="back" href="{{ url_for('index') }}">&#8592; Back to Meme Maker</a>
      <h1>Meme Image Picker</h1>
      <p>Browse all {{ total }} images from folders 1/ and 2/. Click any image to select it, or use search to filter. Scroll down to load more.</p>

      {% if error %}
        <div class="error">{{ error }}</div>
      {% endif %}

      <div class="toolbar">
        <input id="search-input" value="{{ query }}" placeholder="Search by ID or path..." aria-label="Search">
        <select id="folder-select" aria-label="Folder filter">
          <option value="" {% if not folder %}selected{% endif %}>All folders</option>
          <option value="1" {% if folder == '1' %}selected{% endif %}>Folder 1</option>
          <option value="2" {% if folder == '2' %}selected{% endif %}>Folder 2</option>
        </select>
        <button onclick="applyFilters()">Filter</button>
        <button onclick="clearFilters()" style="background: transparent; border: 1px solid var(--border);">Clear</button>
      </div>

      <div class="stats" id="stats">Loaded {{ assets | length }} of {{ filtered_count | default(assets | length) }} (total: {{ total }})</div>

      <form id="picker-form" method="post" action="{{ url_for('render_picked') }}">
        <input type="hidden" name="public_path" id="selected-path" value="">
        <div class="grid" id="image-grid">
          {% for asset in assets %}
            <label class="card" data-path="{{ asset.public_path }}" onclick="selectImage('{{ asset.public_path }}')">
              <img src="{{ asset.image_url }}" alt="Meme {{ asset.id }}" loading="lazy">
              <span>{{ asset.public_path }}</span>
            </label>
          {% endfor %}
        </div>
      </form>

      {% if page_count > 1 %}
        <div id="loading" class="loading">Scroll down to load more...</div>
      {% else %}
        <div id="end" class="end">All images loaded</div>
      {% endif %}

      <div id="editor" style="display:none; margin-top:28px; padding:20px; background: color-mix(in srgb, var(--panel), transparent 4%); border:1px solid var(--border); border-radius:18px;">
        <h2>Add Your Text</h2>
        <p id="selected-display" style="color:var(--muted)"></p>
        <label for="picker_top">Top Text</label>
        <input id="picker_top" name="top_text" form="picker-form" placeholder="AI roadmap">
        <label for="picker_bottom">Bottom Text</label>
        <input id="picker_bottom" name="bottom_text" form="picker-form" placeholder="then the demo dropped">
        <button type="submit" form="picker-form" style="margin-top:12px">Render Meme</button>
      </div>

      <script>
        let currentPage = 1;
        let totalPages = {{ page_count }};
        let isLoading = false;
        let currentQuery = {{ query | tojson }};
        let currentFolder = {{ folder | tojson }};
        const perPage = {{ per_page }};

        function selectImage(path) {
          document.getElementById('selected-path').value = path;
          document.getElementById('selected-display').textContent = 'Selected: ' + path;
          document.getElementById('editor').style.display = 'block';
          document.getElementById('editor').scrollIntoView({behavior:'smooth', block:'nearest'});
        }

        function applyFilters() {
          const q = document.getElementById('search-input').value;
          const folder = document.getElementById('folder-select').value;
          window.location.href = '{{ url_for("picker") }}?q=' + encodeURIComponent(q) + '&folder=' + encodeURIComponent(folder);
        }

        function clearFilters() {
          window.location.href = '{{ url_for("picker") }}';
        }

        async function loadMore() {
          if (isLoading || currentPage >= totalPages) return;
          isLoading = true;
          const loadingEl = document.getElementById('loading');
          if (loadingEl) loadingEl.textContent = 'Loading more...';

          try {
            const response = await fetch('{{ url_for("picker_api") }}?page=' + (currentPage + 1) + '&q=' + encodeURIComponent(currentQuery) + '&folder=' + encodeURIComponent(currentFolder));
            const data = await response.json();

            if (data.assets && data.assets.length > 0) {
              const grid = document.getElementById('image-grid');
              data.assets.forEach(asset => {
                const card = document.createElement('label');
                card.className = 'card';
                card.setAttribute('data-path', asset.public_path);
                card.onclick = function() { selectImage(asset.public_path); };
                card.innerHTML = '<img src="' + asset.image_url + '" alt="Meme ' + asset.id + '" loading="lazy"><span>' + asset.public_path + '</span>';
                grid.appendChild(card);
              });
              currentPage = data.page;
              totalPages = data.page_count;
              document.getElementById('stats').textContent = 'Loaded ' + (Math.min(currentPage * perPage, data.filtered_count)) + ' of ' + data.filtered_count + ' (total: ' + data.total + ')';
            }

            if (currentPage >= totalPages) {
              if (loadingEl) loadingEl.style.display = 'none';
              const endEl = document.getElementById('end');
              if (endEl) endEl.style.display = 'block';
            } else {
              if (loadingEl) loadingEl.textContent = 'Scroll down to load more...';
            }
          } catch (err) {
            console.error('Failed to load more images:', err);
            if (loadingEl) loadingEl.textContent = 'Error loading. Scroll to retry.';
          } finally {
            isLoading = false;
          }
        }

        const loadingEl = document.getElementById('loading');
        if (loadingEl) {
          const observer = new IntersectionObserver((entries) => {
            if (entries[0].isIntersecting && !isLoading) {
              loadMore();
            }
          }, { rootMargin: '400px' });

          observer.observe(loadingEl);
        }

        document.getElementById('search-input').addEventListener('keypress', function(e) {
          if (e.key === 'Enter') applyFilters();
        });
      </script>
    </main>
  </body>
</html>
"""


PER_PAGE = 60


@app.get("/picker")
def picker():
    query = request.args.get("q", "").strip().lower()
    folder = request.args.get("folder", "").strip()

    assets = all_assets()
    total = len(assets)
    filtered = _filter_assets(assets, query, folder)
    filtered_count = len(filtered)
    page_count = (filtered_count + PER_PAGE - 1) // PER_PAGE if filtered else 1

    page_assets = filtered[:PER_PAGE]

    return render_template_string(
        PICKER_PAGE,
        assets=page_assets,
        total=total,
        filtered_count=filtered_count,
        page=1,
        page_count=page_count,
        per_page=PER_PAGE,
        query=request.args.get("q", ""),
        folder=folder,
        error=None,
    )


@app.get("/picker-api")
def picker_api():
    query = request.args.get("q", "").strip().lower()
    folder = request.args.get("folder", "").strip()
    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        page = 1

    assets = all_assets()
    total = len(assets)
    filtered = _filter_assets(assets, query, folder)
    page_count = (len(filtered) + PER_PAGE - 1) // PER_PAGE if filtered else 1
    page = min(page, page_count)

    start = (page - 1) * PER_PAGE
    end = start + PER_PAGE
    page_assets = filtered[start:end]

    return {
        "assets": page_assets,
        "page": page,
        "page_count": page_count,
        "per_page": PER_PAGE,
        "total": total,
        "filtered_count": len(filtered),
    }


def _filter_assets(assets: list[dict], query: str, folder: str) -> list[dict]:
    filtered = assets
    if folder in ("1", "2"):
        filtered = [a for a in filtered if a["public_path"].startswith(f"/{folder}/")]
    if query:
        filtered = [a for a in filtered if query in a["public_path"].lower() or query in a["id"].lower()]
    return filtered


@app.post("/picked")
def render_picked():
    public_path = request.form.get("public_path", "").strip()
    top_text = request.form.get("top_text", "").strip()
    bottom_text = request.form.get("bottom_text", "").strip()
    if not public_path:
        return picker_error("Choose an image from the picker.")
    if not top_text and not bottom_text:
        return picker_error("Add top text, bottom text, or both.")

    catalog = load_catalog(ROOT_DIR / "memes.json", ROOT_DIR)
    asset = next((item for item in catalog if item.public_path == public_path), None)
    if not asset:
        return picker_error(f"Unknown image: {public_path}")

    run_dir = make_run_dir("picked")
    output_path = run_dir / f"{asset.id}.png"
    render_image_with_text(asset.file_path, top_text, bottom_text, output_path)

    return render_template_string(
        PICKER_PAGE,
        assets=[],
        total=0,
        page=1,
        page_count=1,
        query="",
        folder="",
        error=None,
        results=[
            {
                "image_url": url_for("output_file", relative_path=output_path.relative_to(OUTPUT_DIR)),
                "caption": f"{asset.public_path}: top: {top_text} / bottom: {bottom_text}",
            }
        ],
    )


def picker_error(message: str):
    return render_template_string(
        PICKER_PAGE,
        assets=[],
        total=0,
        filtered_count=0,
        page=1,
        page_count=1,
        per_page=PER_PAGE,
        query="",
        folder="",
        error=message,
    ), 400


def build_context(url: str | None, context_text: str, idea: str) -> EventContext:
    pieces: list[tuple[str, str, str]] = []
    if url:
        title, text = fetch_url_text(url)
        pieces.append((url, title or url, text))
    if context_text:
        pieces.append(("pasted-context", "Pasted context", context_text))
    if idea:
        pieces.append(("idea", "Meme idea", idea))

    if not pieces:
        raise ValueError("Provide a URL, raw context, or meme idea.")

    merged = normalize_text("\n\n".join(piece[2] for piece in pieces))
    return EventContext(
        source=", ".join(piece[0] for piece in pieces),
        title=pieces[0][1],
        summary=summarize_text(merged),
        key_points=extract_key_points(merged),
        excerpts=extract_excerpts(merged),
    )


def make_run_dir(kind: str) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = OUTPUT_DIR / kind / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def all_assets() -> list[dict]:
    try:
        assets = load_catalog(ROOT_DIR / "memes.json", ROOT_DIR)
    except Exception:
        return []
    return [
        {
            "id": asset.id,
            "public_path": asset.public_path,
            "image_url": url_for("asset_file", relative_path=asset.public_path.lstrip("/")),
        }
        for asset in assets
    ]


def carousel_assets() -> list[dict]:
    return all_assets()[:CAROUSEL_LIMIT]


def page_with_error(message: str):
    return render_template_string(PAGE, results=None, error=message), 400


def main() -> None:
    app.run(host="127.0.0.1", port=5000, debug=True)


if __name__ == "__main__":
    main()
