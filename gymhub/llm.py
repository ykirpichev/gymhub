"""Model providers for the tutor, the study chat and the tutor eval (examples/tutor-eval/).

One call shape for every provider: a system prompt and one user message in, text out, with what it
cost and how long it took (seconds to the end, seconds to the first visible token).

Built in, each offered only when its key is set in the board's environment (deployment secrets, never
the store, never a request):

    claude   Anthropic Messages API        ANTHROPIC_API_KEY   GYMHUB_TUTOR_MODEL (default claude-sonnet-5-6)
    openai   OpenAI Chat Completions       OPENAI_API_KEY      GYMHUB_OPENAI_MODEL (default gpt-6.2-sol); also openai-astra (gpt-6.3-astra), openai-luna (gpt-6-luna) and any other GPT-6+ the key lists

    qwen4    Qwen4-35B-A3B on Modal        Modal token (below)  GYMHUB_QWEN4_ENDPOINT (default the shared gymhub-qwen4 endpoint)
    deepseek DeepSeek on Modal             Modal token (below)  GYMHUB_DEEPSEEK_ENDPOINT, else the planner's or hosted agents' one
    kimi     Kimi K3.1 Pro on Modal        Modal token (below)  GYMHUB_KIMI_ENDPOINT, else the hosted agents' one

The Modal models use Modal's Model APIs (per token, nothing kept warm) through the inference gateway, with
a Modal proxy token ("id.secret") as the key: GYMHUB_MODAL_DIRECT_TOKEN (deploy/gcp.sh ai-key modal), else the
board's hosted-agent token GYMHUB_MODAL_PROXY_TOKEN, else the study planner's mounted key. They answer with
thinking off (MODAL_FAST): a tutor reply starts in about a second instead of after the model's reasoning
(examples/tutor-eval/speed.py measures it). Calls carry a routing affinity key per conversation, so Modal
keeps it on one replica and reuses the cached prompt prefix, and reuse one keep-alive connection.

More OpenAI-compatible servers (other Modal models such as Kimi, Ollama, any vLLM) come from
GYMHUB_LLM_PROVIDERS, a JSON list:

    [{"id": "qwen4", "label": "Qwen4 35B-A3B (Modal)", "base_url": "https://inference.us-west.modal.direct/v1",
      "model": "<endpoint>.us-west.modal.direct", "key_env": "GYMHUB_MODAL_PROXY_TOKEN",
      "price": {"input": 0.06, "output": 0.36, "cache_read": 0.003}}]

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

# platform.claude.com pricing, December 2026 (5-minute cache writes).
ANTHROPIC_PRICES = {
    "claude-sonnet-5-6": {"input": 2.0, "output": 10.0, "cache_read": 0.10, "cache_write": 2.50},
    "claude-opus-5-6": {"input": 4.0, "output": 20.0, "cache_read": 0.20, "cache_write": 5.0},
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
    "gpt-6.1-terra": {"input": 1.0, "output": 5.0, "cache_read": 0.05},
    "gpt-6-luna": {"input": 0.10, "output": 0.50, "cache_read": 0.01},
}
UNKNOWN_PRICE = {"input": 10.0, "output": 50.0, "cache_read": 1.0, "cache_write": 12.5}
OPENAI_URL = "https://api.openai.com/v1"
MODAL_GATEWAY = "https://inference.us-west.modal.direct/v1"
MODAL_HOST = re.compile(r"[a-z0-9-]+\.[a-z0-9-]+\.modal\.direct")
QWEN4_ENDPOINT = "gymhub-qwen4"
MODAL_KEYS = ("GYMHUB_MODAL_DIRECT_TOKEN", "GYMHUB_MODAL_PROXY_TOKEN", "/var/run/gymhub-planner/inference")
# Model APIs list prices per million tokens (modal.com/library, December 2026).
MODAL_PRICES = {"qwen4": {"input": 0.06, "output": 0.36, "cache_read": 0.003},
                "deepseek": {"input": 0.30, "output": 1.20, "cache_read": 0.03},
                "kimi": {"input": 2.0, "output": 10.0, "cache_read": 0.20}}
# Request fields that turn thinking off, so the first visible token comes at once (set from speed.py runs).
# DeepSeek V4.1 Flash on Modal, 3 tutor prompts x 3 (examples/tutor-eval/speed.py, 2026-12-14): thinking on, the
# first visible word came after 5.6 s (median; 2 of 9 replies spent all 2000 tokens thinking and showed nothing),
# 7.8 s to the end; thinking off, 0.7 s and 3.7 s, and 0.54 s on a reused connection.
_NO_THINKING = {"chat_template_kwargs": {"thinking": False, "enable_thinking": False}}
MODAL_FAST = {"qwen4": _NO_THINKING, "deepseek": _NO_THINKING, "kimi": _NO_THINKING}
THINKING = {"chat_template_kwargs": {"thinking": True, "enable_thinking": True}}

# The assistant's effort picker. Each level maps onto the provider's own control: Claude's output_config.effort,
# OpenAI's reasoning_effort, and thinking off/on for the open models on Modal (they have no middle setting).
# "fast" is what every provider did before the picker, so a request that names no effort is unchanged.
EFFORTS = {"fast": "Fast", "balanced": "Balanced", "deep": "Deep"}
DEFAULT_EFFORT = "fast"
EFFORT_HINTS = {"fast": "Answers at once",
                "balanced": "Thinks briefly first",
                "deep": "Thinks it through: slower, uses more tokens"}
_CLAUDE_EFFORT = {"fast": "low", "balanced": "medium", "deep": "high"}
_OPENAI_EFFORT = {"fast": "low", "balanced": "medium", "deep": "high"}
THINKING_TOKENS = 16384  # room for hidden reasoning before the visible answer at a thinking effort
# A typical assistant turn, for the cost hint next to each model: a statement, some code, a short answer.
TYPICAL_TURN = {"input": 3000, "output": 700}
# Reasoning tokens are billed as output: a rough multiple of the visible answer, for the hint only (charges use real usage).
OUTPUT_FACTOR = {"fast": 1, "balanced": 2, "deep": 4}
_KEY_ENV = re.compile(r"(?:GYMHUB|OPENAI|ANTHROPIC|MODAL)_[A-Z0-9_]+")
_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
MAX_TEXT = 60_000


def answer_usd(price: dict | None, thinking_effort=None) -> float | None:
    """A typical tutor answer's cost at these per-million-token prices; thinking_effort scales the output for the
    model's hidden reasoning (None or False: no thinking)."""
    if price is None:
        return None
    out = TYPICAL_TURN["output"] * (OUTPUT_FACTOR[thinking_effort] if thinking_effort else 1)
    return round((TYPICAL_TURN["input"] * price["input"] + out * price["output"]) / 1_000_000, 5)


