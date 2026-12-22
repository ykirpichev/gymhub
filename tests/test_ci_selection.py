"""Exercise CI selection with a tiny import graph independent of the current test inventory."""

import subprocess

import pytest

from tests import ci_selection as ci


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    sources = {
        "gymhub/board/data.py": "def f(): pass",
        "gymhub/board/feature.py": "from . import data",
        "gymhub/board/static/page.js": "",
        "gymhub/board/app.py": "from . import seo",
        "gymhub/board/seo.py": "",
        "gymhub/board/service.py": "from gymhub.board.app import store",
        "tests/test_board.py": "import gymhub.board.app",
        "tests/test_service.py": "from gymhub.board import service",
        "tests/test_feature.py": "from gymhub.board import feature",
        "tests/test_consumer.py": "def test_it():\n    from tests.test_feature import feature",
        "tests/test_other.py": "def test_other(): pass",
        "tests/test_ui.py": 'def test_page(): run("ui/check_page.cjs")',
        "tests/ui/check_page.cjs": "",
        "tests/conftest.py": "",
        "tests/test_pool.py": "",
        "tests/test_benchmark_firestore.py": "",
        "tests/test_native_verifier_docker.py": "",
        "tests/test_envtasks_verify.py": "",
        "pool/db.py": "",
        "pyproject.toml": "",
    }
    for name, source in sources.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    return tmp_path


def test_transitive_imports_and_edited_tests(repo):
    assert ci.affected(["gymhub/board/data.py"]) == {"feature", "consumer"}
    assert ci.affected(["tests/test_feature.py", "README.md"]) == {"feature", "consumer"}
    assert ci.affected(["tests/test_other.py"]) == {"other"}
    assert ci.affected(["tests/test_other.py", "tests/test_consumer.py"]) == {"other", "consumer"}
    assert ci.affected(["tests/test_other.py", "tests/test-counts.json", "tests/durations.json"]) == {"other"}


def test_route_changes_reach_board_and_browser_without_crossing_the_store_cycle(repo):
    assert ci.affected(["gymhub/board/seo.py"]) == {"board", "ui"}
    assert ci.affected(["gymhub/board/app.py"]) == {"board", "ui", "service"}


def test_scripts_and_shared_assets(repo):
    script = "tests/ui/check_page.cjs"
    result = ci.plan(ci.affected([script]))
    assert result["pytest"] == {"files": "tests/test_ui.py::test_page", "shards": ["1/1"], "full": False}
    assert ci.affected([script, "tests/test_ui.py"]) == {"ui"}
    assert ci.affected(["gymhub/board/static/page.js"]) == {"ui"}


def test_a_course_change_runs_the_tests_that_name_it(repo):
    files = {
        "gymhub/curricula/rust.gym.md": "", "gymhub/curricula/brand-new.gym.md": "",
        "tests/test_rust_course.py": 'from gymhub import courses\nCOURSE = courses.courses(only=["rust"])',
        "tests/test_cpp_course.py": 'from gymhub import courses\nCOURSE = courses.courses(only=["cpp"])',
        "tests/test_langs.py": 'LANGS = ["rust", "cpp"]',  # names "rust" but loads no course
        "tests/test_course_stories.py": 'ROOT = "gymhub/curricula"',
    }
    for name, source in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(source)
    assert ci.affected(["gymhub/curricula/rust.gym.md"]) == {"rust_course", "course_stories"}
    assert ci.affected(["gymhub/curricula/brand-new.gym.md"]) == {"course_stories"}
    # A removed course, or a course beside an uncertain change, still runs everything.
    assert ci.affected(["gymhub/curricula/gone.gym.md"]) is None
    assert ci.affected(["gymhub/curricula/rust.gym.md", "pyproject.toml"]) is None


def test_unrelated_suites_stay_idle(repo):
    result = ci.plan(ci.affected(["docs/changes.md", "README.md"]))
    assert all(not result[group]["files"] for group in ("pytest", "firestore", "postgres"))
    assert not any(result[group] for group in ("native", "bounded", "docker"))
    pool = ci.plan(ci.affected(["pool/db.py"]))
    assert pool["postgres"]["files"] == "tests/test_pool.py"
    assert not pool["firestore"]["files"]
    assert not pool["native"] and not pool["docker"]
    checks = ci.plan(ci.affected(["tests/test_benchmark_firestore.py", "tests/test_envtasks_verify.py",
                                  "tests/test_native_verifier_docker.py"]))
    assert checks["firestore"]["files"] == "tests/test_benchmark_firestore.py"
    assert not checks["postgres"]["files"]
    assert checks["native"] and checks["docker"] and not checks["bounded"]


