"""Models an agent can think with. Each keeps its own conversation in its provider's format and has
three calls: `begin(system, tools, task)`, `next() -> Reply`, `results([...])`.

    ClaudeModel("claude-opus-5-6")     Anthropic's Messages API (pip install anthropic; ANTHROPIC_API_KEY or `ant auth login`)
    OpenAIModel("gpt-5.5")             any Chat Completions API: OpenAI, OpenRouter, vLLM, Ollama, ...
                                         (pip install openai; OPENAI_API_KEY, base_url= or OPENAI_BASE_URL)
    ScriptedModel(policy)              no model at all: a fixed policy (gymhub_agent.scripted), for tests

Keys are read by the provider's own SDK from your environment. GymHub never sees them.
Write your own by subclassing Model: that is the place to make a better agent.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class Call:
    id: str
    name: str
    args: dict


@dataclass
class Reply:
    text: str = ""
    calls: list[Call] = field(default_factory=list)
    stop: str = ""  # why the model stopped, in its provider's words
    usage: dict = field(default_factory=dict)


@dataclass
class Result:
    call: Call
    text: str
    failed: bool = False


class Model:
    name = "model"

    def begin(self, system: str, tools: list[dict], task: str) -> None:
        raise NotImplementedError

    def next(self) -> Reply:
        raise NotImplementedError

    def results(self, results: list[Result]) -> None:
        raise NotImplementedError


# ---- Claude -----------------------------------------------------------------------------------------

FALLBACK_MODELS = ("claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-6", "claude-opus-5-5", "claude-opus-5",
                   "claude-sonnet-5-6", "claude-sonnet-5-5")


class ClaudeModel(Model):
    """Claude through the official `anthropic` SDK, with adaptive thinking (the model's default) and
    server-side refusal fallbacks on the models that take them."""

    def __init__(self, model: str = "claude-opus-5-6", effort: str = "medium", max_tokens: int = 16000, client=None):
        self.name, self.effort, self.max_tokens = model, effort, max_tokens
        if client is None:
            import anthropic  # pip install anthropic

            client = anthropic.Anthropic()  # ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN or an `ant auth login` profile
        self.client = client
        self.messages: list = []

    def begin(self, system, tools, task):
        self.system = system
        self.tools = [{"name": t["name"], "description": t.get("description", ""), "input_schema": t["inputSchema"]} for t in tools]
        self.messages = [{"role": "user", "content": task}]

    def next(self) -> Reply:
        extra = {}
        if self.name in FALLBACK_MODELS:  # on a refusal, the API re-runs the request on a fallback model
            extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        response = self.client.beta.messages.create(
            model=self.name, max_tokens=self.max_tokens, system=self.system, tools=self.tools, messages=self.messages,
            output_config={"effort": self.effort}, cache_control={"type": "ephemeral"}, **extra)
        self.messages.append({"role": "assistant", "content": response.content})  # whole content: thinking blocks go back unchanged
        reply = Reply(stop=str(response.stop_reason), usage={"input": response.usage.input_tokens, "output": response.usage.output_tokens})
        for block in response.content:
            if block.type == "text":
                reply.text += block.text
            elif block.type == "tool_use":
                reply.calls.append(Call(block.id, block.name, dict(block.input or {})))
        if response.stop_reason == "refusal":
            reply.calls = []
        return reply

    def results(self, results):
        self.messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": r.call.id, "content": r.text or "(empty)", "is_error": r.failed} for r in results]})


# ---- OpenAI-compatible --------------------------------------------------------------------------------


class OpenAIModel(Model):
    """Any model behind a Chat Completions API, through the official `openai` SDK."""

    def __init__(self, model: str, base_url: str | None = None, max_tokens: int = 16000, client=None):
        self.name, self.max_tokens = model, max_tokens
        if client is None:
            import openai  # pip install openai

            client = openai.OpenAI(base_url=base_url) if base_url else openai.OpenAI()
        self.client = client
        self.messages: list = []

    def begin(self, system, tools, task):
        self.tools = [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
                                                        "parameters": t["inputSchema"]}} for t in tools]
        self.messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]

    def next(self) -> Reply:
        response = self.client.chat.completions.create(model=self.name, messages=self.messages, tools=self.tools,
                                                       max_completion_tokens=self.max_tokens)
        choice = response.choices[0]
        message = choice.message
        calls = [Call(c.id, c.function.name, json.loads(c.function.arguments or "{}")) for c in message.tool_calls or []]
        self.messages.append({"role": "assistant", "content": message.content or "",
                              **({"tool_calls": [{"id": c.id, "type": "function", "function": {"name": c.name, "arguments": json.dumps(c.args)}}
                                                 for c in calls]} if calls else {})})
        usage = getattr(response, "usage", None)
        return Reply(text=message.content or "", calls=calls, stop=str(choice.finish_reason),
                     usage={"input": getattr(usage, "prompt_tokens", 0), "output": getattr(usage, "completion_tokens", 0)} if usage else {})

    def results(self, results):
        for r in results:
            self.messages.append({"role": "tool", "tool_call_id": r.call.id, "content": ("ERROR: " if r.failed else "") + (r.text or "(empty)")})


# ---- scripted -----------------------------------------------------------------------------------------


class ScriptedModel(Model):
    """A fixed policy in place of a model (gymhub_agent.scripted.Policy): checks the plumbing for free."""

    def __init__(self, policy):
        self.policy, self.name = policy, "scripted"
        self.history: list[dict] = []
        self._n = 0

    def begin(self, system, tools, task):
        self.history = []

    def next(self) -> Reply:
        kind, name, args = self.policy.next(self.history)
        if kind == "text":
            return Reply(text=name, stop="end_turn")
        self._n += 1
        return Reply(calls=[Call(f"call_{self._n}", name, args)], stop="tool_use")

    def results(self, results):
        for r in results:
            self.history.append({"name": r.call.name.split("__")[-1], "args": r.call.args, "text": r.text, "error": r.failed})


def from_spec(spec: str, policy=None) -> Model:
    """"claude:claude-opus-5-6", "openai:gpt-6.2-sol", "openai:llama3.3@http://localhost:11434/v1", "scripted"."""
    provider, _, rest = spec.partition(":")
    if provider == "scripted":
        if policy is None:
            raise ValueError("a scripted model needs a policy")
        return ScriptedModel(policy)
    if provider in ("claude", "anthropic"):
        return ClaudeModel(rest or "claude-opus-5-6")
    if provider == "openai":
        model, _, base = rest.partition("@")
        return OpenAIModel(model, base or None)
    raise ValueError(f"unknown model {spec!r}: use claude:<model>, openai:<model>[@base_url] or scripted")
