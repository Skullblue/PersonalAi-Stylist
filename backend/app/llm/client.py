from __future__ import annotations

from collections.abc import AsyncGenerator, Sequence

import httpx

from app.config import settings

_OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
_TIMEOUT = 30


class LLMClient:
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or settings.openrouter_api_key
        self.model = model or settings.openrouter_model
        self._client = httpx.AsyncClient(timeout=_TIMEOUT)

    async def chat_completion(
        self,
        messages: Sequence[dict[str, str]],
    ) -> str:
        if not self.api_key:
            raise RuntimeError("OpenRouter API key not configured")

        body = {
            "model": self.model,
            "messages": list(messages),
        }

        response = await self._client.post(
            _OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=body,
        )
        response.raise_for_status()
        data = response.json()
        choices = data.get("choices", [])
        if not choices:
            raise RuntimeError("OpenRouter returned no choices")
        return str(choices[0]["message"]["content"])

    async def chat_completion_stream(
        self,
        messages: Sequence[dict[str, str]],
    ) -> AsyncGenerator[str, None]:
        if not self.api_key:
            raise RuntimeError("OpenRouter API key not configured")

        body = {
            "model": self.model,
            "messages": list(messages),
            "stream": True,
        }

        async with self._client.stream(
            "POST",
            _OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=body,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        import json
                        chunk = json.loads(data_str)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

    async def close(self) -> None:
        await self._client.aclose()
