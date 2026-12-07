"""Vendored LLM adapter (stdlib only).

Copied verbatim from `prefdyn-lab/llmexp/adapter.py` (MIT, (c) 2026 Oneone12345)
so that a clean clone of this repository can re-run probes without a sibling
checkout. Upstream:
https://github.com/Oneone12345/prefdyn-lab/blob/main/llmexp/adapter.py

Configuration is read from environment variables first, then from
`llmexp/local.json` (same directory as this file):
  LLM_BASE_URL   OpenAI-compatible base URL, default https://api.openai.com/v1
  LLM_MODEL      model name
  LLM_API_KEY    API key (never hard-code it)
  LLM_TIMEOUT    seconds, default 240
  LLM_THINKING   1 / 0, optional vendor-specific thinking switch
"""
