"""Model providers for the tutor, the study chat and the tutor eval (examples/tutor-eval/).

One call shape for every provider: a system prompt and one user message in, text out, with what it
cost and how long it took (seconds to the end, seconds to the first visible token).

Built in, each offered only when its key is set in the board's environment (deployment secrets, never
the store, never a request):

    claude   Anthropic Messages API        ANTHROPIC_API_KEY   GYMHUB_TUTOR_MODEL (default claude-sonnet-5-5)
    openai   OpenAI Chat Completions       OPENAI_API_KEY      GYMHUB_OPENAI_MODEL (default gpt-6.2-sol)

More OpenAI-compatible servers (Modal Direct endpoints such as DeepSeek or Kimi, the Qwen4 vLLM app in
deploy/modal/qwen_vllm.py, Ollama, any vLLM) come from GYMHUB_LLM_PROVIDERS, a JSON list:

    [{"id": "qwen4", "label": "Qwen4 35B-A3B (Modal)", "base_url": "https://...modal.run/v1",
      "model": "Qwen/Qwen4-35B-A3B-FP8", "key_env": "GYMHUB_QWEN_KEY", "gpu_usd_per_hour": 4.29,
      "params": {"reasoning_effort": "low"}}]

An entry names the environment variable (key_env) or mounted file (key_file, under /var/run/) that holds
its key, never the key. Prices are dollars per million tokens ("price": {"input", "output", "cache_read"});
a self-hosted model is charged by wall time at gpu_usd_per_hour instead, as if it served one request at a
time, which over-counts and so keeps the monthly caps safe. A model with neither is charged at UNKNOWN_PRICE.
"""

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx

ANTHROPIC_PRICES = {
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50, "cache_read": 0.01, "cache_write": 0.125},
    "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_read": 0.10, "cache_write": 2.50},
    "claude-sonnet-5": {"input": 2.0, "output": 10.0, "cache_read": 0.20, "cache_write": 2.50},
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_read": 0.20, "cache_write": 5.0},
    "claude-opus-5": {"input": 5.0, "output": 25.0, "cache_read": 0.50, "cache_write": 6.25},
    "claude-opus-4-8": {"input": 5.0, "output": 25.0, "cache_read": 0.50, "cache_write": 6.25},
    "claude-fable-5-2": {"input": 8.0, "output": 40.0, "cache_read": 0.20, "cache_write": 10.0},
}
# developers.openai.com model pages, December 2026.
OPENAI_PRICES = {
    "gpt-6.3-astra": {"input": 8.0, "output": 40.0, "cache_read": 0.40},
    "gpt-6.2-astra": {"input": 8.0, "output": 40.0, "cache_read": 0.40},
    "gpt-6.2-sol": {"input": 2.0, "output": 10.0, "cache_read": 0.10},
    "gpt-6-luna": {"input": 0.10, "output": 0.50, "cache_read": 0.01},
}
UNKNOWN_PRICE = {"input": 10.0, "output": 50.0, "cache_read": 1.0, "cache_write": 12.5}
OPENAI_URL = "https://api.openai.com/v1"
_KEY_ENV = re.compile(r"(?:GYMHUB|OPENAI|ANTHROPIC|MODAL)_[A-Z0-9_]+")
_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
MAX_TEXT = 60_000


class ProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class Provider:
    id: str
    label: str
    kind: str  # "anthropic" or "openai" (any OpenAI-compatible Chat Completions server)
    model: str
    base_url: str = ""
    key_env: str = ""
    key_file: str = ""
    price: dict | None = None
    gpu_usd_per_hour: float = 0.0
    params: dict = field(default_factory=dict)
    max_tokens_field: str = "max_tokens"

    def key(self) -> str:
        if self.key_file:
            try:
                return Path(self.key_file).read_text().strip()
            except OSError:
                return ""
        return os.environ.get(self.key_env, "").strip()

    def configured(self) -> bool:
        return bool(self.key()) and (self.kind == "anthropic" or bool(self.base_url))

    def public(self) -> dict:
        return {"id": self.id, "label": self.label, "model": self.model}


