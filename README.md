# grok-mini-demo

A tiny Grok API web tool: **Ask** (text) + **Imagine** (image), in one Python file, zero dependencies.

Built to be run for **$0**: without an API key it runs in **DEMO mode** — no API call, no cost, clearly labelled demo answers and a placeholder image. With a key set, the same code calls the real Grok API.

## What it does

| Feature | Endpoint | Real API call (only with a key) |
| --- | --- | --- |
| Ask | `POST /api/ask` | `POST https://api.x.ai/v1/responses`, model `grok-4.7` |
| Imagine | `POST /api/imagine` | `POST https://api.x.ai/v1/images/generations`, model `grok-imagine-image` |
| Status | `GET /api/status` | Reports `has_key` / `demo` — never exposes the key |

## Run it — $0, no key needed

```bash
python3 app.py
# open http://localhost:8000
```

You will see `DEMO mode ($0)`. Ask and Imagine both work, with demo output.

## Run it — real Grok API

1. Create an account at `console.x.ai`, load prepaid credits, create an API key.
   The Grok API has no free tier — the $25 beta credit ended in Dec 2024, and current docs list prepaid credits only. Real calls are billed per token / per image.
2. Set the key in the environment — never in code:

```bash
export XAI_API_KEY="xai-..."
python3 app.py
```

Optional overrides: `GROK_TEXT_MODEL` (default `grok-4.7`), `GROK_IMAGE_MODEL` (default `grok-imagine-image`), `PORT` (default `8000`).

## Files

```text
app.py          # server + Grok API calls, stdlib only
index.html      # tiny UI: Ask + Imagine
.env.example    # copy to .env, never commit a real key
.gitignore      # ignores .env and outputs
```

## Security

- The key is read only from `XAI_API_KEY` in the environment.
- It is never logged, never returned by `/api/status`, and never sent to the browser.
- `.env` is git-ignored. Do not paste a key into an issue, a screenshot, or a chat.

## Why this exists

A minimal, readable example of calling Grok the current way — Responses API for text, Images API for images — that a reviewer can run in 30 seconds without paying, and switch to real API mode with one environment variable.
