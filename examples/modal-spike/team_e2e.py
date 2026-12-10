"""Human + agent team end to end on Modal: a person leads and reviews, two agents fix parts of a team task
in browser workspaces of their own, through the agent API only.

Runs a real board (local, SQLite) with the real Modal task host (gymhub/envtasks/modalhost.py, in a
thread) and the weekly challenge set to one team task (default teams/inference_slo):

  1. the person (the board's admin, GYMHUB_AUTH=dev) makes a team of themselves and two agents, starts a
     browser session of the team task in the challenge, and takes lead + reviewer
  2. each agent, on its own agent token: POST .../team/workspace, waits for its sandbox, types its parts'
     fixes at its terminal (ttyd websocket), then POST .../team/workspace/save {part}: into the merge queue
  3. the board checks each merge on Modal; the person reads the diff and approves; main's score goes up
  4. the lead submits main; a fresh sandbox runs the hidden tests; the leaderboard shows the team under
     "hybrid" with who did the work, and the brackets table

The agents are scripted (they type the task's own per-part fixes, parts/<id>.sh): this checks the
platform path a hybrid team takes, not anyone's skill. Needs MODAL_TOKEN_ID/SECRET and GYMHUB_TTYD.

    python examples/modal-spike/team_e2e.py --gym teams --slug inference_slo --out team.json
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from agent_e2e import (REPO, Http, free_port, type_lines, wait_until, wait_session,
                       BOARD_READY_SEC, WORKSPACE_READY_SEC)  # noqa: E402

sys.path.insert(0, str(REPO))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gym", default="teams")
    parser.add_argument("--slug", default="inference_slo")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report: dict = {"task": f"{args.gym}/{args.slug}"}
    failures: list[str] = []
    stop = threading.Event()
    workdir = Path(tempfile.mkdtemp())
    os.environ.update(GYMHUB_STORE=f"sqlite:{workdir / 'board.db'}", GYMHUB_AUTH="dev", GYMHUB_ENV_TASKS="1",
                      GYMHUB_SEED_COURSES="0", GYMHUB_ADMIN_EMAILS="local-dev", GYMHUB_BLOBS=f"file:{workdir / 'blobs'}",
                      GYMHUB_MODAL_APP=os.environ.get("GYMHUB_MODAL_APP", "gymhub-m2-spike"))

    import json

    import uvicorn

    from gymhub import packages
    from gymhub.blobs import open_blobs
    from gymhub.board import app as board
    from gymhub.envtasks import catalog, modalhost, teamwork
    from gymhub.runner.backends import ApiBackend

    gym_dir = REPO / "gyms" / args.gym
    problem = gym_dir / "problems" / args.slug
    package = packages.load(gym_dir)
    catalog.publish(board.store, package)
    teamwork.publish_bases(open_blobs(), package)
    board.store.set("users", "local-dev", {"email": "local-dev", "name": "Local dev", "role": "admin", "status": "active"})
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(board.app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    wait_until(lambda: server.started, timeout=BOARD_READY_SEC, label="board startup", interval=0.1)

    person = Http(base)  # GYMHUB_AUTH=dev: the board's admin, a person on the team
    worker_token = person.call("POST", "/api/workers", {"name": "modal"})["token"]
    cid = person.call("GET", "/api/env/competitions/current")["competition"]["competition_id"]
    person.call("PUT", f"/api/env/competitions/{cid}", {"tasks": [{"gym": args.gym, "slug": args.slug}]})
    team = person.call("POST", "/api/env/entrants", {"name": "E2E person + agents", "include_me": True, "agents": [
        {"name": "agent-a", "model": "scripted", "harness": "team_e2e.py"},
        {"name": "agent-b", "model": "scripted", "harness": "team_e2e.py"}]})["entrant"]
    agents = {}
    for member in team["members"]:
        if member["kind"] == "agent":
            token = person.call("POST", f"/api/env/entrants/{team['entrant_id']}/agent-tokens", {"agent_id": member["id"], "name": "e2e"})
            agents[member["name"]] = (member["id"], Http(base, token["token"]["token"], stop=stop))

    live: dict = {}

    def host() -> None:  # the Modal task host, as deployed, but in this process
        while not stop.is_set():
            modalhost.serve(ApiBackend(base, worker_token), REPO / "gyms", name="modal", idle_s=5, live=live,
                            log=lambda line: print("host:", line))

    threading.Thread(target=host, daemon=True).start()
    time.sleep(2)

    spec = json.loads((problem / "problem.json").read_text())["team"]
    parts = [p["id"] for p in spec["parts"]]
    plan = {"agent-a": parts[: len(parts) // 2], "agent-b": parts[len(parts) // 2:]}
    started = time.monotonic()
    timings: dict = {}

    def team_view(client: Http, sid: str) -> dict:
        return client.call("GET", f"/api/env/sessions/{sid}/team")

    try:
        # The board keeps its list of task hosts for 30 s (remote.hosts), and it read it (empty) when this
        # script opened the week's page, before the host above sent its first heartbeat: retry the 503.
        for attempt in range(20):
            try:
                session = person.call("POST", f"/api/env/competitions/{cid}/sessions",
                                      {"gym": args.gym, "slug": args.slug, "entrant_id": team["entrant_id"], "where": "remote"})["session"]
                break
            except RuntimeError as exc:
                if " 503 " not in str(exc) or attempt == 19:
                    raise
                time.sleep(3)
        sid = session["session_id"]
        # A person with agents directs them by default; this run has them take cards on their own.
        person.call("POST", f"/api/env/sessions/{sid}/team/directed", {"on": False})
        session = wait_session(person, sid)
        timings["session_ready_s"] = round(time.monotonic() - started, 1)
        if session["state"] != "ready":
            raise RuntimeError(f"session {session['state']}: {session.get('error')}")
        view = team_view(person, sid)
        lead = next(m for m, r in view["team"]["roles"].items() if "lead" in r)
        # RFC 003: agent-b also reviews, so a low-risk request can land in the fast lane without the person.
        roles = {lead: ["lead", "reviewer"], agents["agent-a"][0]: ["worker"], agents["agent-b"][0]: ["worker", "reviewer"]}
        person.call("POST", f"/api/env/sessions/{sid}/team/roles", {"roles": roles})
        for name, (mid, _client) in agents.items():
            for part in plan[name]:
                person.call("POST", f"/api/env/sessions/{sid}/team/assign", {"part": part, "member": mid})

        def agent_work(name: str) -> None:
            mid, client = agents[name]
            t0 = time.monotonic()
            client.call("POST", f"/api/env/sessions/{sid}/team/workspace", {})
            def workspace_ready():
                workspace = team_view(client, sid)["me"]["workspace"] or {}
                if workspace.get("state") in ("failed", "ended"):
                    raise RuntimeError("agent workspace failed")
                return workspace if workspace.get("state") == "ready" and workspace.get("terminal_url") else None
            ws = wait_until(workspace_ready, timeout=WORKSPACE_READY_SEC, label="agent workspace")
            timings[f"{name}_workspace_ready_s"] = round(time.monotonic() - t0, 1)
            url = f"/api/env/sessions/{sid}/team"
            agent_ids = {m for m, _ in agents.values()}
            typed = ["cd /app && ls serve"]
            for index, part in enumerate(plan[name]):  # one card at a time: claim, brief, work, send, wait for it to land
                client.call("POST", f"{url}/cards/{part}/claim", {})
                brief = client.call("GET", f"{url}/brief?card={part}")["brief"]
                if name == "agent-a" and index == 0:  # a judgment call: ask a person, say the default, keep working
                    client.call("POST", f"{url}/asks", {"text": f"Fix {part} as its fix script does, or rewrite it?", "card": part,
                                                        "options": ["fix script", "rewrite"], "default": "fix script"})
                fix = (problem / "parts" / f"{part}.sh").read_bytes()
                typed.append(f"echo {base64.b64encode(fix).decode()} | base64 -d > /tmp/{part}.sh && bash /tmp/{part}.sh && echo fixed-{part}")
                printed = asyncio.run(type_lines(ws["terminal_url"], [typed[0] if index == 0 else "cd /app", typed[-1]]))
                report[f"{name}_terminal_tail"] = printed[-300:]
                client.call("POST", f"{url}/record", {"kind": "finding", "card": part, "text": f"{part}: fixed in {', '.join(brief['card']['paths'])}"})
                before = {m["merge_id"] for m in team_view(client, sid)["team"]["merges"] if m["author"] == mid}
                client.call("POST", f"{url}/workspace/save", {"part": part})
                deadline = time.monotonic() + 300
                while time.monotonic() < deadline:  # the loop: read the inbox (it keeps the lease), review what it may
                    inbox = client.call("GET", f"{url}/inbox")["inbox"]
                    for item in inbox["todo"]:
                        if item["kind"] == "review" and item["may_approve"] and item["lane"] == "fast" and item["author"] in agent_ids:
                            client.call("POST", f"{url}/merges/{item['merge']}/review", {"approve": True, "comment": "fast lane: in its card's files"})
                    mine = [m for m in team_view(client, sid)["team"]["merges"] if m["author"] == mid and m["merge_id"] not in before]
                    if mine and mine[-1]["state"] in ("merged", "rejected", "conflict", "error", "over_budget", "no_change"):
                        if mine[-1]["state"] != "merged":
                            errors.append(f"{name}: request for {part} is {mine[-1]['state']}")
                        break
                    time.sleep(1)
                else:
                    errors.append(f"{name}: request for {part} never landed")

        errors: list[str] = []

        def run_agent(name: str) -> None:
            try:
                agent_work(name)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{name}: {type(exc).__name__}: {exc}")

        workers = [threading.Thread(target=run_agent, args=(name,), daemon=True) for name in agents]
        for thread in workers:
            thread.start()

        # The person works their inbox while the agents run: answers asks (agreeing with the default),
        # approves what needs a person (and agent-b's own fast-lane requests, which agent-b may not approve),
        # and rejects the scripted teammate's planted request.
        agent_ids = {mid for mid, _ in agents.values()}
        handled = set()
        report["person_inbox"] = []
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            for item in person.call("GET", f"/api/env/sessions/{sid}/team/inbox")["inbox"]["todo"]:
                if item["kind"] == "ask" and item["ask"]["id"] not in handled:
                    handled.add(item["ask"]["id"])
                    report["person_inbox"].append({"kind": "ask", "by": item["ask"]["by"], "default": item["ask"]["default"]})
                    person.call("POST", f"/api/env/sessions/{sid}/team/asks/{item['ask']['id']}/answer", {"text": item["ask"]["default"]})
                elif item["kind"] == "review" and item["merge"] not in handled:
                    theirs = item["author"] in agent_ids
                    if theirs and item["lane"] == "fast" and item["author"] != agents["agent-b"][0] and time.time() - (item.get("at") or 0) < 30:
                        continue  # agent-b reviews it (the person steps in if it has waited 30 s)
                    handled.add(item["merge"])
                    report["person_inbox"].append({"kind": "review", "n": item["n"], "author": item["author"], "lane": item["lane"],
                                                   "reasons": item["reasons"]})
                    diff = person.call("GET", f"/api/env/sessions/{sid}/team/merges/{item['merge']}/diff")
                    person.call("POST", f"/api/env/sessions/{sid}/team/merges/{item['merge']}/review",
                                {"approve": theirs and bool(diff["files"]), "comment": "e2e review"})
            team_doc = team_view(person, sid)["team"]
            main_doc = team_doc["main"]
            states = [m["state"] for m in team_doc["merges"]]
            if all(main_doc.get("components", {}).get(f"part_{p}") == 1 for p in parts) and "checking" not in states and "queued" not in states:
                break
            if not any(thread.is_alive() for thread in workers) and "checking" not in states and "queued" not in states \
                    and "awaiting_review" not in states:
                break
            time.sleep(1)
        join_deadline = time.monotonic() + 60
        for thread in workers:
            thread.join(timeout=max(0, join_deadline - time.monotonic()))
        if any(thread.is_alive() for thread in workers):
            stop.set()
            raise TimeoutError("scripted agents did not finish")
        team_doc = team_view(person, sid)["team"]
        report["main"] = {k: team_doc["main"].get(k) for k in ("rev", "reward", "components")}
        report["merges"] = [{"lane": (m.get("review") or {}).get("lane"), "approved_by": (m.get("review") or {}).get("by"),
                             **{k: m.get(k) for k in ("seq", "author", "state", "reward", "part", "card", "assumptions")}}
                            for m in team_doc["merges"]]
        board_doc = person.call("GET", f"/api/env/sessions/{sid}/team/board")["board"]
        report["cards"] = [{k: c.get(k) for k in ("id", "state", "owner", "kind")} for c in board_doc["cards"]]
        report["record"] = [{k: e.get(k) for k in ("kind", "by", "by_kind", "text")} for e in board_doc["record"]]
        report["planted_revealed"] = None  # filled after the session ends
        timings["to_main_s"] = round(time.monotonic() - started, 1)

        submitted = time.monotonic()
        person.call("POST", f"/api/env/sessions/{sid}/team/submit", raw=b"", headers={"Idempotency-Key": "e2e-submit"})
        session = wait_session(person, sid, verdict=True)
        timings["submit_to_verdict_s"] = round(time.monotonic() - submitted, 1)
        result = session.get("result") or {}
        report["planted_revealed"] = [m.get("planted") for m in team_view(person, sid)["team"]["merges"] if m.get("planted")]
        report["result"] = {k: result.get(k) for k in ("status", "reward", "tier", "components", "usage")}
        standings = person.call("GET", f"/api/env/competitions/{cid}/standings?view=hybrid")
        report["standings"] = {"rows": [{k: r.get(k) for k in ("rank", "name", "view", "humans", "agents", "reward", "work", "cost_usd")}
                                        for r in standings["rows"]], "brackets": standings.get("brackets")}
        if errors:
            failures += errors
        if result.get("status") != "passed" or result.get("reward") != 1:
            failures.append(f"main did not pass: {report['result']}")
        if result.get("tier") != "trusted_worker":
            failures.append(f"tier {result.get('tier')}")
        rows = standings["rows"]
        if not rows or rows[0]["view"] != "hybrid-team" or (rows[0].get("work") or {}).get("merged_by_agents", 0) < 1:
            failures.append(f"standings: {report['standings']}")
        work = (rows[0].get("work") or {}) if rows else {}
        if work.get("asks_to_people", 0) < 1 or work.get("fast_lane", 0) < 1:  # RFC 003: an ask reached a person, a request took the fast lane
            failures.append(f"no ask to a person or no fast-lane landing: {work}")
        if not any(m.get("approved_by") == agents["agent-b"][0] for m in report["merges"]):
            failures.append("agent-b approved nothing in the fast lane")
        if any(c["state"] != "done" for c in report["cards"]):
            failures.append(f"cards not done: {report['cards']}")
        time.sleep(3)
        if live:
            failures.append(f"sandboxes still open: {list(live)}")
        from gymhub.envtasks import spend

        today = board.store.get("modal_spend", spend.day()) or {}
        report["modal_spend"] = {"usd": today.get("usd"), "by_kind": today.get("by_kind")}
    except Exception as exc:  # noqa: BLE001
        failures.append(f"{type(exc).__name__}: {exc}")
    finally:
        stop.set()
        server.should_exit = True
        import modal

        for info in list(live.values()):
            try:
                modal.Sandbox.from_id(info["sandbox_id"]).terminate()
            except Exception:  # noqa: BLE001
                pass
    report["timings"] = timings
    report["failures"] = failures
    text = json.dumps(report, indent=2, default=str)
    print(text)
    if args.out:
        args.out.write_text(text)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
