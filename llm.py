"""One function for every answer-generating model, so models can be swapped or compared fairly.

Providers
  gemini         Google Gemini through the google-genai SDK (what the app used so far)
  openai_compat  Any "OpenAI-style" chat API: Groq, OpenRouter, Together, OpenAI, a local Ollama server...
                 (they all accept POST {base_url}/chat/completions)

Which model the CHATBOT uses is chosen in .env:
  LLM_PROVIDER=gemini                      (default)  or  openai_compat
  LLM_MODEL=...                            (optional for gemini; required for openai_compat)
  LLM_BASE_URL=https://api.groq.com/openai/v1
  LLM_API_KEY=...

Retrieval (Gemini embeddings) and follow-up query rewriting always stay on Gemini, so every model
receives exactly the same retrieved context.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass

import requests
from dotenv import load_dotenv

import services

load_dotenv(services.BASE_DIR / ".env")


@dataclass
class LLMResult:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None


def app_config() -> dict:
    """Model settings for the running app, read from .env."""
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    return {
        "provider": provider,
        "model": os.getenv("LLM_MODEL") or (services.MODEL_NAME if provider == "gemini" else ""),
        "base_url": os.getenv("LLM_BASE_URL", ""),
        "api_key": os.getenv("LLM_API_KEY", ""),
    }


def describe(cfg: dict) -> str:
    return f"{cfg['provider']}:{cfg['model']}"


def generate(system_prompt: str, messages: list[dict], cfg: dict | None = None,
             temperature: float | None = None) -> LLMResult:
    """messages: [{'role': 'user'|'assistant', 'content': str}, ...] (the whole conversation)."""
    cfg = cfg or app_config()
    if cfg["provider"] == "gemini":
        return _gemini(cfg, system_prompt, messages, temperature)
    if cfg["provider"] == "openai_compat":
        return _openai_compat(cfg, system_prompt, messages, temperature)
    raise ValueError(f"Unknown LLM_PROVIDER '{cfg['provider']}'. Use 'gemini' or 'openai_compat'.")


# ------------------------------------------------------------------ Gemini
def _gemini(cfg, system_prompt, messages, temperature) -> LLMResult:
    from google.genai import types

    contents = [types.Content(role="user" if m["role"] == "user" else "model",
                              parts=[types.Part.from_text(text=m["content"])]) for m in messages]
    config = types.GenerateContentConfig(system_instruction=system_prompt,
                                         **({"temperature": temperature} if temperature is not None else {}))
    response = services.get_client().models.generate_content(
        model=cfg["model"] or services.MODEL_NAME, contents=contents, config=config)
    usage = getattr(response, "usage_metadata", None)
    return LLMResult((response.text or "").strip(),
                     getattr(usage, "prompt_token_count", None),
                     getattr(usage, "candidates_token_count", None))


# ----------------------------------------------------------- OpenAI-style APIs
def _headers(cfg: dict) -> dict:
    return {"Authorization": f"Bearer {cfg['api_key'].strip()}", "Content-Type": "application/json",
            "User-Agent": "pji-chatbot/1.0"}


def _openai_compat(cfg, system_prompt, messages, temperature, retries: int = 5) -> LLMResult:
    if not cfg.get("base_url") or not cfg.get("api_key") or not cfg.get("model"):
        raise RuntimeError("openai_compat needs a base URL, an API key and a model name "
                           "(LLM_BASE_URL, LLM_API_KEY, LLM_MODEL in .env).")
    body = {
        "model": cfg["model"],
        "messages": [{"role": "system", "content": system_prompt}]
                    + [{"role": m["role"], "content": m["content"]} for m in messages],
    }
    if temperature is not None:
        body["temperature"] = temperature
    headers = _headers(cfg)
    url = cfg["base_url"].rstrip("/") + "/chat/completions"

    for attempt in range(retries):
        resp = requests.post(url, json=body, headers=headers, timeout=120)
        if resp.status_code == 429 and attempt < retries - 1:       # free tiers are rate limited: wait and retry
            wait = float(resp.headers.get("retry-after", 0) or 0) or 5 * (2 ** attempt)
            time.sleep(min(wait, 60))
            continue
        if resp.status_code >= 400:
            raise RuntimeError(f"{describe(cfg)} returned {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        usage = data.get("usage") or {}
        text = (data["choices"][0]["message"].get("content") or "").strip()
        return LLMResult(text, usage.get("prompt_tokens"), usage.get("completion_tokens"))
    raise RuntimeError("Rate limit: still being refused after several retries.")


def list_models(cfg: dict) -> list[str]:
    """Ask an OpenAI-style provider which model names it offers (names change over time)."""
    resp = requests.get(cfg["base_url"].rstrip("/") + "/models", headers=_headers(cfg), timeout=60)
    if resp.status_code >= 400:
        raise RuntimeError(f"The provider answered {resp.status_code}: {resp.text[:300]}")
    return sorted(m["id"] for m in resp.json().get("data", []))