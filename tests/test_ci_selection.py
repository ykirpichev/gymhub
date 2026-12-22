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
        "tests/test_store_firestore.py": "",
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
    assert not result["docker"]
    pool = ci.plan(ci.affected(["pool/db.py"]))
    assert pool["postgres"]["files"] == "tests/test_pool.py"
    assert not pool["firestore"]["files"]
    assert not pool["docker"]
    checks = ci.plan(ci.affected(["tests/test_store_firestore.py", "tests/test_envtasks_verify.py"]))
    assert checks["firestore"]["files"] == "tests/test_store_firestore.py"
    assert not checks["postgres"]["files"]
    assert checks["docker"]


@pytest.mark.parametrize("path", ["pyproject.toml", "tests/conftest.py", "tests/deleted.py", "unknown.txt"])
def test_uncertain_changes_run_everything(repo, path):
    assert ci.affected([path, "tests/test_other.py"]) is None


def test_main_and_unavailable_base_use_complete_matrices(repo, monkeypatch):
    full = ci.for_base("")
    assert full["pytest"]["files"] == "tests"
    assert full["pytest"]["shards"] == [f"{n}/8" for n in range(1, 9)]
    assert len(full["postgres"]["shards"]) == 2 and len(full["firestore"]["shards"]) == 1
    assert full["docker"]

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


def test_firestore_workflow_starts_for_the_store_and_its_tests():
    yaml = pytest.importorskip("yaml")
    from pathlib import Path
    workflow = Path(ci.__file__).parents[1] / ".github/workflows/firestore.yml"
    paths = yaml.safe_load(workflow.read_text())[True]["pull_request"]["paths"]
    assert {"gymhub/store.py", *(f"tests/test_{name}.py" for name in ci.FIRESTORE)} <= set(paths)
