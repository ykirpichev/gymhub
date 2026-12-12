"""Optional live benchmark using the board owner's configured study provider."""

import json
import time
from contextlib import ExitStack
from typing import Literal

import httpx
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.background import BackgroundTask

from gymhub import agent_bench as bench
from gymhub.board import planner


class Run(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    task: Literal["flash", "scale", "canary", "beacon"]
    seed: int = Field(ge=1, le=999999)
    guidance: str = Field(default="", max_length=500)
    confirm_paid: Literal[True]


def run(request, body, store, user):
    episode = bench.Episode(body.task, body.seed, body.guidance)
    with ExitStack() as stack:
        config = stack.enter_context(planner.connection(request, store, user))
        headers = {"Authorization": "Bearer " + planner.token(config)}
        resources = stack.pop_all()

    async def stream():
        started = time.monotonic()
        tokens = 0
        try:
            async with httpx.AsyncClient(trust_env=False, timeout=httpx.Timeout(75, connect=10)) as client:
                while not episode.done:
                    if await request.is_disconnected():
                        return
                    if time.monotonic() - started > 240:
                        raise TimeoutError
                    payload = {"model": config["endpoint"], "messages": episode.messages(),
                               "max_tokens": bench.MAX_OUTPUT, "temperature": 0}
                    reply = await client.post(planner.UPSTREAM, json=payload, headers=headers)
                    reply.raise_for_status()
                    output, count = bench.parse_completion(reply.json())
                    tokens = tokens + count if tokens is not None and isinstance(count, int) else None
                    yield json.dumps({"step": episode.step(output)}) + "\n"
                result = episode.report(planner.MODEL, time.monotonic() - started, tokens)
                yield json.dumps({"result": result}) + "\n"
        except (ValueError, TypeError, AttributeError, KeyError, IndexError, OSError, httpx.HTTPError):
            yield json.dumps({"error": "The provider stopped responding. This trial is incomplete."}) + "\n"
        finally:
            resources.close()

    return StreamingResponse(stream(), media_type="application/x-ndjson", background=BackgroundTask(resources.close),
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
