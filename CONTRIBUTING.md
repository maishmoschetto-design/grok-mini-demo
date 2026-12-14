# Contributing

A tiny, dependency-light AI API web tool: ask a question, generate an image,
with a $0 demo mode that needs no API key.

## Ground rules
- Demo mode must stay free: no key required, no network calls to paid APIs.
- API keys come from environment variables only; never commit a real key.
- Keep the footprint small (Python standard library on the server side).

## Ideas welcome
- Additional providers behind the same simple interface
- Better error messages when a key is missing or rate-limited
- Tests for demo-mode responses
