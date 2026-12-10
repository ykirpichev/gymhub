"""Keyboard and request-race coverage for the admin Arena preview, with real ranking output."""
import json
import os
import subprocess
from pathlib import Path

import pytest

from gymhub.envtasks.benchmarks import editions, ranking
from gymhub.store import SqliteStore
from tests.test_benchmark_routes import seed
from tests.test_ui import _playwright_ready

REPO = Path(__file__).resolve().parents[1]


def test_arena_preview_keyboard_evidence_and_stale_responses(tmp_path):
    reason = _playwright_ready()
    if reason:
        if os.environ.get("GYMHUB_UI_CHECKS") == "required":
            pytest.fail(reason)
        pytest.skip(reason)
    store = SqliteStore(tmp_path / "arena.db")
    seed(store)
    record = store.get(editions.EDITIONS, "round")
    fixture = tmp_path / "preview.json"
    fixture.write_text(json.dumps({
        "page": {"editions": [{key: record[key] for key in ("id", "state", "policy", "policy_digest")}],
                 "next": {"id": "round", "scope": "a"*64}, "consistency": "per-page", "execution_enabled": False, "unreadable": 0},
        "preview": ranking.standings(store, "round", ["ann", "eve", "empty"]),
    }))
    result = subprocess.run(["node", str(REPO / "tests/ui/check_arena_preview.cjs"),
                             str(REPO / "gymhub/board/static"), str(fixture)],
                            cwd=REPO, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout.strip().splitlines()[-1])["checked"] == [1000, 390]
