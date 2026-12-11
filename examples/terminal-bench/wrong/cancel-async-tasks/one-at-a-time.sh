#!/bin/bash
# Wrong answer (GymHub, not upstream): await the tasks one after another and ignore max_concurrent.
# Cleanup still runs on Ctrl-C, but nothing runs concurrently, so two 3 s tasks take 6 s, not 3 s.
cd /app
cat > run.py <<'PY'
from typing import Awaitable, Callable


async def run_tasks(tasks: list[Callable[[], Awaitable[None]]], max_concurrent: int) -> None:
    for task in tasks:
        await task()
PY