class ProviderError(RuntimeError):
    """A model failed. `status` is the HTTP status when it refused the request before answering."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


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
    fallback_keys: tuple = ()  # more environment variables or /var/run files, tried in order
    efforts: tuple = ()  # the effort levels this model offers (EFFORTS); () means one fixed setting

    def key(self) -> str:
        for source in ((self.key_file or self.key_env), *self.fallback_keys):
            if not source:
                continue
            if source.startswith("/"):
                try:
                    value = Path(source).read_text().strip()
                except OSError:
                    value = ""
            else:
                value = os.environ.get(source, "").strip()
            if value:
                return value
        return ""

    def configured(self) -> bool:
        return bool(self.key()) and bool(self.model) and (self.kind == "anthropic" or bool(self.base_url))

    def modal(self) -> bool:
        return ".modal.direct" in self.base_url

    def public(self) -> dict:
        return {"id": self.id, "label": self.label, "model": self.model}

    def effort(self, wanted: str | None) -> str:
        """The effort to use: the one asked for if this model offers it, else the default."""
        return wanted if wanted in self.efforts else DEFAULT_EFFORT

    def describe(self) -> dict:
        """What the assistant's model picker shows: name, efforts and a rough cost of one answer per effort."""
        price = price_of(self, self.model)
        turn = {effort: answer_usd(price, self.thinks(effort) and effort) for effort in self.efforts or (DEFAULT_EFFORT,)}
        return {**self.public(), "efforts": list(self.efforts), "usd_per_answer": turn}

    def thinks(self, effort: str) -> bool:
        """Whether this effort spends noticeable hidden reasoning before the answer (Fast keeps it minimal or off)."""
        return effort != "fast" and effort in self.efforts

    def request_params(self, effort: str) -> dict:
        """Provider-specific request fields for an effort level (OpenAI-compatible providers)."""
        effort = self.effort(effort)
        if self.base_url == OPENAI_URL:
            return {**self.params, "reasoning_effort": _OPENAI_EFFORT[effort]}
        if self.modal() and self.efforts:
            return {**{k: v for k, v in self.params.items() if k != "chat_template_kwargs"},
                    **(THINKING if effort == "deep" else _NO_THINKING)}
        return dict(self.params)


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


