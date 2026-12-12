"""Authenticated, bounded Arena previews with real board auth and persisted admissions."""

import importlib
import json
from collections import Counter
from pathlib import Path

import pytest

from gymhub.envtasks import benchmark_routes as routes
from gymhub.envtasks.benchmarks import admission as a, contracts as c, editions as e, persistence as p
from tests.test_board_auth import H, board, client, sign_in  # noqa: F401
from tests.test_benchmark_results import result

URL = "/api/admin/arena/editions/round/standings-preview"


@pytest.fixture(autouse=True)
def preview_on(monkeypatch):
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "1")
    monkeypatch.setenv("GYMHUB_ARENA_PREVIEW", "1")


@pytest.fixture
def owner(board):
    person = client(board)
    sign_in(person, "owner")
    return person


def seed(store):
    manifest = json.loads((Path(__file__).parent / "fixtures/benchmarks/task-v1.json").read_text())
    task = e.publish_task(store, manifest)
    policy = {"schema": 1, "kind": "benchmark_edition_policy", "task_versions": [task["id"]],
              "starts_at": 100, "ends_at": 200, "attempt_limit": 2, "ranking_rule": "resolved-rate@1",
              "denominator_rule": "all-starts@1", "cohort_digest": "sha256:" + "e" * 64,
              "budget": {"wall_sec": 60, "compute_micro_usd": 100, "model_micro_usd": 100}}
    draft = e.save_draft(store, "round", policy)
    e.freeze(store, "round", expected_digest=draft["policy_digest"])
    for who in ("ann", "eve"):
        ticket = a.reserve(store, "round", who, task["id"], "first", at=110)
        intent = a.bind(store, ticket["ledger_id"], ticket["reservation_id"], at=111)
        if who == "ann":
            record = result(session_id=intent["session_id"], task_version_id=task["id"],
                            verifier_digest=c.digest(manifest["verifier"]), policy_digest=draft["policy_digest"],
                            outcome={"status": "passed", "reward": None})
            p.receive(store, ticket["ledger_id"], ticket["reservation_id"], record["artifact_digest"], entrant_id=who, at=115)
            p.append(store, ticket["ledger_id"], ticket["reservation_id"], record, expected_head=None, at=120)
    return policy


def test_admin_preview_includes_unfinished_starts_and_private_labels(board, owner, monkeypatch):
    seed(board.store)
    reads = Counter()
    real = board.store.get

    def counted(collection, identity):
        reads[(collection, identity)] += 1
        return real(collection, identity)

    monkeypatch.setattr(board.store, "get", counted)
    response = owner.post(URL, json={"entrant_ids": ["ann", "eve"]}, headers=H)
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    report = response.json()["preview"]
    assert report["scope"] == "caller-selected-roster" and report["consistency"] == "per-document"
    assert [(row["entrant_id"], row["resolved"], row["unfinished"]) for row in report["rows"]] == [("ann", 1, 0), ("eve", 0, 1)]
    assert all(n == 1 for (collection, _), n in reads.items() if collection in (e.TASKS, e.EDITIONS))
    assert "artifact_digest" not in response.text and "evidence_digest" not in response.text
    # No cache survives a request: a changed journal is visible next time.
    before = reads.copy()
    owner.post(URL, json={"entrant_ids": ["ann"]}, headers=H)
    assert reads[(e.EDITIONS, "round")] == before[(e.EDITIONS, "round")] + 1


def test_anonymous_members_and_bearer_tokens_cannot_read_preview(board, owner, monkeypatch):
    def never(*args):
        pytest.fail("unauthorized request reached standings")

    monkeypatch.setattr(routes.ranking, "standings", never)
    assert client(board).post(URL, json={"entrant_ids": ["ann"]}, headers=H).status_code == 401
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"]}, headers=H)
    member = client(board)
    sign_in(member, "ann")
    assert member.post(URL, json={"entrant_ids": ["ann"]}, headers=H).status_code == 403
    for token in ("gp_fake_token", "ga_fake_token", "gw_fake_token"):
        assert client(board).post(URL, json={"entrant_ids": ["ann"]}, headers={**H, "Authorization": f"Bearer {token}"}).status_code == 401


