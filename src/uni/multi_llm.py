"""
Multi-LLM Engine with Fallback

Supports multiple LLM providers with automatic failover.
"""

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx
from openai import OpenAI


@dataclass
class LLMProvider:
    """LLM provider configuration."""

    name: str
    base_url: str
    api_key: str
    model: str
    priority: int = 0
    timeout: float = 60.0


class MultiLLMEngine:
    """Multi-provider LLM engine with fallback support."""

    PROVIDERS = {
        "kimi": {
            "base_url": "https://api.moonshot.cn/v1",
            "model": "moonshot-v1-8k",
        },
        "openai": {
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4",
        },
        "anthropic": {
            "base_url": "https://api.anthropic.com/v1",
            "model": "claude-3-sonnet-20240229",
        },
        "groq": {
            "base_url": "https://api.groq.com/openai/v1",
            "model": "llama3-70b-8192",
        },
        "local": {
            "base_url": "http://localhost:11434/v1",
            "model": "llama2",
        },
    }

    def __init__(
        self,
        primary_key: Optional[str] = None,
        providers: Optional[List[str]] = None,
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ):
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.providers = self._setup_providers(primary_key, providers)
        self.current_provider_idx = 0
        self.metrics = {
            "calls": 0,
            "failures": 0,
            "fallbacks": 0,
            "latency": [],
        }

    def _setup_providers(
        self,
        primary_key: Optional[str],
        provider_names: Optional[List[str]],
    ) -> List[LLMProvider]:
        """Setup provider chain with priority."""
        providers = []

        if provider_names is None:
            provider_names = ["kimi", "openai", "groq"]

        for i, name in enumerate(provider_names):
            if name not in self.PROVIDERS:
                continue

            config = self.PROVIDERS[name]
            api_key = None

            # Try to get API key from env
            if name == "kimi":
                api_key = os.environ.get("KIMI_API_KEY") or primary_key
            elif name == "openai":
                api_key = os.environ.get("OPENAI_API_KEY")
            elif name == "anthropic":
                api_key = os.environ.get("ANTHROPIC_API_KEY")
            elif name == "groq":
                api_key = os.environ.get("GROQ_API_KEY")
            elif name == "local":
                api_key = "dummy"

            if api_key:
                providers.append(
                    LLMProvider(
                        name=name,
                        base_url=config["base_url"],
                        api_key=api_key,
                        model=config["model"],
                        priority=i,
                    )
                )

        if not providers:
            raise ValueError("No valid LLM providers configured")

        return providers

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_retries: int = 3,
    ) -> str:
        """
        Generate with automatic fallback.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            max_retries: Max retries per provider

        Returns:
            Generated text
        """
        self.metrics["calls"] += 1
        start_time = time.time()

        last_error = None

        for provider in self.providers[self.current_provider_idx :]:
            for attempt in range(max_retries):
                try:
                    client = OpenAI(
                        api_key=provider.api_key,
                        base_url=provider.base_url,
                        http_client=httpx.Client(timeout=provider.timeout),
                    )

                    messages = []
                    if system_prompt:
                        messages.append({"role": "system", "content": system_prompt})
                    messages.append({"role": "user", "content": prompt})

                    response = client.chat.completions.create(
                        model=provider.model,
                        messages=messages,
                        temperature=self.temperature,
                        max_tokens=self.max_tokens,
                    )

                    latency = time.time() - start_time
                    self.metrics["latency"].append(latency)

                    return response.choices[0].message.content

                except Exception as e:
                    last_error = e
                    if attempt < max_retries - 1:
                        time.sleep(0.5 * (2**attempt))  # Exponential backoff
                    continue

            # Provider failed, try next
            self.metrics["failures"] += 1
            self.current_provider_idx += 1
            self.metrics["fallbacks"] += 1

        # All providers failed
        raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")

    def stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
    ):
        """
        Stream generation with fallback.

        Yields:
            Chunks of generated text
        """
        for provider in self.providers[self.current_provider_idx :]:
            try:
                client = OpenAI(
                    api_key=provider.api_key,
                    base_url=provider.base_url,
                    http_client=httpx.Client(timeout=provider.timeout),
                )

                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                messages.append({"role": "user", "content": prompt})

                response = client.chat.completions.create(
                    model=provider.model,
                    messages=messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    stream=True,
                )

                for chunk in response:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content

                return

            except Exception:
                self.current_provider_idx += 1
                continue

        raise RuntimeError("All LLM providers failed for streaming")

    def evaluate(self, prompt: str) -> str:
        """Quick evaluation (non-streaming)."""
        return self.generate(
            prompt,
            system_prompt="You are a precise evaluation engine. Respond with JSON only.",
        )

    def get_metrics(self) -> Dict[str, Any]:
        """Get engine metrics."""
        metrics = self.metrics.copy()
        if metrics["latency"]:
            metrics["avg_latency"] = sum(metrics["latency"]) / len(metrics["latency"])
            metrics["min_latency"] = min(metrics["latency"])
            metrics["max_latency"] = max(metrics["latency"])
        else:
            metrics["avg_latency"] = 0
            metrics["min_latency"] = 0
            metrics["max_latency"] = 0
        return metrics


class StreamingResultGenerator:
    """Generator that yields intermediate results."""

    def __init__(self, llm_engine: MultiLLMEngine):
        self.llm_engine = llm_engine

    def generate_with_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        chunk_callback=None,
    ):
        """
        Generate with streaming and callback support.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            chunk_callback: Function to call with each chunk

        Yields:
            Dict with chunk info
        """
        buffer = []

        for chunk in self.llm_engine.stream(prompt, system_prompt):
            buffer.append(chunk)

            result = {
                "chunk": chunk,
                "buffer": "".join(buffer),
                "finished": False,
            }

            if chunk_callback:
                chunk_callback(result)

            yield result

        # Final result
        yield {
            "chunk": "",
            "buffer": "".join(buffer),
            "finished": True,
            "complete": True,
        }