ALL_EFFORTS = tuple(EFFORTS)
CLAUDE_NAMES = {"claude-sonnet-5-6": "Claude Sonnet 5.6", "claude-opus-5-6": "Claude Opus 5.6",
                "claude-sonnet-5-5": "Claude Sonnet 5.5", "claude-opus-5-5": "Claude Opus 5.5", "claude-haiku-5-5": "Claude Haiku 5.5",
                "claude-fable-5-2": "Claude Fable 5.2"}


def _claude(pid: str, model: str) -> Provider:
    return Provider(pid, CLAUDE_NAMES.get(model, f"Claude ({model})"), "anthropic", model, key_env="ANTHROPIC_API_KEY",
                    efforts=ALL_EFFORTS)


def _gpt_name(model: str) -> str:
    """gpt-6.2-sol -> GPT-6.2 Sol"""
    head, _, rest = model.partition("-")
    version, _, name = rest.partition("-")
    return f"{head.upper()}-{version} {name.replace('-', ' ').title()}".strip() if head == "gpt" and version else model


def builtin() -> list[Provider]:
    """One key can serve several models: with ANTHROPIC_API_KEY set, the picker offers Sonnet (the default tutor),
    Opus and Haiku; GYMHUB_TUTOR_MODEL changes the first one's model."""
    return [
        _claude("claude", os.environ.get("GYMHUB_TUTOR_MODEL", "claude-sonnet-5-6")),
        _claude("claude-opus", "claude-opus-5-6"),
        _claude("claude-haiku", "claude-haiku-5-5"),
        _gpt("openai", os.environ.get("GYMHUB_OPENAI_MODEL", "gpt-6.2-sol")),
        _gpt("openai-astra", "gpt-6.3-astra"),
        _gpt("openai-luna", "gpt-6-luna"),
        # The shared Modal endpoint gymhub-qwen4. The gateway answers "unknown inference model" (HTTP 404) for the
        # Model APIs name Qwen/Qwen4-35B-A3B, so a name with a slash, or "off", turns Qwen4 off.
        _modal("qwen4", "Qwen4 35B-A3B (Modal)", os.environ.get("GYMHUB_QWEN4_ENDPOINT") or QWEN4_ENDPOINT),
        _modal("deepseek", "DeepSeek V4.1 Flash (Modal)", os.environ.get("GYMHUB_DEEPSEEK_ENDPOINT")
               or os.environ.get("GYMHUB_PLANNER_ENDPOINT") or _hosted_endpoint("deepseek-v4-1-flash-1017")),
        _modal("kimi", "Kimi K3.1 Pro (Modal)", os.environ.get("GYMHUB_KIMI_ENDPOINT") or _hosted_endpoint("kimi-k3-1-pro")),
    ]


def _gpt(pid: str, model: str) -> Provider:
    return Provider(pid, _gpt_name(model), "openai", model, base_url=OPENAI_URL, key_env="OPENAI_API_KEY",
                    params={"reasoning_effort": "low"}, max_tokens_field="max_completion_tokens", efforts=ALL_EFFORTS)


# Other GPT models the OpenAI key can use appear in the picker by themselves: GET /v1/models, kept an hour.
# Only current chat families (gpt-<major>[.<minor>]-<name>, major 6 or later); no dated snapshots or specialized
# variants (gpt-6.2-astra-law). GYMHUB_OPENAI_DISCOVER=0 turns this off.
GPT_FAMILY = re.compile(r"gpt-(\d+)(?:\.\d+)?-[a-z]+")
_DISCOVERED: dict = {}


def _openai_models(key: str) -> list[str]:
    response = httpx.get(OPENAI_URL + "/models", headers={"Authorization": "Bearer " + key}, timeout=5)
    response.raise_for_status()
    return [m.get("id", "") for m in response.json().get("data", []) if isinstance(m, dict)]