@pytest.mark.parametrize("path", ["pyproject.toml", "tests/conftest.py", "tests/deleted.py", "unknown.txt"])
def test_uncertain_changes_run_everything(repo, path):
    assert ci.affected([path, "tests/test_other.py"]) is None


def test_main_and_unavailable_base_use_complete_matrices(repo, monkeypatch):
    full = ci.for_base("")
    assert full["pytest"]["files"] == "tests"
    assert full["pytest"]["shards"] == [f"{n}/8" for n in range(1, 9)]
    assert len(full["postgres"]["shards"]) == 2 and len(full["firestore"]["shards"]) == 6
    assert full["native"] and full["bounded"] and full["docker"]

    def fail(command):
        raise subprocess.CalledProcessError(128, command)

    monkeypatch.setattr(subprocess, "check_output", fail)
    assert ci.for_base("missing") == ci.plan(None)  # a pull request whose diff is unreadable


def test_diff_uses_whole_pr_and_nul_delimiters(repo, monkeypatch):
    def diff(command):
        assert command[-3:] == ["base", "HEAD", "--"]
        assert "--no-renames" in command and "-z" in command
        return b"docs/with spaces.md\0tests/test_other.py\0"

    monkeypatch.setattr(subprocess, "check_output", diff)
    assert ci.for_base("base") == ci.plan({"other"})
    (repo / "tests/test_other.py").write_text("broken import !")
    assert ci.for_base("base") == ci.plan(None)


def test_arena_runs_only_when_arena_changes(repo, monkeypatch):
    for name in ("tests/test_benchmark_budgets.py", "tests/test_arena_preview_ui.py",
                 "gymhub/envtasks/benchmarks/budgets.py"):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("")
    changed = []
    monkeypatch.setattr(subprocess, "check_output", lambda command: "\0".join(changed).encode())

    changed[:] = ["pyproject.toml"]
    full = ci.for_base("base")
    files = full["pytest"]["files"].split()
    assert full["pytest"]["full"] and "tests/test_other.py" in files
    assert not any("benchmark_" in f or "native_" in f or "arena_" in f for f in files)
    assert not full["firestore"]["files"] and not full["native"] and not full["bounded"]
    assert full["docker"] and full["postgres"]["files"] == "tests/test_pool.py"

    changed[:] = ["tests/test_other.py", "tests/test_benchmark_firestore.py"]
    assert ci.for_base("base") == ci.plan({"other", "benchmark_firestore"})
    changed[:] = ["gymhub/envtasks/benchmarks/budgets.py", "pyproject.toml"]
    assert ci.for_base("base") == ci.plan(None)
    changed[:] = ["tests/test_other.py"]
    assert not ci.for_base("base")["pytest"]["full"]


@pytest.mark.parametrize("path", ["gyms.lock", "tests/fixtures/benchmarks/native-current.json"])
def test_native_task_ids_checked_on_pin_or_fixture_change(repo, monkeypatch, path):
    monkeypatch.setattr(subprocess, "check_output", lambda command: path.encode())
    plan = ci.for_base("base")
    assert "tests/test_benchmark_native.py" in plan["pytest"]["files"].split()
    assert plan["pytest"]["full"] and not plan["native"] and not plan["bounded"]


def test_firestore_workflow_starts_for_every_arena_path():
    yaml = pytest.importorskip("yaml")
    from pathlib import Path
    workflow = Path(ci.__file__).parents[1] / ".github/workflows/benchmark-firestore.yml"
    paths = yaml.safe_load(workflow.read_text())[True]["pull_request"]["paths"]
    for prefix in ci.ARENA_PATHS:
        pattern = prefix + ("**" if prefix.endswith("/") else "" if "." in prefix.rsplit("/", 1)[-1] else "*")
        assert pattern in paths, pattern