def test_preview_is_not_mounted_by_default_or_without_env_tasks(board, monkeypatch):
    seed(board.store)
    for arena, env in (("0", "1"), ("1", "0")):
        monkeypatch.setenv("GYMHUB_ARENA_PREVIEW", arena)
        monkeypatch.setenv("GYMHUB_ENV_TASKS", env)
        importlib.reload(board)
        fresh = client(board)
        assert sign_in(fresh, "owner").status_code == 200
        assert not any(getattr(route, "path", None) == "/api/admin/arena/editions/{edition_id}/standings-preview"
                       for route in board.app.routes)
        # The board SPA fallback may answer 405 for an unmounted POST path.
        assert fresh.post(URL, json={"entrant_ids": ["ann"]}, headers=H).status_code in (404, 405)


def test_worker_surface_and_missing_csrf_header_refuse_preview(board, owner, monkeypatch):
    assert owner.post(URL, json={"entrant_ids": ["ann"]}).status_code == 403
    monkeypatch.setenv("GYMHUB_SURFACE", "workers")
    assert owner.post(URL, json={"entrant_ids": ["ann"]}, headers=H).status_code == 404


@pytest.mark.parametrize("body", ["not json", "[]", '{"entrant_ids": ["a"], "entrant_ids": ["b"]}',
    '{"entrant_ids": ["a"], "policy": {}}', '{"entrant_ids": []}', '{"entrant_ids": ["a", "a"]}',
    '{"entrant_ids": [true]}', '{"entrant_ids": "a"}', '{"entrant_ids": ["../x"]}',
    json.dumps({"entrant_ids": [str(i) for i in range(65)]})])
def test_bad_inputs_fail_before_reading_edition(board, owner, monkeypatch, body):
    original = board.store.get

    def no_arena(collection, identity):
        assert not collection.startswith("benchmark_"), "invalid input read benchmark storage"
        return original(collection, identity)

    monkeypatch.setattr(board.store, "get", no_arena)
    assert owner.post(URL, content=body, headers=H).status_code == 400


def test_chunked_request_is_bounded(board, owner):
    chunks = iter([b" " * 8192, b" " * 8192, b" "])
    assert owner.post(URL, content=chunks, headers=H).status_code == 413


def test_unknown_draft_and_corrupt_editions_do_not_return_partial_rankings(board, owner):
    assert owner.post(URL, json={"entrant_ids": ["ann"]}, headers=H).status_code == 404
    policy = seed(board.store)
    e.save_draft(board.store, "draft", policy)
    response = owner.post(URL.replace("/round/", "/draft/"), json={"entrant_ids": ["ann"]}, headers=H)
    assert response.status_code == 409 and "preview" not in response.json()
    doc = board.store.get(e.EDITIONS, "round")
    doc["policy_digest"] = "sha256:" + "0" * 64
    board.store.set(e.EDITIONS, "round", doc)
    response = owner.post(URL, json={"entrant_ids": ["ann"]}, headers=H)
    assert response.status_code == 409 and response.headers["cache-control"] == "no-store"


def test_valid_admin_owned_tokens_do_not_grant_admin_session_access(board, owner):
    from gymhub.board import auth
    from gymhub.envtasks import rosters

    uid = owner.get("/api/me").json()["user"]["uid"]
    personal = "gp_preview_test-secret"
    board.store.set("api_tokens", "preview", {"uid": uid, "hash": auth.token_hash("test-secret")})
    assert auth.token_user(personal).is_admin
    team = rosters.create(board.store, uid, "Owner", "Bots", include_me=False, agents=[{"name": "Unit bot"}])
    agent = rosters.new_token(board.store, team["entrant_id"], uid, team["members"][0]["id"])["token"]
    assert rosters.token_agent(board.store, agent).owner_uid == uid
    for token in (personal, agent):
        response = client(board).post(URL, json={"entrant_ids": ["ann"]}, headers={**H, "Authorization": f"Bearer {token}"})
        assert response.status_code == 401


def test_missing_frozen_task_returns_conflict_without_partial_preview(board, owner):
    policy = seed(board.store)
    board.store.delete(e.TASKS, policy["task_versions"][0])
    response = owner.post(URL, json={"entrant_ids": ["ann", "eve"]}, headers=H)
    assert response.status_code == 409
    assert "preview" not in response.json()
    assert response.headers["cache-control"] == "no-store"


