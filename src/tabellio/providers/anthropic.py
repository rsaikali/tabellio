"""Anthropic provider (``pip install 'tabellio[anthropic]'``)."""

from __future__ import annotations

import base64

import anthropic

from tabellio.errors import ProviderError

DEFAULT_MODEL = "claude-sonnet-5-6"
DEFAULT_TIMEOUT = 120.0
# Thinking tokens count toward max_tokens, so leave room beyond the JSON itself.
DEFAULT_MAX_TOKENS = 16000


class AnthropicProvider:
    name = "anthropic"

    def extract(
        self,
        *,
        image: bytes,
        mime: str,
        system_prompt: str,
        few_shot: list[dict[str, str]],
        user_prompt: str,
        api_key: str | None,
        model: str | None,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        timeout: float = DEFAULT_TIMEOUT,
        **options: object,
    ) -> str:
        if not api_key:
            raise ProviderError("anthropic provider requires an API key (BYOK)")
        client = anthropic.Anthropic(api_key=api_key, timeout=timeout, max_retries=0)
        messages: list[dict] = [{"role": m["role"], "content": m["content"]} for m in few_shot]
        messages.append(
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": mime,
                            "data": base64.b64encode(image).decode("ascii"),
                        },
                    },
                ],
            }
        )
        try:
            resp = client.messages.create(
                model=model or DEFAULT_MODEL,
                system=system_prompt,
                messages=messages,
                max_tokens=max_tokens,
            )
        except Exception as exc:
            raise ProviderError(f"anthropic call failed: {exc}") from exc
        parts = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
        text = "".join(parts).strip()
        if not text:
            raise ProviderError("anthropic returned an empty response")
        return text
