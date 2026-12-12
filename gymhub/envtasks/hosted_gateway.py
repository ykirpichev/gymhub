"""Fixed Modal Chat Completions proxy. No retries, redirects, or client-selected upstreams.

Every accepted request reserves the entire model context at uncached rates plus bounded output.
This intentionally trades utilization for a hard bound without relying on a guessed tokenizer.
Interrupted responses keep their reservation; no provider exception text or headers reach clients.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import time

from fastapi.responses import JSONResponse, StreamingResponse
from starlette.concurrency import run_in_threadpool

from gymhub.envtasks import hosted_runs as runs

UPSTREAM = "https://inference.us-west.modal.direct/v1/chat/completions"
MAX_BODY = 512 * 1024
MAX_RESPONSE = 8 * 1024 * 1024
MAX_FRAME = 1024 * 1024


def prepare(run: dict, body: dict) -> dict:
    allowed = {"model", "messages", "tools", "tool_choice", "parallel_tool_calls", "temperature", "top_p",
               "max_tokens", "max_completion_tokens", "stream", "stream_options", "stop", "presence_penalty",
               "frequency_penalty", "seed", "reasoning_effort"}
    if not isinstance(body, dict) or set(body) - allowed or body.get("model") != run["model"]:
        raise runs.Error(400, "Use this run's model and supported Chat Completions fields")
    try:
        if len(runs.canonical(body).encode()) > MAX_BODY:
            raise runs.Error(413, "Inference request is too large")
    except (ValueError, TypeError):
        raise runs.Error(400, "Inference request must contain finite JSON values") from None
    messages = body.get("messages")
    if not isinstance(messages, list) or not messages or len(messages) > 512:
        raise runs.Error(400, "Supply 1–512 messages")
    for message in messages:
        if (not isinstance(message, dict) or message.get("role") not in {"system", "user", "assistant", "tool"}
                or set(message) - {"role", "content", "tool_calls", "tool_call_id", "name", "reasoning_content"}
                or (message.get("content") is not None and not isinstance(message["content"], str))):
            raise runs.Error(400, "Hosted v1 accepts text and function-tool messages only")
    if "tools" in body and (not isinstance(body["tools"], list) or len(body["tools"]) > 64
                            or any(not isinstance(t, dict) or set(t) != {"type", "function"}
                                   or t["type"] != "function" or not isinstance(t["function"], dict)
                                   for t in body["tools"])):
        raise runs.Error(400, "Only function tools are supported")
    if "max_tokens" in body and "max_completion_tokens" in body:
        raise runs.Error(400, "Supply only one output token limit")
    maximum = body.get("max_completion_tokens", body.get("max_tokens", run["output_tokens"]))
    if type(maximum) is not int or not 1 <= maximum <= run["output_tokens"]:
        raise runs.Error(400, "Output limit is outside this run's bounds")
    if type(body.get("stream", False)) is not bool:
        raise runs.Error(400, "stream must be boolean")
    # Construct the upstream body; caller headers, URLs, n, and modalities cannot pass through.
    out = {k: v for k, v in body.items() if k not in ("max_tokens", "max_completion_tokens", "stream_options")}
    out.update(model=run["endpoint"], max_tokens=maximum)
    if out.get("stream"):
        out["stream_options"] = {"include_usage": True}
    return out


def client():
    import httpx

    return httpx.AsyncClient(timeout=httpx.Timeout(180, connect=10), follow_redirects=False, trust_env=False)


async def guarded(awaitable, check):
    """Revocation interrupts even a provider stalled before headers or between chunks."""
    task = asyncio.ensure_future(awaitable)
    try:
        while not task.done():
            await asyncio.wait({task}, timeout=1)
            await run_in_threadpool(check)
        return await task
    finally:
        if not task.done():
            task.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await task


async def lines(reply, check):
    """Bound raw bytes before line decoding; a provider cannot grow an unterminated line forever."""
    iterator = reply.aiter_bytes().__aiter__()
    buffer, total = bytearray(), 0
    while True:
        try:
            chunk = await guarded(anext(iterator), check)
        except StopAsyncIteration:
            if buffer:
                yield buffer.rstrip(b"\r").decode("utf-8")
            return
        total += len(chunk)
        if total > MAX_RESPONSE:
            raise runs.Error(502, "Model response exceeds the gateway limit")
        buffer.extend(chunk)
        while b"\n" in buffer:
            line, _, rest = buffer.partition(b"\n")
            if len(line) > MAX_FRAME:
                raise runs.Error(502, "Model frame exceeds the gateway limit")
            buffer = bytearray(rest)
            yield line.rstrip(b"\r").decode("utf-8")
        if len(buffer) > MAX_FRAME:
            raise runs.Error(502, "Model frame exceeds the gateway limit")


async def response(store, sid: str, rid: str, token: str, body: dict):
    def check():
        return runs.authenticate(store, token, "inference", sid, rid)
    # A fast stream can contain hundreds of chunks per second. Check authority on a clock
    # instead of spending the board's Firestore allowance once per generated token.
    checked_at = 0.0
    def check_stream():
        nonlocal checked_at
        if time.monotonic() - checked_at >= 1:
            check()
            checked_at = time.monotonic()
    run = await run_in_threadpool(check)
    upstream = prepare(run, body)
    fingerprint = runs.digest(runs.canonical(upstream))
    request_id = await run_in_threadpool(runs.reserve, store, sid, rid, fingerprint, upstream["max_tokens"])
    connection = client()
    reply = None
    try:
        await run_in_threadpool(check)  # stop racing reservation cannot start a fresh request
        request = connection.build_request("POST", UPSTREAM, json=upstream,
                                           headers={"Authorization": "Bearer " + os.environ["GYMHUB_MODAL_PROXY_TOKEN"],
                                                    "Modal-Routing-Affinity-Key": rid})
        reply = await guarded(connection.send(request, stream=True), check)
        if reply.status_code != 200:
            raise runs.Error(502, "The model provider rejected the request; usage needs reconciliation")
    except BaseException:
        runs.settle(store, sid, request_id, None)
        if reply is not None:
            await reply.aclose()
        await connection.aclose()
        raise

    if upstream.get("stream"):
        async def stream():
            usage, complete, total, frame_size = None, False, 0, 0
            data = []
            try:
                iterator = lines(reply, check_stream).__aiter__()
                while True:
                    try:
                        line = await anext(iterator)
                    except StopAsyncIteration:
                        break
                    total += len(line.encode())
                    frame_size += len(line.encode())
                    if total > MAX_RESPONSE or frame_size > MAX_FRAME:
                        raise runs.Error(502, "Model response exceeds the gateway limit")
                    if line.startswith("data:"):
                        data.append(line[5:].lstrip())
                    if line or not data:
                        continue
                    payload, data, frame_size = "\n".join(data), [], 0
                    if payload == "[DONE]":
                        complete = True
                        break
                    value = json.loads(payload)
                    if not isinstance(value, dict) or "error" in value:
                        raise runs.Error(502, "The provider stream failed")
                    if value.get("usage") is not None:
                        if usage is not None and usage != value["usage"]:
                            raise runs.Error(502, "The provider returned conflicting usage")
                        usage = value["usage"]
                    if "model" in value:
                        value["model"] = run["model"]
                    yield "data: " + json.dumps(value) + "\n\n"
                if not complete or runs.usage_counts(usage) is None:
                    raise runs.Error(502, "The provider stream ended without final usage")
            except asyncio.CancelledError:
                raise
            except Exception:
                complete = False
                yield 'data: {"error":{"message":"Inference interrupted; reserved usage is retained","type":"gateway_error"}}\n\n'
            finally:
                # Synchronous durable settlement survives client-disconnect cancellation.
                runs.settle(store, sid, request_id, usage if complete else None)
                await reply.aclose()
                await connection.aclose()
            yield "data: [DONE]\n\n"
        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})

    usage = None
    try:
        content = bytearray()
        iterator = reply.aiter_bytes().__aiter__()
        while True:
            try:
                content.extend(await guarded(anext(iterator), check))
            except StopAsyncIteration:
                break
            if len(content) > MAX_RESPONSE:
                raise runs.Error(502, "Model response exceeds the gateway limit")
        value = json.loads(content)
        if not isinstance(value, dict) or "error" in value or runs.usage_counts(value.get("usage")) is None:
            raise runs.Error(502, "Model response is missing usage")
        usage = value["usage"]
        value["model"] = run["model"]
        return JSONResponse(value, headers={"Cache-Control": "no-store"})
    finally:
        runs.settle(store, sid, request_id, usage)
        await reply.aclose()
        await connection.aclose()
