"""The reading partner's API: an agent that has read the whole paper (gymhub/paperagent.py) for signed-in readers.

    GET  /api/papers/agent/{version}   title, authors, whether an agent is set up, and the saved evidence check
    POST /api/papers/agent             one task (plan, teach, check, ask, audit), streamed as one JSON event a line

    paper_evidence/{version}   audit (JSON text), at, model: one evidence check per paper version, shared by all readers.
                               It never contains anything a reader wrote.

The server keeps no reading session: the page sends the goal, the background and the last few turns each time, and stores
them in the reader's browser. Costs go to the board's monthly AI cap and, for a member, their own monthly AI budget
(gymhub/tutor.py). GYMHUB_PAPER_AGENT_MODEL picks the model (a provider id from gymhub/llm.py); members always get one of
the low-cost models.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.background import BackgroundTask

from gymhub import llm, paperagent, paperpaths, tutor
from gymhub.board import papers, planner
from gymhub.board.auth import User, current_user

router = APIRouter()
log = logging.getLogger("gymhub.board")

EVIDENCE = "paper_evidence"
REQUESTS_PER_DAY = int(os.environ.get("GYMHUB_PAPER_AGENT_PER_DAY", "80"))  # for a member; admins have no daily limit
AUDITS_PER_DAY = 3
RUN_USD = {"audit": 3.0}  # one request stops before another model call past this
DEFAULT_RUN_USD = 1.0
ADMIN_MODELS = ("claude", "openai", "claude-haiku", "openai-luna", "deepseek", "qwen4")
MEMBER_MODELS = ("claude-haiku", "openai-luna", "deepseek", "qwen4")  # Claude first: it sees figures
BUSY = planner._Gate(int(os.environ.get("GYMHUB_AI_CONCURRENCY") or 4))
Text = Field(default="", max_length=4000)


class Passage(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    quote: str = Field(min_length=1, max_length=4000)
    page: int | None = Field(default=None, ge=1, le=5000)


class Stop(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=140)
    page: int = Field(ge=1, le=5000)
    quote: str = Field(min_length=1, max_length=400)
    question: str = Field(min_length=1, max_length=500)


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=2000)
    answer: str = Field(min_length=1, max_length=6000)


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    arxiv: str = Field(max_length=20)
    task: str = Field(pattern="^(plan|teach|check|ask|audit)$")
    goal: str = Field(default="learn", pattern="^(decide|build|review|learn)$")
    background: str = Field(default="", max_length=1000)
    gaps: list[str] = Field(default_factory=list, max_length=8)
    question: str = Field(default="", max_length=2000)
    answer: str = Text
    selection: Passage | None = None
    stop: Stop | None = None
    earlier: list[str] = Field(default_factory=list, max_length=6)
    history: list[Turn] = Field(default_factory=list, max_length=4)
    again: bool = False  # an admin's "check again"


def model_for(user: User):
    """The agent's model for this reader, or None. Members only ever get a low-cost one."""
    allowed = {p.id: p for p in llm.choices(is_admin=user.is_admin)}
    wanted = os.environ.get("GYMHUB_PAPER_AGENT_MODEL", "")
    order = (wanted, *(ADMIN_MODELS if user.is_admin else MEMBER_MODELS))
    return next((allowed[pid] for pid in order if pid in allowed), None)


def _version(value: str) -> str:
    if not paperagent.VERSION.fullmatch(value):
        raise HTTPException(400, "Give one arXiv id, such as 2205.14135")
    return value


def _hidden(store, arxiv: str) -> bool:
    found = papers._by_arxiv(store, arxiv)
    return bool(found and found[1].get("status") == "hidden")


def _evidence(store, version: str) -> dict | None:
    doc = store.get(EVIDENCE, version)
    try:
        return json.loads(doc["audit"]) if doc else None
    except (KeyError, ValueError):
        return None


@router.get("/api/papers/agent/{version}")
async def paper_info(version: str, user: User = Depends(current_user)):
    store, arxiv = papers._store(), _version(version).split("v")[0]

    def read():
        known = papers._available(store, arxiv)
        path = papers._path(known[1]) if known and known[1].get("path") else None
        info = {"path": known[0] if known and known[1].get("status") in ("published", "fresh") else None}
        if path:
            info |= {"title": path.get("title"), "full": path.get("full"), "authors": path.get("authors")}
        elif arxiv == "2205.14135":
            info |= {"title": "FlashAttention", "full": "FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness",
                     "authors": "Tri Dao, Daniel Y. Fu et al."}
        else:
            try:
                paper = paperagent.load(version).paper
            except LookupError as error:
                raise HTTPException(404, str(error)) from None
            except Exception as error:  # noqa: BLE001 - arXiv down, PDF too big, no text
                log.warning("Reading partner could not open %s: %r", version, error)
                raise HTTPException(502, _unreadable(error)) from None
            info |= {"title": paper.title, "full": paper.title, "authors": paperpaths._authors(paper.authors)}
        provider = model_for(user)
        return {**info, "arxiv": version, "model": provider.label if provider else None, "evidence": _evidence(store, version)}

    return await run_in_threadpool(read)


def _unreadable(error) -> str:
    if isinstance(error, ValueError):
        return f"This paper cannot be read: {error}."
    return "arXiv did not answer. Try again in a minute."


def _allow(store, user: User, body: Task):
    provider = model_for(user)
    if provider is None:
        raise HTTPException(503, "No model is set up for reading papers on this board.")
    if not user.is_admin and (store.get("study_chat_access", user.uid) or {}).get("study_chat") is False:
        raise HTTPException(403, "The assistant is off for this account.")
    try:
        tutor.check_budget(store, user.uid, user.is_admin)
    except tutor.BudgetExceeded as error:
        raise HTTPException(429, str(error)) from None
    return provider


