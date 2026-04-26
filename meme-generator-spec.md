# Meme Generator — Spec & Architecture

> Feed this file to Cursor to scaffold or extend the meme generator app.

---

## 1. Overview

A browser-based meme generator that:
- Accepts a structured prompt (`top`, `bottom`, `image`) via form fields or raw JSON
- Calls the Anthropic Claude API to generate 4 meme option variants
- Lets the user pick an option or remix it into 4 more variants
- Loads a **local image** from disk, overlays the chosen text, and exports as PNG

---

## 2. Data Schema

### Input prompt (user-provided)

```json
{
  "top": "string — opening line / setup (≤8 words)",
  "bottom": "string — punchline / payoff (≤8 words)",
  "image": "string — meme template name or scene description"
}
```

### API response (Claude output)

```json
{
  "options": [
    {
      "top": "string",
      "bottom": "string",
      "image": "string"
    }
  ]
}
```

- Always exactly **4 options**
- `image` field = specific meme template (e.g. "Drake", "Distracted Boyfriend") or scene description for image search

---

## 3. Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Browser / Client                  │
│                                                      │
│  ┌──────────────┐    ┌──────────────────────────┐   │
│  │  Prompt Form │───▶│   Claude API (v1/messages)│  │
│  │  top/bottom/ │    │   model: claude-sonnet-4  │  │
│  │  image + JSON│    │   max_tokens: 500         │  │
│  └──────────────┘    └──────────────┬─────────────┘  │
│                                     │ JSON options[]  │
│  ┌──────────────────────────────────▼─────────────┐  │
│  │              Options Panel (4 cards)            │  │
│  │   [top] [bottom] [image]  [Use this] [Remix ↗] │  │
│  └──────────────────┬───────────────┬─────────────┘  │
│                     │ pick          │ remix           │
│                     ▼               ▼                 │
│  ┌──────────────┐        ┌──────────────────────┐    │
│  │  Editor Panel│        │  Remix → Claude API  │    │
│  │  top/bottom/ │        │  (same option as     │    │
│  │  image ref   │        │   anchor, 4 new vars)│    │
│  └──────┬───────┘        └──────────────────────┘    │
│         │                                             │
│  ┌──────▼──────────────────────────────────────┐     │
│  │           Canvas Renderer (HTML5 Canvas)     │     │
│  │  - drawImage(localFile)                      │     │
│  │  - drawText(top, bottom) with Anton/Impact   │     │
│  │  - configurable: size, color, outline, caps  │     │
│  └──────┬──────────────────────────────────────┘     │
│         │                                             │
│  ┌──────▼──────────┐                                 │
│  │  Export: PNG    │  canvas.toDataURL('image/png')  │
│  └─────────────────┘                                 │
└─────────────────────────────────────────────────────┘
```

---

## 4. Component Map

```
MemeGenerator
├── PromptForm
│   ├── TopInput          — text field
│   ├── BottomInput       — text field
│   ├── ImageInput        — text field (template name or scene)
│   ├── JSONTextarea      — optional raw JSON override
│   ├── GenerateButton    — triggers Claude API call
│   └── ClearButton
│
├── OptionsPanel          — shown after API response
│   └── OptionCard × 4
│       ├── TopLabel
│       ├── BottomLabel
│       ├── ImageLabel
│       ├── UseButton     — loads option into Editor
│       └── RemixButton   — calls Claude API with this option as anchor
│
├── EditorPanel           — shown after first option generated
│   ├── ImageUploadZone   — drag & drop or file picker (local files only)
│   ├── TopTextInput      — editable, synced to canvas
│   ├── BottomTextInput   — editable, synced to canvas
│   ├── ImagePromptRef    — reference field (not rendered on canvas)
│   └── StyleControls
│       ├── FontSizeSlider    — range 20–80px
│       ├── TextColorSelect   — white / black / yellow / red
│       ├── OutlineSelect     — black / white / none
│       └── CapsSelect        — ALL CAPS / as typed
│
├── CanvasRenderer        — HTML5 Canvas
│   ├── renderImage()
│   ├── renderText(top, position=top)
│   ├── renderText(bottom, position=bottom)
│   └── wrapText(text, maxWidth)
│
└── ExportBar
    ├── DownloadPNGButton — canvas.toDataURL → <a download>
    └── CopyPromptButton  — copies ImagePromptRef to clipboard