@dataclass
class Reply:
    text: str
    provider: str
    model: str
    stop: str = "end"  # end, length, refusal
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    usd: float = 0.0
    seconds: float = 0.0
    first_token_seconds: float | None = None

    def stats(self) -> dict:
        return {"provider": self.provider, "model": self.model, "seconds": round(self.seconds, 2),
                "first_token_seconds": None if self.first_token_seconds is None else round(self.first_token_seconds, 2),
                "input_tokens": self.input_tokens, "output_tokens": self.output_tokens, "usd": round(self.usd, 6)}


def builtin() -> list[Provider]:
    return [
        Provider("claude", "Claude (Anthropic API)", "anthropic", os.environ.get("GYMHUB_TUTOR_MODEL", "claude-sonnet-5-5"),
                 key_env="ANTHROPIC_API_KEY"),
        Provider("openai", "OpenAI API", "openai", os.environ.get("GYMHUB_OPENAI_MODEL", "gpt-6.2-sol"), base_url=OPENAI_URL,
                 key_env="OPENAI_API_KEY", params={"reasoning_effort": "low"}, max_tokens_field="max_completion_tokens"),
    ]


def from_config(entries) -> list[Provider]:
    """Parse GYMHUB_LLM_PROVIDERS-shaped entries. Bad entries raise ValueError: a typo should fail the deploy, not hide a model."""
    out = []
    for entry in entries or []:
        if not isinstance(entry, dict) or not _ID.fullmatch(str(entry.get("id", ""))) or not entry.get("model"):
            raise ValueError(f"provider entries need an id (lowercase, dashes) and a model: {entry!r}")
        base = str(entry.get("base_url", "")).rstrip("/")
        if not re.fullmatch(r"https://[\w.-]+(:\d+)?(/[\w./-]*)?|http://(localhost|127\.0\.0\.1)(:\d+)?(/[\w./-]*)?", base):
            raise ValueError(f"provider {entry['id']}: base_url must be https:// (or http://localhost)")
        key_env, key_file = str(entry.get("key_env", "")), str(entry.get("key_file", ""))
        if key_env and not _KEY_ENV.fullmatch(key_env):
            raise ValueError(f"provider {entry['id']}: key_env must be a GYMHUB_/OPENAI_/ANTHROPIC_/MODAL_ variable name")
        if key_file and not re.fullmatch(r"/var/run/[\w./-]+", key_file):
            raise ValueError(f"provider {entry['id']}: key_file must be under /var/run/")
        if not key_env and not key_file:
            raise ValueError(f"provider {entry['id']}: name key_env or key_file (never the key itself)")
        params = entry.get("params") or {}
        if not isinstance(params, dict) or {"messages", "model", "stream"} & set(params):
            raise ValueError(f"provider {entry['id']}: params may not set messages, model or stream")
        out.append(Provider(entry["id"], str(entry.get("label") or entry["id"]), "openai", str(entry["model"]), base_url=base,
                            key_env=key_env, key_file=key_file, price=entry.get("price"),
                            gpu_usd_per_hour=float(entry.get("gpu_usd_per_hour") or 0), params=params,
                            max_tokens_field=str(entry.get("max_tokens_field") or "max_tokens")))
    return out


def providers() -> list[Provider]:
    extra = from_config(json.loads(os.environ.get("GYMHUB_LLM_PROVIDERS") or "[]"))
    seen, out = set(), []
    for p in builtin() + extra:
        if p.id not in seen:
            seen.add(p.id)
            out.append(p)
    return out


def get(provider_id: str) -> Provider | None:
    return next((p for p in providers() if p.id == provider_id), None)


def available() -> list[Provider]:
    return [p for p in providers() if p.configured()]


def price_of(p: Provider, model: str) -> dict | None:
    if p.price:
        return p.price
    table = ANTHROPIC_PRICES if p.kind == "anthropic" else OPENAI_PRICES if p.base_url == OPENAI_URL else {}
    if model in table:
        return table[model]
    dated = [name for name in table if model.startswith(name + "-20")]  # a dated snapshot of a listed model
    return table[max(dated, key=len)] if dated else None


def cost(p: Provider, reply: Reply) -> float:
    price = price_of(p, reply.model)
    if price is None and p.gpu_usd_per_hour:
        return reply.seconds * p.gpu_usd_per_hour / 3600
    price = price or UNKNOWN_PRICE
    uncached = max(reply.input_tokens - (reply.cache_read_tokens if p.kind == "openai" else 0), 0)
    return (uncached * price["input"] + reply.output_tokens * price["output"]
            + reply.cache_read_tokens * price.get("cache_read", price["input"])
            + reply.cache_write_tokens * price.get("cache_write", price["input"])) / 1_000_000


