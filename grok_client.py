"""Thin wrapper around the xAI Grok API (OpenAI-compatible)."""

from __future__ import annotations

import os

from openai import APIConnectionError, APIError, AsyncOpenAI, RateLimitError

DEFAULT_MODEL = os.getenv("GROK_MODEL", "grok-4.7")
MAX_TURNS = 20
BASE_URL = os.getenv("XAI_BASE_URL", "https://api.x.ai/v1")

SYSTEM_PROMPT = os.getenv(
    "GROK_SYSTEM_PROMPT",
    "You are a helpful, direct assistant answering in a Telegram chat. "
    "Keep replies short unless the user asks for depth. "
    "Reply in the language the user writes in.",
)


class GrokError(RuntimeError):
    """Raised when the upstream API fails in a way the bot should report."""


def build_client(api_key: str | None = None) -> AsyncOpenAI:
    key = api_key or os.getenv("XAI_API_KEY")
    if not key:
        raise GrokError(
            "XAI_API_KEY ist nicht gesetzt. Lege eine .env-Datei an "
            "(siehe .env.example) oder exportiere die Variable."
        )
    return AsyncOpenAI(api_key=key, base_url=BASE_URL)


def _messages(history: list[dict[str, str]]) -> list[dict[str, str]]:
    return [{"role": "system", "content": SYSTEM_PROMPT}, *history]


async def complete(
    client: AsyncOpenAI,
    history: list[dict[str, str]],
    model: str = DEFAULT_MODEL,
    temperature: float = 0.7,
    max_tokens: int = 2048,
) -> str:
    """Non-streaming completion. `history` is a list of {role, content} dicts."""
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=_messages(history),
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except RateLimitError as exc:
        raise GrokError("Rate limit erreicht - bitte kurz warten.") from exc
    except APIConnectionError as exc:
        raise GrokError("Keine Verbindung zur xAI-API.") from exc
    except APIError as exc:
        raise GrokError(f"xAI-API-Fehler: {exc}") from exc

    if not response.choices:
        raise GrokError("Leere Antwort von der xAI-API.")
    return response.choices[0].message.content or ""


async def stream(
    client: AsyncOpenAI,
    history: list[dict[str, str]],
    model: str = DEFAULT_MODEL,
    temperature: float = 0.7,
    max_tokens: int = 2048,
):
    """Yield text deltas as they arrive. Same arguments as `complete`."""
    try:
        stream_obj = await client.chat.completions.create(
            model=model,
            messages=_messages(history),
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )
        async for chunk in stream_obj:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content
    except RateLimitError as exc:
        raise GrokError("Rate limit erreicht - bitte kurz warten.") from exc
    except APIConnectionError as exc:
        raise GrokError("Keine Verbindung zur xAI-API.") from exc
    except APIError as exc:
        raise GrokError(f"xAI-API-Fehler: {exc}") from exc
