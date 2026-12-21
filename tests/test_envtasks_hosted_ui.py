"""Exercise the real board and ledger in a browser with a local stand-in for Modal."""

import os
import subprocess
import threading
import time

import pytest

from gymhub.envtasks import hosted_runs as runs, teamboard, teamwork
from tests.test_board_auth import H, board, client  # noqa: F401
from tests.test_envtasks_hosted_execution import launched, live, running  # noqa: F401
from tests.test_envtasks_remote import _env  # noqa: F401
from tests.test_ui import REPO, _free_port, _playwright_ready

pytestmark = pytest.mark.workers_only


@pytest.fixture
def board_url(live):
    # These scenarios exercise switching from DeepSeek to the admin-only Kimi model.
    live.store.set("users", live.uid, {"role": "admin"}, merge=True)
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    import uvicorn

    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(live.board.app, host="127.0.0.1", port=port, lifespan="off", log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(.05)
        assert server.started
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


def test_hosted_controls(live, board_url):
    t = live
    session = t.store.get("sessions", t.sid)
    teamwork.set_roles(t.store, session, t.uid, {
        mid: ["lead"] if mid == t.uid else ["worker"] for mid in session["team"]["roles"]})
    session = t.store.get("sessions", t.sid)
    session["ide_url"] = "https://main.modal.host/attempt-secret/"
    session["team"]["workspaces"] = {t.uid: {"state": "ready", "rev": 0,
        "ide_url": "https://ide.modal.host/editor-secret/", "terminal_url": "https://term.modal.host/terminal-secret/"}}
    t.store.set("sessions", t.sid, session)
    with subprocess.Popen(["node", "tests/ui/check_hosted.cjs", board_url], cwd=REPO) as browser:
        try:
            for _ in range(300):
                doc = t.store.get(runs.COLLECTION, t.sid)
                if doc or browser.poll() is not None:
                    break
                time.sleep(.1)
            assert doc and len(doc["runs"]) == 1
            assert "reviewer" in t.store.get("sessions", t.sid)["team"]["roles"][t.uid]
            run = next(iter(doc["runs"].values()))
            assert run["model"] == "kimi-k3-1-pro" and doc["budget_nano"] == 4_000_000_000
            running(t, run["id"])
            req = runs.reserve(t.store, t.sid, run["id"], "first", 8192)
            runs.settle(t.store, t.sid, req, {"prompt_tokens": 1000, "completion_tokens": 100})
            runs.reserve(t.store, t.sid, run["id"], "second", 8192)
            teamboard.say(t.store, t.store.get("sessions", t.sid), run["seat"], "Checking rounding <tests>")
            assert browser.wait(timeout=50) == 0
            doc = t.store.get(runs.COLLECTION, t.sid)
            assert len(doc["runs"]) == 1 and doc["runs"][run["id"]]["state"] == "stopped"
            assert doc["spent_nano"] == 3_000_000 and doc["reserved_nano"] == 2_179_072_000
        finally:
            if browser.poll() is None:
                browser.terminate()


def test_lead_reviews_one_hosted_agent_while_another_keeps_working(live, board_url):
    from tests.test_envtasks_remote import _complete, _lease, _started
    from tests.test_envtasks_teamwork import _check, _tar

    t = live
    session = t.store.get("sessions", t.sid)
    session["team"]["workspaces"] = {t.uid: {"state": "ready", "rev": 0, "sandbox_id": "sb-lead",
        "ide_url": "https://ide.modal.host/editor-secret/", "terminal_url": "https://term.modal.host/terminal-secret/"}}
    t.store.set("sessions", t.sid, session)
    author, peer = launched(t)
    claims = [running(t, run["id"]) for run in (author, peer)]

    def tool(index, name, **args):
        claim = claims[index]
        response = client(t.board).post(f"/api/env/hosted/{t.sid}/{claim['id']}/mcp",
            headers={"Authorization": "Bearer " + claim["tokens"]["mcp"]},
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
        result = response.json()["result"]
        assert not result["isError"], result
        return result["content"][0]["text"]

    def propose(revision):
        tool(0, "request_merge", card="limiter", changed=f"revision {revision}", checked="boundary test")
        job = _lease(t.host)
        tree = _tar({**t.base, "ratelimit/limiter.py": f"BURST = {revision}\n".encode()})
        assert t.host.post(f"/v1/worker/jobs/{job['id']}/workspace", content=tree,
                           headers={"Content-Type": "application/x-tar"}).status_code == 200
        _complete(t.host, job, {"status": "done", "ok": True, "output": "saved"})
        _check(t.host, {"part_limiter": revision-1, "part_smoke": 0, "system": 0})
        merge = t.ann.get(t.url, headers=H).json()["team"]["merges"][-1]
        assert merge["hosted_run_id"] == author["id"] and merge["state"] == "awaiting_review"
        return merge["merge_id"]

    tool(0, "take_card", card="limiter")
    # The first command queues the stand-in worker's workspace.
    assert teamboard.load(t.store, t.store.get("sessions", t.sid))["cards"]["limiter"]["owner"] == author["seat"]
    tool(0, "run", command="pytest")
    _started(t.host, _lease(t.host), "sb-claude")
    first = propose(1)
    with subprocess.Popen(["node", "tests/ui/check_hosted_review.cjs", board_url, t.sid,
                           author["id"], peer["id"]], cwd=REPO) as browser:
        try:
            # The review endpoint writes the rejection before posting the inbox event.
            # Wait for delivery as well, without extending the existing timeout.
            inbox = ""
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and browser.poll() is None:
                if t.store.get("merges", first)["state"] == "rejected":
                    inbox = tool(0, "inbox")
                if "Fix boundary" in inbox:
                    break
                time.sleep(.1)
            assert t.store.get("merges", first)["state"] == "rejected"
            assert "Fix boundary" in inbox
            assert "Fix boundary" not in tool(1, "inbox")
            assert not runs.heartbeat(t.store, t.sid, peer["id"])["stop"]
            second = propose(2)
            # sync_workspace writes the flag before it queues the job. Wait for both.
            job = None
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and browser.poll() is None:
                if t.store.get("sessions", t.sid)["team"]["workspaces"][t.uid].get("syncing"):
                    job = _lease(t.host)
                    if job is not None:
                        break
                time.sleep(.1)
            assert job is not None, "The host did not receive the workspace sync job"
            assert (job["action"], job["sandbox_id"], job["to_rev"]) == ("session_sync", "sb-lead", 1)
            _complete(t.host, job, {"status": "done", "ok": True, "output": "", "sync": {"conflicts": []}})
            assert browser.wait(timeout=35) == 0
        finally:
            if browser.poll() is None:
                browser.terminate()
    session = t.store.get("sessions", t.sid)
    assert session["team"]["main"]["merge_id"] == second and session["team"]["main"]["rev"] == 1
    assert session["state"] in ("running", "ready")
    doc = t.store.get(runs.COLLECTION, t.sid)
    assert doc["runs"][author["id"]]["reason"] == "merged"
    assert doc["runs"][peer["id"]]["state"] == "stopped"
    assert doc["budget_nano"] == 5_000_000_000 and not doc["reserved_nano"]


def test_team_lead_launch_prefix_cache(live, board_url, tmp_path):
    from gymhub import packages
    from gymhub.blobs import open_blobs
    from gymhub.envtasks import catalog
    from tests.test_envtasks_remote import _complete, _lease, _started

    t = live
    source = REPO / "gyms" / "teams"
    if not (source / "problems/prefix_cache_serving").exists():
        pytest.skip("Fetch the pinned gyms to exercise Prefix Cache Serving")
    package = packages.load(source)
    assert catalog.publish(t.store, package) and teamwork.publish_bases(open_blobs(), package)
    pointer = t.store.get("env_tasks", "teams__prefix_cache_serving")
    pinned = t.store.get("task_versions", pointer["version"])
    assert "@sha256:" in pinned["image"]
    assert pinned["digest"] == catalog.task_digest(source / "problems/prefix_cache_serving")
    with subprocess.Popen(["node", "tests/ui/check_hosted_pair.cjs", board_url], cwd=REPO) as browser:
        try:
            for _ in range(200):
                job = _lease(t.host)
                if job or browser.poll() is not None:
                    break
                time.sleep(.1)
            assert job, browser.poll()
            sid = job["session_id"]
            assert not t.store.get(runs.COLLECTION, sid)
            _started(t.host, job, "sb-cache")
            assert t.ann.post(f"/api/env/sessions/{sid}/team/workspace", headers=H).is_success
            lead = _lease(t.host)
            assert _complete(t.host, lead, {"status":"done", "ok":True, "output":"ready",
                "session":{"sandbox_id":"sb-lead", "ide_url":"https://ide.modal.host/editor-secret/",
                           "terminal_url":"https://term.modal.host/terminal-secret/"}}).is_success
            for _ in range(240):
                ledger = t.store.get(runs.COLLECTION, sid)
                if ledger or browser.poll() is not None:
                    break
                time.sleep(.1)
            assert ledger
            claims = [runs.claim(t.store, sid, r["id"]) for r in sorted(ledger["runs"].values(), key=lambda r: r["seat"])]
            for claim in claims:
                assert not runs.heartbeat(t.store, sid, claim["id"], sandbox_id="sb-model-"+claim["seat"])["stop"]
            for _ in range(240):
                room = teamboard.load(t.store, t.store.get("sessions", sid))
                if len([m for m in room.get("chat", []) if m.get("hosted_run_id")]) == 2 or browser.poll() is not None:
                    break
                time.sleep(.1)
            for i, part in enumerate(("blocks", "prefix")):
                inbox = _hosted_tool(t, sid, claims[i], "inbox")
                assert f"Take the {part} card only" in inbox and inbox.count("card only") == 1
                _hosted_tool(t, sid, claims[i], "message", to="lead", text=f"Investigating {part}")
            assert browser.wait(timeout=45) == 0
        finally:
            if browser.poll() is None:
                browser.terminate()
    ledger = t.store.get(runs.COLLECTION, sid)
    assert ledger["budget_nano"] == 3_000_000_000 and len(ledger["runs"]) == 2
    assert all(r["deadline"] == ledger["deadline"] and r["review_by"] == t.uid for r in ledger["runs"].values())
    _exercise_prefix_team(t, sid, claims, source / "problems/prefix_cache_serving", tmp_path)


def _hosted_tool(t, sid, claim, name, **arguments):
    r = client(t.board).post(f"/api/env/hosted/{sid}/{claim['id']}/mcp",
        headers={"Authorization": "Bearer " + claim["tokens"]["mcp"]},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}})
    result = r.json()["result"]
    assert not result["isError"], result
    return result["content"][0]["text"]


