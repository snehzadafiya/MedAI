import asyncio
import json

import httpx

from app.core.config import settings as cfg


def request(provider, system, content):
    model = cfg.providers[provider]
    messages = [dict(role="system", content=system), dict(role="user", content=content)]
    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse"
        return (
            url,
            {"x-goog-api-key": cfg.google_api_key},
            dict(
                systemInstruction={"parts": [{"text": system}]},
                contents=[{"role": "user", "parts": [{"text": content}]}],
                generationConfig={"maxOutputTokens": 2048},
            ),
        )
    if provider == "openai":
        return (
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {cfg.openai_api_key}"},
            dict(
                model=model, messages=messages, stream=True, max_completion_tokens=1200
            ),
        )
    return (
        cfg.ollama_base_url.rstrip("/") + "/api/chat",
        {},
        dict(
            model=model,
            messages=messages,
            stream=True,
            options={"num_predict": 1000, "temperature": 0.1},
        ),
    )


def parse(provider, line):
    if provider != "ollama" and not line.startswith("data:"):
        return ""
    raw = line.removeprefix("data:").strip()
    if not raw or raw == "[DONE]":
        return ""
    data = json.loads(raw)
    if "error" in data:
        raise ValueError("Provider error")
    if provider == "gemini":
        return "".join(
            p.get("text", "")
            for c in data.get("candidates", [])
            for p in c.get("content", {}).get("parts", [])
            if not p.get("thought")
        )
    if provider == "openai":
        return "".join(
            c.get("delta", {}).get("content") or "" for c in data.get("choices", [])
        )
    return data.get("message", {}).get("content", "")


async def stream(provider, system, content):
    url, headers, body = request(provider, system, content)
    async with httpx.AsyncClient(timeout=cfg.request_timeout) as client:
        for attempt in range(2):
            try:
                async with client.stream(
                    "POST", url, headers=headers, json=body
                ) as response:
                    if response.status_code in (429, 502, 503, 504) and not attempt:
                        await asyncio.sleep(1)
                        continue
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if text := parse(provider, line):
                            yield text
                    return
            except (httpx.ConnectTimeout, httpx.ConnectError):
                if attempt:
                    raise
                await asyncio.sleep(0.5)