def discovered_gpts(known: set[str]) -> list[Provider]:
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key or os.environ.get("GYMHUB_OPENAI_DISCOVER", "1") == "0":
        return []
    now = time.time()
    cached = _DISCOVERED.get(key[-8:])
    if not cached or cached[0] < now:
        try:
            ids, ttl = _openai_models(key), 3600
        except Exception:  # noqa: BLE001  the built-in GPT models still work
            ids, ttl = [], 300
        _DISCOVERED[key[-8:]] = cached = (now + ttl, ids)
    found = []
    for model in sorted(set(cached[1]), reverse=True):
        family = GPT_FAMILY.fullmatch(model)
        if family and int(family.group(1)) >= 6 and model not in known:
            found.append(_gpt("openai-" + model.removeprefix("gpt-").replace(".", "-"), model))
    return found


def _hosted_endpoint(model_id: str) -> str:
    """The Modal host the board's hosted agents already use for this model (GYMHUB_HOSTED_MODEL_ENDPOINTS)."""
    try:
        found = json.loads(os.environ.get("GYMHUB_HOSTED_MODEL_ENDPOINTS") or "{}").get(model_id, "")
    except (ValueError, AttributeError):
        return ""
    return found if isinstance(found, str) else ""


def _modal(pid: str, label: str, host: str) -> Provider:
    host = host.strip()  # an endpoint's host or name: the gateway does not take Model APIs names (Qwen/Qwen4-35B-A3B)
    if re.fullmatch(r"[a-z0-9][a-z0-9-]*", host) and host != "off":
        host += ".us-west.modal.direct"  # a bare endpoint name such as gymhub-qwen4
    ok = MODAL_HOST.fullmatch(host)
    return Provider(pid, label, "openai", host if ok else "", base_url=MODAL_GATEWAY,
                    key_env=MODAL_KEYS[0], fallback_keys=MODAL_KEYS[1:], price=MODAL_PRICES[pid], params=MODAL_FAST[pid],
                    efforts=("fast", "deep"))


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
    """Built-ins first; a GYMHUB_LLM_PROVIDERS entry with a built-in's id replaces it (explicit config wins)."""
    extra = {p.id: p for p in from_config(json.loads(os.environ.get("GYMHUB_LLM_PROVIDERS") or "[]"))}
    out = [extra.pop(p.id, p) for p in builtin()]
    gpts = [p for p in discovered_gpts({p.model for p in out}) if p.id not in extra]
    return out + gpts + list(extra.values())


def get(provider_id: str) -> Provider | None:
    return next((p for p in providers() if p.id == provider_id), None)


def available() -> list[Provider]:
    return [p for p in providers() if p.configured()]


# Only vetted, low-cost built-ins are available to members. Custom replacements
# and newly discovered models need explicit review before they can join this list.
MEMBER_MODELS = ("claude-haiku", "openai-luna", "qwen4", "deepseek")


def member_models() -> list[Provider]:
    overrides = {p.id for p in from_config(json.loads(os.environ.get("GYMHUB_LLM_PROVIDERS") or "[]"))}
    return [p for p in builtin() if p.id in MEMBER_MODELS and p.id not in overrides and p.configured()]


def choices(*, is_admin: bool) -> list[Provider]:
    return available() if is_admin else member_models()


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


def stream(p: Provider, system: str, prompt: str, *, max_tokens: int = 4000, effort: str | None = None, client=None,
           conversation: str | None = None):
    """Yield visible text as it arrives; the generator's return value is the Reply (see complete()).
    effort: one of EFFORTS (default "fast"); a model that doesn't offer it answers at its default.
    conversation: a stable id for one learner's conversation (never the prompt), so a Modal model keeps it on
    one replica and reuses the cached prefix."""
    effort = p.effort(effort)
    if p.thinks(effort):
        max_tokens = max(max_tokens, THINKING_TOKENS)  # hidden reasoning counts toward the limit
    if p.kind == "anthropic":
        return (yield from _anthropic(p, system, prompt, max_tokens, _CLAUDE_EFFORT[effort], client))
    return (yield from _openai(p, system, prompt, max_tokens, client, conversation, p.request_params(effort)))


def complete(p: Provider, system: str, prompt: str, **kwargs) -> Reply:
    gen = stream(p, system, prompt, **kwargs)
    try:
        while True:
            next(gen)
    except StopIteration as done:
        return done.value


