"""Minimal Groq client. The key is sent in a header over HTTPS, never on a command line."""
from __future__ import annotations

import requests

BASE = "https://api.groq.com/openai/v1"
STT_MODEL = "whisper-large-v3-turbo"
FAST_MODEL = "openai/gpt-oss-20b"
BIG_MODEL = "openai/gpt-oss-120b"


class GroqError(RuntimeError):
    pass


def _check(r: requests.Response) -> dict:
    try:
        data = r.json()
    except ValueError:
        raise GroqError(f"Bad reply from Groq (HTTP {r.status_code})")
    if r.status_code >= 400:
        raise GroqError(data.get("error", {}).get("message", f"HTTP {r.status_code}"))
    return data


def transcribe(key: str, wav: bytes, lang: str = "", hint: str = "") -> str:
    data = {"model": STT_MODEL, "response_format": "json", "temperature": "0"}
    if lang:
        data["language"] = lang
    if hint:
        data["prompt"] = hint[:800]
    r = requests.post(
        f"{BASE}/audio/transcriptions",
        headers={"Authorization": f"Bearer {key}"},
        data=data,
        files={"file": ("audio.wav", wav, "audio/wav")},
        timeout=30,
    )
    return _check(r).get("text", "").strip()


def chat(key: str, prompt: str, big: bool = False) -> str:
    r = requests.post(
        f"{BASE}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": BIG_MODEL if big else FAST_MODEL,
            "temperature": 0.2,
            "reasoning_effort": "low",
            "max_completion_tokens": 2000,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=25,
    )
    text = (_check(r)["choices"][0]["message"].get("content") or "").strip()
    if not text:
        raise GroqError("Empty reply from Groq")
    return text
