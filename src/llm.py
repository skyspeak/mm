from __future__ import annotations

import json
import os
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Protocol


class LLMResponse:
    """Generic LLM response container."""

    def __init__(self, text: str, model: str | None = None, usage: dict | None = None):
        self.text = text
        self.model = model
        self.usage = usage or {}


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> LLMResponse:
        """Generate text from the LLM."""
        raise NotImplementedError

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""
        raise NotImplementedError


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
        self._client = None

    @property
    def name(self) -> str:
        return "anthropic"

    def _get_client(self):
        if self._client is None:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
            except ImportError as exc:
                raise RuntimeError("Install 'anthropic' package: pip install anthropic") from exc
        return self._client

    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> LLMResponse:
        client = self._get_client()
        response = client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text = "".join(block.text for block in response.content if getattr(block, "text", None))
        return LLMResponse(
            text=text,
            model=self.model,
            usage={
                "input_tokens": response.usage.input_tokens if hasattr(response, "usage") else None,
                "output_tokens": response.usage.output_tokens if hasattr(response, "usage") else None,
            }
        )


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider."""

    def __init__(self, api_key: str | None = None, model: str | None = None, base_url: str | None = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self._client = None

    @property
    def name(self) -> str:
        return "openai"

    def _get_client(self):
        if self._client is None:
            try:
                import openai
                self._client = openai.OpenAI(api_key=self.api_key, base_url=self.base_url)
            except ImportError as exc:
                raise RuntimeError("Install 'openai' package: pip install openai") from exc
        return self._client

    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> LLMResponse:
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        text = response.choices[0].message.content or ""
        return LLMResponse(
            text=text,
            model=self.model,
            usage={
                "input_tokens": response.usage.prompt_tokens if response.usage else None,
                "output_tokens": response.usage.completion_tokens if response.usage else None,
            }
        )


class GoogleProvider(LLMProvider):
    """Google Gemini provider."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        self.model = model or os.getenv("GOOGLE_MODEL", "gemini-2.0-flash-lite")
        self._client = None

    @property
    def name(self) -> str:
        return "google"

    def _get_client(self):
        if self._client is None:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self._client = genai
            except ImportError as exc:
                raise RuntimeError("Install 'google-generativeai' package: pip install google-generativeai") from exc
        return self._client

    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> LLMResponse:
        client = self._get_client()
        model = client.GenerativeModel(self.model)
        # Gemini uses a combined prompt approach
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        response = model.generate_content(
            full_prompt,
            generation_config=client.types.GenerationConfig(max_output_tokens=max_tokens)
        )
        text = response.text if hasattr(response, "text") else ""
        return LLMResponse(
            text=text,
            model=self.model,
            usage={}  # Gemini doesn't provide token usage in the same way
        )


class OllamaProvider(LLMProvider):
    """Ollama local LLM provider."""

    def __init__(self, host: str | None = None, model: str | None = None):
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.2")

    @property
    def name(self) -> str:
        return "ollama"

    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> LLMResponse:
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("Install 'requests' package") from exc

        response = requests.post(
            f"{self.host}/api/generate",
            json={
                "model": self.model,
                "system": system_prompt,
                "prompt": user_prompt,
                "stream": False,
                "options": {"num_predict": max_tokens},
            },
        )
        response.raise_for_status()
        data = response.json()
        return LLMResponse(
            text=data.get("response", ""),
            model=self.model,
            usage={
                "prompt_tokens": data.get("prompt_eval_count"),
                "completion_tokens": data.get("eval_count"),
            }
        )


class LiteLLMProvider(LLMProvider):
    """LiteLLM proxy provider - supports 100+ models via single interface."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
    ):
        self.api_key = api_key or os.getenv("LITELLM_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("LITELLM_MODEL", "gpt-4o-mini")
        self.base_url = base_url or os.getenv("LITELLM_BASE_URL")
        self._client = None

    @property
    def name(self) -> str:
        return "litellm"

    def _get_client(self):
        if self._client is None:
            try:
                import openai
                self._client = openai.OpenAI(api_key=self.api_key, base_url=self.base_url)
            except ImportError as exc:
                raise RuntimeError("Install 'openai' package: pip install openai") from exc
        return self._client

    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 1200) -> LLMResponse:
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        text = response.choices[0].message.content or ""
        return LLMResponse(
            text=text,
            model=self.model,
            usage={
                "input_tokens": response.usage.prompt_tokens if response.usage else None,
                "output_tokens": response.usage.completion_tokens if response.usage else None,
            }
        )


def get_provider() -> LLMProvider | None:
    """Auto-detect and return the appropriate LLM provider based on environment."""
    provider_name = os.getenv("LLM_PROVIDER", "auto").lower()

    if provider_name == "auto":
        # Auto-detect based on available API keys
        if os.getenv("ANTHROPIC_API_KEY"):
            return AnthropicProvider()
        elif os.getenv("OPENAI_API_KEY"):
            return OpenAIProvider()
        elif os.getenv("GOOGLE_API_KEY"):
            return GoogleProvider()
        elif os.getenv("OLLAMA_HOST") or os.getenv("OLLAMA_MODEL"):
            return OllamaProvider()
        else:
            return None

    # Explicit provider selection
    if provider_name == "anthropic":
        return AnthropicProvider()
    elif provider_name == "openai":
        return OpenAIProvider()
    elif provider_name == "google":
        return GoogleProvider()
    elif provider_name == "ollama":
        return OllamaProvider()
    elif provider_name == "litellm":
        return LiteLLMProvider()
    else:
        raise ValueError(f"Unknown LLM provider: {provider_name}")


def generate_with_llm(
    system_prompt: str,
    user_prompt: str,
    provider: LLMProvider | None = None,
    max_tokens: int = 1200,
) -> str:
    """Generate text using the specified or auto-detected provider."""
    if provider is None:
        provider = get_provider()

    if provider is None:
        raise RuntimeError(
            "No LLM provider configured. Set one of:\n"
            "  - ANTHROPIC_API_KEY (for Claude)\n"
            "  - OPENAI_API_KEY (for OpenAI GPT)\n"
            "  - GOOGLE_API_KEY (for Gemini)\n"
            "  - OLLAMA_HOST (for local Ollama)\n"
            "Or set LLM_PROVIDER explicitly with the appropriate key."
        )

    response = provider.generate(system_prompt, user_prompt, max_tokens)
    return response.text