def test_invalid_edition_id_has_specific_error(board, owner):
    response = owner.post(URL.replace("/round/", "/invalid!id/"), json={"entrant_ids": ["ann"]}, headers=H)
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid edition ID"


EDITIONS_URL = "/api/admin/arena/editions-preview"


def test_edition_picker_pages_are_bounded_metered_and_do_not_scan_results(board, owner, monkeypatch):
    policy = seed(board.store)
    for n in range(25):
        e.save_draft(board.store, f"round-{n:02}", policy)
    original = board.store.id_page
    pages = []

    def page(collection, *, limit, after):
        assert collection == e.EDITIONS and limit == 20
        pages.append(after)
        return original(collection, limit=limit, after=after)

    monkeypatch.setattr(board.store, "id_page", page)
    monkeypatch.setattr(board.store, "where_all", lambda *a: pytest.fail("unbounded read"))
    first = owner.post(EDITIONS_URL, json={"after": None}, headers=H)
    assert first.status_code == 200 and first.headers["cache-control"] == "no-store"
    data = first.json()
    assert len(data["editions"]) == 20 and data["execution_enabled"] is False
    assert data["editions"][0] == {"id": "round", "state": "frozen", "policy_digest": c.digest(policy), "policy": policy}
    assert data["consistency"] == "per-page"
    second = owner.post(EDITIONS_URL, json={"after": data["next"]}, headers=H).json()
    assert len(second["editions"]) == 6 and second["next"] is None and pages == [None, data["next"]]
    assert "entrant_id" not in first.text and "records" not in first.text


def test_edition_picker_auth_and_csrf_precede_storage(board, owner, monkeypatch):
    monkeypatch.setattr(board.store, "id_page", lambda *a, **k: pytest.fail("unauthorized page read"))
    assert client(board).post(EDITIONS_URL, json={"after": None}, headers=H).status_code == 401
    assert owner.post(EDITIONS_URL, json={"after": None}).status_code == 403
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"]}, headers=H)
    member = client(board)
    sign_in(member, "ann")
    assert member.post(EDITIONS_URL, json={"after": None}, headers=H).status_code == 403
    for token in ("gp_fake", "ga_fake", "gw_fake"):
        assert client(board).post(EDITIONS_URL, json={"after": None}, headers={**H, "Authorization": f"Bearer {token}"}).status_code == 401
    monkeypatch.setenv("GYMHUB_SURFACE", "workers")
    assert owner.post(EDITIONS_URL, json={"after": None}, headers=H).status_code == 404


@pytest.mark.parametrize("body", ["[]", "{}", '{"after":null,"after":null}', '{"after":null,"limit":100}',
    '{"after":{"scope":"x","id":"round"}}', '{"after":{"scope":"' + "a"*64 + '","id":"../x"}}'])
def test_edition_picker_rejects_bad_cursor_before_page_read(board, owner, monkeypatch, body):
    monkeypatch.setattr(board.store, "id_page", lambda *a, **k: pytest.fail("invalid input read editions"))
    assert owner.post(EDITIONS_URL, content=body, headers=H).status_code == 400


def test_edition_picker_preserves_pagination_past_unreadable_records(board, owner):
    policy = seed(board.store)
    for n in range(20):
        board.store.set(e.EDITIONS, f"bad-{n:02}", {"schema": True, "state": "frozen"})
    response = owner.post(EDITIONS_URL, json={"after": None}, headers=H)
    assert response.status_code == 200
    first = response.json()
    assert first["editions"] == [] and first["unreadable"] == 20 and first["next"]
    assert response.headers["cache-control"] == "no-store"
    second = owner.post(EDITIONS_URL, json={"after": first["next"]}, headers=H).json()
    assert [doc["id"] for doc in second["editions"]] == ["round"]
    assert second["unreadable"] == 0 and second["next"] is None
    board.store.set(e.EDITIONS, "zzz", {"schema": True, "state": "frozen"})
    mixed = owner.post(EDITIONS_URL, json={"after": first["next"]}, headers=H).json()
    assert len(mixed["editions"]) == 1 and mixed["unreadable"] == 1
    cursor = {"scope": "a"*64, "id": "round"}
    assert owner.post(EDITIONS_URL, json={"after": cursor}, headers=H).status_code == 400
    assert owner.post(EDITIONS_URL, content=iter([b" "*8192, b" "*8193]), headers=H).status_code == 413
    assert board.store.get(e.EDITIONS, "round")["policy"] == policy


