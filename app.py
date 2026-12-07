#!/usr/bin/env python3
"""
grok-mini-demo — $0 Grok API mini tool.

A tiny web tool with two features:
  1. Ask Grok (text)  — POST /api/ask
  2. Imagine (image)   — POST /api/imagine

Real Grok API calls only happen when XAI_API_KEY is set.
Without a key the server runs in DEMO mode: no API call, no cost,
it returns a clearly labelled demo answer / placeholder image so
anyone can run and review the UI and the code for free.

Stack: Python 3.11+ standard library only. No dependencies to install.
Key is read only from the environment, never from source code,
never logged, never sent to the browser.

Run:
    python3 app.py            # http://localhost:8000
    XAI_API_KEY=xai-... python3 app.py   # real API mode

API (from docs.grok.com):
  - Text:  POST https://api.x.ai/v1/responses
           model grok-4.7, body {"model": ..., "input": "..."}
  - Image: POST https://api.x.ai/v1/images/generations
           model grok-imagine-image, body {"model": ..., "prompt": "...", "n": 1}
"""
import html
import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_URL = os.environ.get("GROK_API_BASE_URL", "https://api.x.ai/v1").rstrip("/")
TEXT_MODEL = os.environ.get("GROK_TEXT_MODEL", "grok-4.7")
IMAGE_MODEL = os.environ.get("GROK_IMAGE_MODEL", "grok-imagine-image")
PORT = int(os.environ.get("PORT", "8000"))
ROOT = Path(__file__).resolve().parent


def has_key() -> bool:
    return bool(os.environ.get("XAI_API_KEY"))


def demo_text(prompt: str) -> str:
    return (
        "[DEMO — no API call, $0] You asked: "
        f"{prompt!r}\n\n"
        "Set XAI_API_KEY to call the real Grok API. "
        f"Demo mode would call POST {BASE_URL}/responses "
        f"with model {TEXT_MODEL}."
    )


def demo_image_svg(prompt: str) -> str:
    safe = html.escape(prompt[:80] or "grok-mini-demo")
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024">'
        '<rect width="1024" height="1024" fill="#111827"/>'
        '<text x="512" y="480" font-size="44" fill="#f9fafb" '
        'text-anchor="middle" font-family="sans-serif">DEMO IMAGE — $0</text>'
        f'<text x="512" y="560" font-size="28" fill="#9ca3af" '
        f'text-anchor="middle" font-family="sans-serif">{safe}</text>'
        "</svg>"
    )
    import base64

    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def grok_text(prompt: str) -> dict:
    """Call the real Responses API. Returns {"text": ..., "usage": ...}."""
    body = json.dumps({"model": TEXT_MODEL, "input": prompt}).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/responses",
        data=body,
        headers={
            "Authorization": f"Bearer {os.environ['XAI_API_KEY']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode())

    # Responses API: output is a list; text lives in output_text or
    # in output[].content[].text
    text = data.get("output_text") or ""
    if not text:
        parts = []
        for item in data.get("output", []) or []:
            for c in item.get("content", []) or []:
                if c.get("type") == "output_text":
                    parts.append(c.get("text", ""))
        text = "".join(parts)
    return {"text": text, "usage": data.get("usage")}


def grok_image(prompt: str) -> dict:
    """Call the real Images API. Returns {"image": data-url-or-url}."""
    body = json.dumps({"model": IMAGE_MODEL, "prompt": prompt, "n": 1}).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/images/generations",
        data=body,
        headers={
            "Authorization": f"Bearer {os.environ['XAI_API_KEY']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode())
    item = (data.get("data") or [{}])[0]
    if item.get("b64_json"):
        return {"image": "data:image/png;base64," + item["b64_json"]}
    if item.get("url"):
        return {"image": item["url"]}
    return {"image": "", "raw": data}


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, status=200):
        payload = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode() or "{}")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            data = (ROOT / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/api/status":
            self._json(
                {
                    "has_key": has_key(),
                    "demo": not has_key(),
                    "text_model": TEXT_MODEL,
                    "image_model": IMAGE_MODEL,
                    "base_url": BASE_URL,
                }
            )
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        try:
            payload = self._read_json()
        except Exception:
            self._json({"error": "invalid JSON"}, 400)
            return
        prompt = str(payload.get("prompt") or "").strip()
        if not prompt:
            self._json({"error": "prompt is required"}, 400)
            return
        if len(prompt) > 2000:
            self._json({"error": "prompt too long (max 2000 chars)"}, 400)
            return

        if self.path == "/api/ask":
            if not has_key():
                self._json({"demo": True, "text": demo_text(prompt)})
                return
            try:
                self._json({"demo": False, **grok_text(prompt)})
            except urllib.error.HTTPError as e:
                self._json({"error": f"Grok API HTTP {e.code}"}, 502)
            except Exception as e:
                self._json({"error": str(e)}, 502)
        elif self.path == "/api/imagine":
            if not has_key():
                self._json({"demo": True, "image": demo_image_svg(prompt)})
                return
            try:
                self._json({"demo": False, **grok_image(prompt)})
            except urllib.error.HTTPError as e:
                self._json({"error": f"Grok API HTTP {e.code}"}, 502)
            except Exception as e:
                self._json({"error": str(e)}, 502)
        else:
            self._json({"error": "not found"}, 404)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    mode = "REAL API" if has_key() else "DEMO ($0, no key)"
    print(f"grok-mini-demo on http://localhost:{PORT} — {mode}")
    print(f"text model: {TEXT_MODEL} | image model: {IMAGE_MODEL}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