def _need(body: Task):
    if body.task in ("teach", "check") and body.stop is None:
        raise HTTPException(400, "Which part of the plan?")
    if body.task == "ask" and not body.question or body.task == "check" and not body.answer:
        raise HTTPException(400, "Write something first.")


@router.post("/api/papers/agent")
def work(body: Task, user: User = Depends(current_user)):
    store = papers._store()
    version = _version(body.arxiv)
    _need(body)
    if body.task == "audit" and not (body.again and user.is_admin):
        saved = _evidence(store, version)
        if saved:
            return StreamingResponse(iter([json.dumps({"done": True, "audit": saved}) + "\n"]), media_type="application/x-ndjson")
    provider = _allow(store, user, body)
    if _hidden(store, version.split("v")[0]):
        raise HTTPException(409, "This paper is not available on GymHub.")
    if not BUSY.enter(user.uid):
        raise HTTPException(429, "The agent is still working on your last request. Wait for it to finish.")
    try:
        if not user.is_admin:
            planner._count_today(store, f"paper-agent-today-{user.uid}", REQUESTS_PER_DAY, "paper questions")
            if body.task == "audit":
                planner._count_today(store, f"paper-audit-today-{user.uid}", AUDITS_PER_DAY, "evidence checks")
    except BaseException:
        BUSY.leave(user.uid)
        raise
    released = []

    def release():
        if not released:
            released.append(True)
            BUSY.leave(user.uid)

    return StreamingResponse(_events(store, user, provider, version, body, release), media_type="application/x-ndjson",
                             headers={"X-Accel-Buffering": "no"}, background=BackgroundTask(release))


def _events(store, user, provider, version, body, release):
    replies: list[llm.Reply] = []
    started = time.monotonic()
    line = lambda event: json.dumps(event, ensure_ascii=False) + "\n"  # noqa: E731
    try:
        yield line({"step": {"agent": "Reader", "kind": "read", "label": "Opening the paper"}})
        try:
            source = paperagent.load(version)
        except Exception as error:  # noqa: BLE001
            log.warning("Reading partner could not open %s: %r", version, error)
            raise paperagent.AgentError(str(error) if isinstance(error, LookupError) else _unreadable(error)) from None
        yield line({"step": {"agent": "Reader", "kind": "read", "label": f"Read all {len(source.paper.pages)} pages"}})
        client = tutor._client() if provider.kind == "anthropic" else None
        limit = RUN_USD.get(body.task, DEFAULT_RUN_USD)

        def make_run(agent="Reader"):
            def ask_model(system, messages, tools):
                if sum(r.usd for r in replies) >= limit:
                    raise paperagent.AgentError("This took more work than one question allows. Ask something narrower.")
                turn = yield from llm.converse(provider, system, messages, tools, max_tokens=6000, client=client,
                                               effort="balanced" if "balanced" in provider.efforts else None,
                                               conversation=f"paper:{user.uid}:{version}:{agent}")
                replies.append(turn.reply)
                return turn

            return paperagent.Run(source, ask_model, agent, can_see=provider.kind == "anthropic")

        for event in _task(body, make_run):
            if event.get("done"):
                if "audit" in event:
                    event["audit"]["model"] = provider.label
                    store.set(EVIDENCE, version, {"audit": json.dumps(event["audit"], ensure_ascii=False), "at": event["audit"]["at"],
                                                  "model": provider.model})
                event["model"] = {"label": provider.label, "seconds": round(time.monotonic() - started, 1)}
            yield line(event)
    except paperagent.AgentError as error:
        yield line({"error": str(error)})
    except (llm.ProviderError, httpx.HTTPError, OSError) as error:
        log.warning("Reading partner on %s failed: %r", provider.id, error)
        yield line({"error": f"{provider.label} did not finish. Try again in a moment."})
    except Exception as error:  # noqa: BLE001 - a provider SDK's own errors; never forward them
        log.warning("Reading partner on %s failed: %r", provider.id, error, exc_info=True)
        yield line({"error": "The agent stopped before finishing. Try again."})
    finally:
        try:
            if replies:
                _charge(store, user, replies, body.task, version, time.monotonic() - started)
        finally:
            release()


def _task(body: Task, make_run):
    reader = {"goal": body.goal, "background": body.background, "gaps": [re.sub(r"\s+", " ", g)[:80] for g in body.gaps]}
    stop = body.stop.model_dump() if body.stop else None
    if body.task == "audit":
        return paperagent.audit(make_run)
    run = make_run()
    if body.task == "plan":
        return paperagent.plan(run, reader)
    if body.task == "teach":
        return paperagent.teach(run, reader, stop, [title[:140] for title in body.earlier])
    if body.task == "check":
        return paperagent.check(run, reader, stop, body.answer, body.question or stop["question"])
    return paperagent.ask(run, reader, body.question, selection=body.selection.model_dump() if body.selection else None,
                          history=[turn.model_dump() for turn in body.history], stop=stop["title"] if stop else "")


def _charge(store, user, replies, task, version, seconds):
    total = llm.Reply(text="", provider=replies[0].provider, model=replies[-1].model, usd=sum(r.usd for r in replies),
                      input_tokens=sum(r.input_tokens for r in replies), output_tokens=sum(r.output_tokens for r in replies))
    log.info("Reading partner %s on %s: %s, %s model calls, %.1fs, %s in / %s out tokens, $%.4f", task, version, total.model,
             len(replies), seconds, total.input_tokens, total.output_tokens, total.usd)
    if user.is_admin:
        tutor.charge_board(store, total.usd)
    else:
        tutor.charge(store, user.uid, total)