def test_preview_capability_is_admin_only_and_obeys_both_gates(board, owner, monkeypatch):
    assert owner.get("/api/me").json()["arena_preview"] is True
    owner.put("/api/admin/settings", json={"allowed_domains": ["example.com"]}, headers=H)
    member = client(board)
    sign_in(member, "ann")
    assert member.get("/api/me").json()["arena_preview"] is False
    monkeypatch.setenv("GYMHUB_ARENA_PREVIEW", "0")
    assert owner.get("/api/me").json()["arena_preview"] is False
    assert owner.post(EDITIONS_URL, json={"after": None}, headers=H).status_code == 404
    monkeypatch.setenv("GYMHUB_ARENA_PREVIEW", "1")
    monkeypatch.setenv("GYMHUB_ENV_TASKS", "0")
    assert owner.get("/api/me").json()["arena_preview"] is False


def test_admin_rank_replays_completion_corrections_and_changed_verdicts_once(board, owner):
    from gymhub.envtasks.benchmarks import budgets as b, completion as q
    from tests.test_benchmark_completion import report

    store = board.store
    policy = seed(store)
    ticket = a.reserve(store, "round", "eve", policy["task_versions"][0], "first", at=110)
    ledger, key = ticket["ledger_id"], ticket["reservation_id"]
    sid = a.bind(store, ledger, key, at=111)["session_id"]
    p.receive(store, ledger, key, result()["artifact_digest"], entrant_id="eve", at=115)

    def preview():
        response = owner.post(URL, json={"entrant_ids": ["ann", "eve"]}, headers=H)
        assert response.status_code == 200
        assert sid not in response.text and "evidence_digest" not in response.text
        data = response.json()["preview"]
        assert data["trace_basis"] == "references-only" and data["policy_digest"] == c.digest(policy)
        return data

    assert preview()["rows"][1]["awaiting_result"] == 1
    previous = []
    for index, (reason, status) in enumerate([("initial", "infra_error"), ("infrastructure_correction", "passed"),
                                              ("reverification", "failed"), ("reverification", "passed")]):
        now = 116 + 5 * index
        head = p.read(store, ledger, key)["head"]
        identity = q.job_id(sid, head)
        hold = b.hold(store, sid, q.hold_key(identity), identity, 0, at=now, lease_sec=50)
        auth = {"worker_id": "worker", "destination_id": "approved_host", "deployment_digest": "sha256:" + "a" * 64,
                "artifact_ref": "scoped_blob", "hold_id": hold["hold_id"], "expires_at": 155}
        job = q.create(store, ledger, key, expected_head=head, reason=reason, authorization=auth, at=now)
        lease = f"lease-{index}"
        q.start(store, identity, worker_id="worker", grant_id=job["grant"]["id"], lease_id=lease, at=now, lease_sec=15)
        delivery = report(job, status)
        for _ in range(2):
            q.accept(store, identity, delivery, worker_id="worker", lease_id=lease, at=now + 1)
            q.publish(store, identity, at=now + 2)
        journal = p.read(store, ledger, key)
        assert journal["records"][:-1] == previous and len(journal["records"]) == index + 1
        previous = journal["records"]
        data = preview()
        eve = next(row for row in data["rows"] if row["entrant_id"] == "eve")
        assert eve["rank"] == (1 if status == "passed" else 2)
        for counts in (eve, eve["tasks"][0]):
            assert counts["started"] == counts["denominator"] == counts["accepted_submissions"] == 1
            assert counts["infra_errors"] == int(status == "infra_error")
            assert counts["failed"] == int(status == "failed")
            assert counts["revised_starts"] == counts["corrected_starts"] == int(index > 0)
            assert counts["rechecked_starts"] == counts["changed_verdict_starts"] == int(index > 1)
    assert preview() == data