# ---- calls ---------------------------------------------------------------------------------------


def stream(p: Provider, system: str, prompt: str, *, max_tokens: int = 4000, effort: str = "low", client=None):
    """Yield visible text as it arrives; the generator's return value is the Reply (see complete())."""
    if p.kind == "anthropic":
        return (yield from _anthropic(p, system, prompt, max_tokens, effort, client))
    return (yield from _openai(p, system, prompt, max_tokens, client))


def complete(p: Provider, system: str, prompt: str, **kwargs) -> Reply:
    gen = stream(p, system, prompt, **kwargs)
    try:
        while True:
            next(gen)
    except StopIteration as done:
        return done.value


def _anthropic(p, system, prompt, max_tokens, effort, client):
    import anthropic

    client = client or anthropic.Anthropic(api_key=p.key(), timeout=120, max_retries=2)
    started = time.monotonic()
    first = None
    with client.beta.messages.stream(
        model=p.model,
        max_tokens=max_tokens,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # a declined request is retried on a fallback model in the same call
        output_config={"effort": effort},
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": prompt}],
    ) as events:
        for text in events.text_stream:
            if text:
                if first is None:
                    first = time.monotonic() - started
                yield text
        message = events.get_final_message()
    served = getattr(message, "model", None)
    usage = message.usage
    get = lambda name: getattr(usage, name, 0) or 0  # noqa: E731
    reply = Reply(
        text="".join(b.text for b in message.content if b.type == "text").strip(),
        provider=p.id, model=served if isinstance(served, str) else p.model,
        stop={"refusal": "refusal", "max_tokens": "length"}.get(message.stop_reason, "end"),
        input_tokens=get("input_tokens"), output_tokens=get("output_tokens"),
        cache_read_tokens=get("cache_read_input_tokens"), cache_write_tokens=get("cache_creation_input_tokens"),
        seconds=time.monotonic() - started, first_token_seconds=first)
    reply.usd = cost(p, reply)
    return reply


def _http_client() -> httpx.Client:
    return httpx.Client(timeout=httpx.Timeout(180, connect=15), trust_env=False)


def _openai(p, system, prompt, max_tokens, client):
    payload = {**p.params, "model": p.model, "stream": True, "stream_options": {"include_usage": True},
               p.max_tokens_field: max_tokens,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    headers = {"Authorization": "Bearer " + p.key()}
    started = time.monotonic()
    first, parts, size, usage, finish, served = None, [], 0, {}, None, p.model
    http = client or _http_client()
    try:
        with http.stream("POST", p.base_url + "/chat/completions", json=payload, headers=headers) as reply:
            if reply.status_code != 200:
                reply.read()
                raise ProviderError(f"{p.label} answered HTTP {reply.status_code}: {reply.text[:300]}")
            for line in reply.iter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                event = json.loads(data)
                if not isinstance(event, dict) or event.get("error"):
                    raise ProviderError(f"{p.label} failed mid-stream: {str(event)[:300]}")
                served = event.get("model") or served
                usage = event.get("usage") or usage
                for choice in event.get("choices") or []:
                    text = (choice.get("delta") or {}).get("content")  # reasoning_content is never shown
                    if isinstance(text, str) and text:
                        if first is None:
                            first = time.monotonic() - started
                        size += len(text)
                        if size > MAX_TEXT:
                            raise ProviderError(f"{p.label} sent an over-long answer")
                        parts.append(text)
                        yield text
                    finish = choice.get("finish_reason") or finish
    finally:
        if client is None:
            http.close()
    if first is None and finish is None:
        raise ProviderError(f"{p.label} ended without an answer")
    details = usage.get("prompt_tokens_details") or {}
    out = Reply(text="".join(parts).strip(), provider=p.id, model=str(served),
                stop={"length": "length", "content_filter": "refusal"}.get(finish, "end"),
                input_tokens=int(usage.get("prompt_tokens") or 0), output_tokens=int(usage.get("completion_tokens") or 0),
                cache_read_tokens=int(details.get("cached_tokens") or 0),
                seconds=time.monotonic() - started, first_token_seconds=first)
    out.usd = cost(p, out)
    return out