```

---

## 5. API Integration

### System prompt (token-minimized)

```
Generate meme options. Return ONLY JSON, no markdown.
Schema: {"options":[{"top":"","bottom":"","image":""}]}
Rules: exactly 4 options; top/bottom max 8 words each; image = specific meme template or scene description; be funny and punchy.
```

### User prompt — generate

```
Input: {"top":"...","bottom":"...","image":"..."}
Generate 4 meme options. Fill any missing fields creatively, keep provided fields as anchors.
```

### User prompt — remix

```
Remix: {"top":"...","bottom":"...","image":"..."}
```

### Fetch call

```javascript
const res = await fetch('https://api.anthropic.com/v1/messages', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    model: 'claude-sonnet-4-20250514',
    max_tokens: 500,
    system: SYSTEM_PROMPT,
    messages: [{ role: 'user', content: userPrompt }]
  })
});
const data = await res.json();
const text = data.content.map(c => c.text || '').join('').replace(/```json|```/g, '').trim();
const { options } = JSON.parse(text);
```

---

## 6. Canvas Rendering Logic

```
┌─────────────────────────────────┐
│         Canvas (max 600px wide) │
│                                 │
│  [TOP TEXT]                     │  ← pad = 4% canvas width
│                                 │    font: Anton/Impact
│                                 │    wrap at maxWidth = canvas - 2*pad
│         [IMAGE]                 │
│                                 │
│  [BOTTOM TEXT]                  │  ← anchored to bottom edge
└─────────────────────────────────┘
```

### Text draw order
1. `strokeText` (outline) — `lineWidth = fontSize * 0.08`, `lineJoin = round`
2. `fillText` (color fill)

### Word wrap algorithm
```
words = text.split(' ')
for each word:
  if (currentLine + word).width > maxWidth AND currentLine not empty:
    push currentLine to lines[]
    currentLine = word
  else:
    currentLine += word
push remaining currentLine
```

---

## 7. State Flow

```
IDLE
  │
  ├─ user fills top/bottom/image or pastes JSON
  │
  ▼
PROMPT_READY
  │
  ├─ click "Generate 4 options"
  │
  ▼
LOADING (spinner)
  │
  ├─ Claude API returns options[]
  │
  ▼
OPTIONS_SHOWN
  │
  ├─ click "Use this" ──────────────────▶ EDITOR_ACTIVE
  │                                           │
  ├─ click "Remix ↗" ──▶ LOADING ──▶ OPTIONS_SHOWN
  │                                           │
  │                                     user uploads image
  │                                           │
  │                                      CANVAS_ACTIVE
  │                                           │
  │                                    download PNG / copy prompt
  │
  └─ click "Clear" ──────────────────────▶ IDLE
```

---

## 8. Style / Config Constants

| Token | Value |
|---|---|
| Font family | `Anton, Impact, Arial Black, sans-serif` |
| Font size range | `20–80px` (default 44px) |
| Text colors | `white`, `black`, `yellow`, `red` |
| Outline options | `black`, `white`, `none` |
| Caps modes | `ALL CAPS`, `as typed` |
| Canvas max width | `600px` (scales image proportionally) |
| Top text padding | `4% of canvas width` |
| Bottom text padding | `4% of canvas width` |
| Line height | `fontSize * 1.15` |
| Outline width | `fontSize * 0.08` |

---

## 9. File / Module Structure (suggested for Cursor scaffold)

```
meme-generator/
├── index.html
├── src/
│   ├── main.js              — app entry, event wiring
│   ├── api.js               — generate(), remixOption()
│   ├── canvas.js            — render(), wrapText(), drawText()
│   ├── options.js           — showOptions(), pickOption()
│   ├── upload.js            — loadImage(), drag & drop
│   └── export.js            — downloadMeme(), copyPrompt()
├── styles/
│   └── main.css
└── README.md
```

---

## 10. Extension Points

| Feature | Notes |
|---|---|
| Multi-panel memes | Extend schema with `panels: [{top, bottom, image}]` |
| Image search | Use `image` field as query to Unsplash / Google Images API |
| Template library | Pre-load known meme templates with thumbnail previews |
| History | Store generated options in `localStorage` keyed by session |
| Share | POST canvas blob to a CDN, return shareable URL |
| Tone control | Add `tone` field to input schema → pass to Claude sys prompt |

---

*Generated from live artifact — feed directly to Cursor as project spec.*
