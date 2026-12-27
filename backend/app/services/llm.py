"""Minimal Gemini and Qwen (DashScope, OpenAI-compatible) clients over httpx.

Both support one round of tool calls and streamed final answers.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("llm")

ToolRunner = Callable[[str, dict[str, Any]], dict[str, Any]]


@dataclass
class Message:
    role: str  # "user" or "assistant"
    content: str


@dataclass
class Completion:
    text: str
    tools_used: list[str] = field(default_factory=list)
    tool_results: list[dict[str, Any]] = field(default_factory=list)


class Provider(Protocol):
    name: str

    def complete(
        self, system: str, messages: list[Message], tools: list[dict] | None, run_tool: ToolRunner | None
    ) -> Completion: ...

    def stream(self, system: str, messages: list[Message], extra: list[Any] | None = None) -> Iterator[str]: ...

    def tool_round(
        self, system: str, messages: list[Message], tools: list[dict], run_tool: ToolRunner
    ) -> tuple[list[Any], Completion]: ...


def _log_usage(provider: str, usage: dict[str, Any] | None) -> None:
    if usage:
        logger.info("%s usage %s", provider, json.dumps(usage, default=str))


def _sse_lines(response: httpx.Response) -> Iterator[str]:
    for line in response.iter_lines():
        if line.startswith("data:"):
            data = line[5:].strip()
            if data and data != "[DONE]":
                yield data


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout: float) -> None:
        self.api_key, self.model, self.timeout = api_key, model, timeout
        self.base = f"https://generativelanguage.googleapis.com/v1beta/models/{model}"

    def _headers(self) -> dict[str, str]:
        return {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}

    def _body(self, system: str, contents: list[dict], tools: list[dict] | None) -> dict[str, Any]:
        body: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 900},
        }
        if tools:
            body["tools"] = [{"functionDeclarations": tools}]
        return body

    @staticmethod
    def _contents(messages: list[Message]) -> list[dict]:
        return [
            {"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]} for m in messages
        ]

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(f"{self.base}:generateContent", headers=self._headers(), json=body)
            response.raise_for_status()
            data = response.json()
        _log_usage(self.name, data.get("usageMetadata"))
        return data

    @staticmethod
    def _parts(data: dict[str, Any]) -> list[dict]:
        candidates = data.get("candidates") or []
        return (candidates[0].get("content") or {}).get("parts", []) if candidates else []

    def tool_round(self, system, messages, tools, run_tool):
        contents = self._contents(messages)
        data = self._post(self._body(system, contents, tools))
        parts = self._parts(data)
        calls = [p["functionCall"] for p in parts if "functionCall" in p]
        if not calls:
            return contents, Completion(text="".join(p.get("text", "") for p in parts))
        used, results = [], []
        contents.append({"role": "model", "parts": [{"functionCall": c} for c in calls]})
        responses = []
        for call in calls:
            result = run_tool(call["name"], call.get("args") or {})
            used.append(call["name"])
            results.append(result)
            responses.append({"functionResponse": {"name": call["name"], "response": result}})
        contents.append({"role": "user", "parts": responses})
        return contents, Completion(text="", tools_used=used, tool_results=results)

    def complete(self, system, messages, tools, run_tool):
        if tools and run_tool:
            contents, first = self.tool_round(system, messages, tools, run_tool)
            if first.text:
                return first
        else:
            contents, first = self._contents(messages), Completion(text="")
        data = self._post(self._body(system, contents, None))
        first.text = "".join(p.get("text", "") for p in self._parts(data))
        return first

    def stream(self, system, messages, extra=None):
        contents = extra if extra is not None else self._contents(messages)
        with httpx.Client(timeout=self.timeout) as client:
            with client.stream(
                "POST",
                f"{self.base}:streamGenerateContent?alt=sse",
                headers=self._headers(),
                json=self._body(system, contents, None),
            ) as response:
                response.raise_for_status()
                for data in _sse_lines(response):
                    chunk = json.loads(data)
                    if chunk.get("usageMetadata") and (chunk.get("candidates") or [{}])[0].get("finishReason"):
                        _log_usage(self.name, chunk["usageMetadata"])
                    for part in self._parts(chunk):
                        if part.get("text"):
                            yield part["text"]


class OpenAICompatibleProvider:
    """Qwen through DashScope's OpenAI-compatible API."""

    def __init__(self, name: str, api_key: str, model: str, base_url: str, timeout: float) -> None:
        self.name, self.api_key, self.model, self.timeout = name, api_key, model, timeout
        self.url = f"{base_url.rstrip('/')}/chat/completions"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    @staticmethod
    def _messages(system: str, messages: list[Message]) -> list[dict]:
        return [{"role": "system", "content": system}] + [{"role": m.role, "content": m.content} for m in messages]

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(self.url, headers=self._headers(), json=body)
            response.raise_for_status()
            data = response.json()
        _log_usage(self.name, data.get("usage"))
        return data

    def tool_round(self, system, messages, tools, run_tool):
        msgs = self._messages(system, messages)
        data = self._post(
            {
                "model": self.model,
                "messages": msgs,
                "temperature": 0.3,
                "tools": [{"type": "function", "function": t} for t in tools],
            }
        )
        message = data["choices"][0]["message"]
        calls = message.get("tool_calls") or []
        if not calls:
            return msgs, Completion(text=message.get("content") or "")
        msgs.append({"role": "assistant", "content": message.get("content") or "", "tool_calls": calls})
        used, results = [], []
        for call in calls:
            fn = call["function"]
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            result = run_tool(fn["name"], args)
            used.append(fn["name"])
            results.append(result)
            msgs.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
        return msgs, Completion(text="", tools_used=used, tool_results=results)

    def complete(self, system, messages, tools, run_tool):
        if tools and run_tool:
            msgs, first = self.tool_round(system, messages, tools, run_tool)
            if first.text:
                return first
        else:
            msgs, first = self._messages(system, messages), Completion(text="")
        data = self._post({"model": self.model, "messages": msgs, "temperature": 0.3})
        first.text = data["choices"][0]["message"].get("content") or ""
        return first

    def stream(self, system, messages, extra=None):
        msgs = extra if extra is not None else self._messages(system, messages)
        body = {
            "model": self.model,
            "messages": msgs,
            "temperature": 0.3,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        with httpx.Client(timeout=self.timeout) as client:
            with client.stream("POST", self.url, headers=self._headers(), json=body) as response:
                response.raise_for_status()
                for data in _sse_lines(response):
                    chunk = json.loads(data)
                    if chunk.get("usage"):
                        _log_usage(self.name, chunk["usage"])
                    for choice in chunk.get("choices") or []:
                        text = (choice.get("delta") or {}).get("content")
                        if text:
                            yield text


def get_provider() -> Provider | None:
    """The configured provider, falling back to the other one if only its key is set."""
    settings = get_settings()
    gemini = (
        GeminiProvider(settings.gemini_api_key, settings.gemini_model, settings.ai_timeout_seconds)
        if settings.gemini_api_key
        else None
    )
    qwen = (
        OpenAICompatibleProvider(
            "qwen", settings.qwen_api_key, settings.qwen_model, settings.qwen_base_url, settings.ai_timeout_seconds
        )
        if settings.qwen_api_key
        else None
    )
    choice = settings.ai_provider.lower()
    if choice == "fallback":
        return None
    if choice == "qwen":
        return qwen or gemini
    return gemini or qwen