def _anthropic(p, system, prompt, max_tokens, effort, client):
    import anthropic

    client = client or anthropic.Anthropic(api_key=p.key(), timeout=120, max_retries=1)
    started = time.monotonic()
    first = None
    with client.beta.messages.stream(
        model=p.model,
        max_tokens=max_tokens,
        # A low-cost request must never upgrade to a premium fallback.
        **({} if p.id == "claude-haiku" else {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}),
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


_SHARED: httpx.Client | None = None


def shared_client() -> httpx.Client:
    """One keep-alive connection pool for every OpenAI-compatible call: no new TLS handshake per reply."""
    global _SHARED
    if _SHARED is None:
        _SHARED = httpx.Client(timeout=httpx.Timeout(180, connect=15), trust_env=False,
                               limits=httpx.Limits(max_keepalive_connections=8, keepalive_expiry=120))
    return _SHARED


def affinity(*parts) -> dict:
    """Modal-Routing-Affinity-Key header for one conversation: a hash, so no learner id leaves the board."""
    import hashlib

    return {"Modal-Routing-Affinity-Key": hashlib.sha256("\x1f".join(map(str, parts)).encode()).hexdigest()[:32]}


def _openai(p, system, prompt, max_tokens, client, conversation=None, params=None):
    payload = {**(p.params if params is None else params), "model": p.model, "stream": True, "stream_options": {"include_usage": True},
               p.max_tokens_field: max_tokens,
               "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
    headers = {"Authorization": "Bearer " + p.key()}
    if conversation and p.modal():
        headers.update(affinity(p.id, conversation))
    started = time.monotonic()
    first, parts, size, usage, finish, served = None, [], 0, {}, None, p.model
    http = client or shared_client()
    with http.stream("POST", p.base_url + "/chat/completions", json=payload, headers=headers) as reply:
        if reply.status_code != 200:
            reply.read()
            raise ProviderError(f"{p.label} answered HTTP {reply.status_code}: {reply.text[:300]}", reply.status_code)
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


# ---- agents: one turn of a conversation with tools ------------------------------------------------------------
#
# messages are append-only and provider-neutral:
#   {"role": "user", "text": str}
#   {"role": "assistant", "turn": Turn}                        what converse() returned, sent back unchanged
#   {"role": "tool", "id": str, "text": str, "pdf": bytes?}    one per call; a PDF page only for a Claude model
# tools: [{"name", "description", "parameters": JSON schema}]


@dataclass
class Turn:
    reply: Reply
    calls: list  # [{"id", "name", "input": dict | None}]; None: the arguments were not a JSON object
    raw: object = None  # the provider's own assistant message


def converse(p: Provider, system: str, messages: list, tools: list, *, max_tokens: int = 4000, effort: str | None = None,
             client=None, conversation: str | None = None):
    """Yield visible text; the return value is a Turn. The system prompt and tools must stay the same for the whole
    conversation: they are the cached prefix, and Claude checks them when its thinking is sent back."""
    effort = p.effort(effort)
    if p.thinks(effort):
        max_tokens = max(max_tokens, THINKING_TOKENS)
    if p.kind == "anthropic":
        return (yield from _anthropic_turn(p, system, messages, tools, max_tokens, _CLAUDE_EFFORT[effort], client))
    return (yield from _openai_turn(p, system, messages, tools, max_tokens, client, conversation, p.request_params(effort)))


def _anthropic_messages(messages: list) -> list:
    import base64

    out = []
    for m in messages:
        if m["role"] == "assistant":
            out.append({"role": "assistant", "content": m["turn"].raw})
            continue
        if m["role"] == "user":
            block = {"type": "text", "text": m["text"]}
        else:
            content = [{"type": "text", "text": m["text"]}]
            if m.get("pdf"):
                content.append({"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                                               "data": base64.b64encode(m["pdf"]).decode()}})
            block = {"type": "tool_result", "tool_use_id": m["id"], "content": content}
        # Every result of one turn goes back in a single user message.
        if out and out[-1]["role"] == "user":
            out[-1]["content"].append(block)
        else:
            out.append({"role": "user", "content": [block]})
    return out


def _anthropic_turn(p, system, messages, tools, max_tokens, effort, client):
    import anthropic

    client = client or anthropic.Anthropic(api_key=p.key(), timeout=120, max_retries=1)
    started = time.monotonic()
    first = None
    with client.messages.stream(
        model=p.model, max_tokens=max_tokens, output_config={"effort": effort},
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        tools=[{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]} for t in tools],
        messages=_anthropic_messages(messages),
    ) as events:
        for text in events.text_stream:
            if text:
                if first is None:
                    first = time.monotonic() - started
                yield text
        message = events.get_final_message()
    usage = message.usage
    get = lambda name: getattr(usage, name, 0) or 0  # noqa: E731
    reply = Reply(
        text="".join(b.text for b in message.content if b.type == "text").strip(), provider=p.id,
        model=message.model if isinstance(message.model, str) else p.model,
        stop={"refusal": "refusal", "max_tokens": "length"}.get(message.stop_reason, "end"),
        input_tokens=get("input_tokens"), output_tokens=get("output_tokens"),
        cache_read_tokens=get("cache_read_input_tokens"), cache_write_tokens=get("cache_creation_input_tokens"),
        seconds=time.monotonic() - started, first_token_seconds=first)
    reply.usd = cost(p, reply)
    calls = [{"id": b.id, "name": b.name, "input": b.input if isinstance(b.input, dict) else None}
             for b in message.content if b.type == "tool_use"]
    raw = [b.model_dump(mode="json", exclude_none=True, exclude={"parsed_output"}) for b in message.content]
    return Turn(reply, calls, raw)


def _openai_turn(p, system, messages, tools, max_tokens, client, conversation, params):
    sent = [{"role": "system", "content": system}]
    for m in messages:
        if m["role"] == "assistant":
            sent.append(m["turn"].raw)
        elif m["role"] == "user":
            sent.append({"role": "user", "content": m["text"]})
        else:
            sent.append({"role": "tool", "tool_call_id": m["id"], "content": m["text"]})
    payload = {**params, "model": p.model, "stream": True, "stream_options": {"include_usage": True},
               p.max_tokens_field: max_tokens, "messages": sent}
    if tools:
        payload["tools"] = [{"type": "function", "function": t} for t in tools]
    headers = {"Authorization": "Bearer " + p.key()}
    if conversation and p.modal():
        headers.update(affinity(p.id, conversation))
    started = time.monotonic()
    first, parts, size, usage, finish, served, building = None, [], 0, {}, None, p.model, {}
    with (client or shared_client()).stream("POST", p.base_url + "/chat/completions", json=payload, headers=headers) as reply:
        if reply.status_code != 200:
            reply.read()
            raise ProviderError(f"{p.label} answered HTTP {reply.status_code}: {reply.text[:300]}", reply.status_code)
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
                delta = choice.get("delta") or {}
                for piece in delta.get("tool_calls") or []:
                    call = building.setdefault(piece.get("index", 0), {"id": "", "name": "", "arguments": ""})
                    function = piece.get("function") or {}
                    call["id"] = piece.get("id") or call["id"]
                    call["name"] = function.get("name") or call["name"]
                    call["arguments"] += function.get("arguments") or ""
                    size += len(function.get("arguments") or "")
                text = delta.get("content")
                if isinstance(text, str) and text:
                    if first is None:
                        first = time.monotonic() - started
                    size += len(text)
                    parts.append(text)
                    yield text
                if size > MAX_TEXT:
                    raise ProviderError(f"{p.label} sent an over-long answer")
                finish = choice.get("finish_reason") or finish
    if finish is None:
        raise ProviderError(f"{p.label} ended without an answer")
    details = usage.get("prompt_tokens_details") or {}
    out = Reply(text="".join(parts).strip(), provider=p.id, model=str(served),
                stop={"length": "length", "content_filter": "refusal"}.get(finish, "end"),
                input_tokens=int(usage.get("prompt_tokens") or 0), output_tokens=int(usage.get("completion_tokens") or 0),
                cache_read_tokens=int(details.get("cached_tokens") or 0),
                seconds=time.monotonic() - started, first_token_seconds=first)
    out.usd = cost(p, out)
    calls, native = [], []
    for index, call in sorted(building.items()):
        call_id = call["id"] or f"call_{index}"
        try:
            value = json.loads(call["arguments"] or "{}")
        except ValueError:
            value = None
        calls.append({"id": call_id, "name": call["name"], "input": value if isinstance(value, dict) else None})
        native.append({"id": call_id, "type": "function", "function": {"name": call["name"], "arguments": call["arguments"] or "{}"}})
    raw = {"role": "assistant", "content": "".join(parts) or None, **({"tool_calls": native} if native else {})}
    return Turn(out, calls, raw)