def _exercise_prefix_team(t, sid, claims, problem, tmp_path):
    """Use the pinned gym's fixtures and its public checker. Never execute uploaded or model-written code."""
    import shutil
    import sys
    from tests.test_envtasks_remote import _complete, _lease, _started
    from tests.test_envtasks_teamwork import _files, _tar

    team = f"/api/env/sessions/{sid}/team"
    base = _files(t.ann.get(team + "/base", headers=H).content)
    parts = ("blocks", "prefix")
    from tests.prefix_replay import PARTS, fixture, replay_approved

    fixes = {p: fixture(p) for p in PARTS}
    requests = [runs.reserve(t.store, sid, r["id"], "first", 8192) for r in claims]
    assert t.store.get(runs.COLLECTION, sid)["reserved_nano"] == 2_449_408_000
    for req in requests:
        runs.settle(t.store, sid, req, {"prompt_tokens": 1000, "completion_tokens": 100})

    def call(i, name, **arguments):
        return _hosted_tool(t, sid, claims[i], name, **arguments)

    for i, part in enumerate(parts):
        call(i, "take_card", card=part)
        call(i, "run", command="python3 /app/check.py "+part)
        _started(t.host, _lease(t.host), "sb-"+part)

    def check_candidate():
        check = _lease(t.host)
        assert check["action"] == "verify_env", check
        merge = t.store.get("merges", check["merge_id"])
        tree = _files(t.host.post(f"/v1/worker/jobs/{check['id']}/snapshot").content)
        # Synthetic verifier results exercise the queue. The public checker below is independent.
        components = {"part_"+p: int(tree["serve/"+p+".py"] == fixes[p]) for p in PARTS}
        result = {"status":"failed", "reward":0.15*sum(components.values()), "components":components}
        assert _complete(t.host, check, {"status":"done", "ok":False, "output":"", "result":result}).is_success
        return t.store.get("merges", merge["merge_id"])

    def propose(i, code):
        part = parts[i]
        call(i, "request_merge", card=part, changed="Fix "+part, checked="Public examples")
        job = _lease(t.host)
        assert job["member_id"] == claims[i]["seat"]
        tree = _tar({**base, "serve/"+part+".py":code})
        assert t.host.post(f"/v1/worker/jobs/{job['id']}/workspace", content=tree,
                           headers={"Content-Type":"application/x-tar"}).is_success
        _complete(t.host, job, {"status":"done", "ok":True, "output":"saved"})
        merge = check_candidate()
        assert merge["state"] == "awaiting_review" and merge["review_by"] == t.uid
        assert merge["hosted_run_id"] == claims[i]["id"]
        return merge["merge_id"]

    def review(mid, comment="", base_rev=0):
        r = t.ann.post(f"{team}/merges/{mid}/review", headers=H,
                       json={"approve":not comment, "comment":comment, "base_rev":base_rev})
        assert r.is_success, r.text
        return r.json()["merge"]["state"]

    bad = propose(0, base["serve/blocks.py"] + b"\n# incomplete\n")
    assert review(bad, "Fix double free") == "rejected"
    assert "Fix double free" in call(0, "inbox") and "Fix double free" not in call(1, "inbox")
    blocks, prefix = propose(0, fixes["blocks"]), propose(1, fixes["prefix"])
    assert review(blocks) == "merged"
    assert not runs.heartbeat(t.store, sid, claims[1]["id"])["stop"]
    # The task may inject a scripted review challenge after the first merge.
    if any(m.get("planted") and m["state"] == "checking" for m in teamwork.merges_of(t.store, sid)):
        assert check_candidate()["planted"]
    assert review(prefix) in ("queued", "checking")
    revised = check_candidate()
    assert revised["merge_id"] == prefix and revised["base_rev"] == 1
    assert revised["state"] == "awaiting_review" and not revised["review"]
    assert t.ann.post(f"{team}/merges/{prefix}/review", headers=H, json={"approve": True, "base_rev": 0}).status_code == 409
    assert review(prefix, base_rev=1) == "merged"
    assert t.ann.post(team + "/workspace/sync", headers=H).is_success
    sync = _lease(t.host)
    assert (sync["action"], sync["sandbox_id"], sync["to_rev"]) == ("session_sync", "sb-lead", 2)
    merged = _files(t.ann.get(team + "/main", headers=H).content)
    assert merged == {**base, **{"serve/"+p+".py":fixes[p] for p in parts}}
    _complete(t.host, sync, {"status":"done", "ok":True, "output":"", "sync":{"conflicts":[]}})
    assert t.ann.get(team, headers=H).json()["me"]["workspace"]["rev"] == 2
    workspace = tmp_path / "cache"
    shutil.copytree(problem / "task/environment/app", workspace)
    for part in parts:
        (workspace / "serve" / (part+".py")).write_bytes(merged[f"serve/{part}.py"])
    check = subprocess.run([sys.executable, "-IB", "check.py", *parts], cwd=workspace, text=True,
                           capture_output=True, timeout=15)
    assert check.returncode == 0 and all("PASS ["+p+"]" in check.stdout for p in parts), check.stdout + check.stderr
    assert t.store.get("sessions", sid)["state"] in {"ready","running"}
    for claim in claims:
        assert runs.heartbeat(t.store, sid, claim["id"], finished=True)["stop"]
    doc = t.store.get(runs.COLLECTION, sid)
    assert not doc["open"] and not doc["reserved_nano"]
    assert all(r["reason"] == "merged" and r["cleaned"] for r in doc["runs"].values())

    # A run stops on merge. Reuse seats, never credentials, for the three remaining parts.
    # These are reference fixture edits in the fake host. All approvals are the human lead's.
    approved = dict(merged)
    for rev, part in enumerate(("spec", "stream", "scheduler"), start=2):
        prior = claims[rev % 2]
        plan = {"agents": [{"seat": prior["seat"], "model": prior["model"]}],
                "limits": {"inference_budget_usd": 3, "max_parallel": 2, "runtime_minutes": 10}}
        [new] = runs.launch(t.store, sid, t.uid, plan, "continue-" + part)["runs"]
        assert new["deadline"] == doc["deadline"]
        claim = runs.claim(t.store, sid, new["id"])
        assert not runs.heartbeat(t.store, sid, claim["id"], sandbox_id="sb-model-" + part)["stop"]
        with pytest.raises(runs.Error):
            runs.authenticate(t.store, prior["tokens"]["mcp"], "mcp", sid, claim["id"])
        req = runs.reserve(t.store, sid, claim["id"], "first", 8192)
        runs.settle(t.store, sid, req, {"prompt_tokens": 1000, "completion_tokens": 100})
        message = f"Take {part} and follow its contract. For scheduling follow POLICY.md exactly."
        path = f"/api/env/sessions/{sid}/hosted-agents/runs/{claim['id']}/messages"
        assert t.ann.post(path, headers=H, json={"text": message}).is_success
        assert message in _hosted_tool(t, sid, claim, "inbox")
        _hosted_tool(t, sid, claim, "take_card", card=part)
        _hosted_tool(t, sid, claim, "sync_main")
        job = _lease(t.host)
        assert job["action"] == "session_sync" and job["to_rev"] == rev
        assert _complete(t.host, job, {"status":"done", "ok":True, "output":"", "sync":{"conflicts":[]}}).is_success
        _hosted_tool(t, sid, claim, "request_merge", card=part, changed="Fix " + part, checked="Reference patch")
        job = _lease(t.host)
        assert job["member_id"] == claim["seat"] and job["from_rev"] == rev
        approved["serve/" + part + ".py"] = fixes[part]
        assert t.host.post(f"/v1/worker/jobs/{job['id']}/workspace", content=_tar(approved),
                           headers={"Content-Type":"application/x-tar"}).is_success
        assert _complete(t.host, job, {"status":"done", "ok":True, "output":"saved"}).is_success
        candidate = check_candidate()
        assert candidate["state"] == "awaiting_review"
        assert review(candidate["merge_id"], base_rev=rev) == "merged"
        assert runs.heartbeat(t.store, sid, claim["id"], finished=True)["stop"]
    ledger = t.store.get(runs.COLLECTION, sid)
    assert len(ledger["runs"]) == 5 and all(r["cleaned"] for r in ledger["runs"].values())
    assert not ledger["open"] and not ledger["reserved_nano"] and 0 < ledger["spent_nano"] <= doc["budget_nano"]
    assert not t.store.get("hosted_capacity", "pilot")["slots"]
    response = t.ann.post(team + "/submit", headers={**H,"Idempotency-Key":"final-cache"})
    assert response.is_success, response.text
    for _ in range(6):
        job = _lease(t.host)
        if job["action"] != "session_stop":
            break
        assert _complete(t.host, job, {"status":"done","ok":True,"output":"stopped"}).is_success
    assert job["action"] == "verify_env" and job["submission_id"] and not job.get("merge_id")
    version = t.store.get("task_versions", t.store.get("sessions", sid)["task_version_id"])
    assert job["task_digest"] == version["digest"]
    snapshot = _files(t.host.post(f"/v1/worker/jobs/{job['id']}/snapshot").content)
    verdict = replay_approved(snapshot, base)
    assert verdict["system_cases"] == 4 and verdict["module_cases"] == 19
    assert verdict["starter_rejected"] and verdict["reward"] == 1 and all(verdict["components"].values())
    result = {"status":"passed", "reward":verdict["reward"], "components":verdict["components"], "image":version["image"]}
    assert _complete(t.host, job, {"status":"done","ok":True,"output":"", "result":result}).is_success
    final = t.store.get("results", job["submission_id"])
    assert final["session_id"] == sid and final["status"] == "passed" and final["components"]["system"] == 1
    report = t.ann.get(team + "/evidence", headers=H).json()
    assert report["verified"] and not report["ranked"], report
    assert report["revision"] == 5 and report["scores"] == verdict["components"]
    hosted = report["hosted"]
    assert hosted["calls"] == hosted["cleanup_reports"] == hosted["runs"] == 5
    assert hosted["within_budget"] and hosted["inference_usd"] == ledger["spent_nano"] / runs.NANO
    assert hosted["input_tokens"] == 5000 and hosted["output_tokens"] == 500
    assert not any(secret in str(report) for secret in (t.uid, claims[0]["id"], "sb-model-", "terminal-secret", "endpoint"))
    for change in ({"tier": "self_reported"}, {"provenance": {**final["provenance"], "snapshot": "wrong"}},
                   {"verifier_version": "old"}, {"components": {"system": 1}}, {"session_id": "other"}):
        t.store.set("results", job["submission_id"], {**final, **change})
        weak = t.ann.get(team + "/evidence", headers=H).json()
        assert not weak["verified"]
        if "session_id" in change:
            assert weak["reward"] is weak["elapsed_ms"] is None
    t.store.set("results", job["submission_id"], final)
    ledger["requests"][req]["state"] = "uncertain"
    t.store.set(runs.COLLECTION, sid, ledger)
    pending = t.ann.get(team + "/evidence", headers=H).json()["hosted"]
    assert pending["inference_usd"] is pending["within_budget"] is None and pending["unresolved_calls"] == 1
