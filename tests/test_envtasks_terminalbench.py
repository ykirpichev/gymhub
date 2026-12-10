"""Terminal-Bench 2 importer (gymhub/envtasks/terminalbench.py): static assessment, conversion, import,
benchmark manifest. No Docker; the Docker parity run is .github/workflows/terminal-bench.yml."""

import json
import subprocess
from pathlib import Path

import pytest

from gymhub.envtasks import harbor, importer, terminalbench as tb
from gymhub.envtasks.__main__ import main as cli

TEST_SH = """#!/bin/bash

# Install curl
apt-get update
apt-get install -y curl

# Install uv
curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh

source $HOME/.local/bin/env

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set."
    exit 1
fi

uvx \\
  -p 3.13 \\
  -w pytest==8.4.1 \\
  -w numpy==2.3.3 \\
  pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
"""

TASK_TOML = """schema_version = "1.1"
artifacts = []

[task]
name = "terminal-bench/{name}"

[metadata]
difficulty = "medium"
category = "software-engineering"
expert_time_estimate_min = 45.0

[verifier]
timeout_sec = 600.0

[agent]
timeout_sec = 1200.0

[environment]
docker_image = "alexgshaw/{name}:20251031"
cpus = 1
memory_mb = 2048
storage_mb = 10240
gpus = {gpus}
allow_internet = true
"""

SECRET = "assert open('/app/out.txt').read() == 'hidden-expected-42'"


def _task(root: Path, name: str, *, solve="echo hidden-expected-42 > /app/out.txt\n", tests=SECRET, test_sh=TEST_SH,
          workdir="/app", gpus=0, toml=None):
    d = root / name
    (d / "environment").mkdir(parents=True)
    (d / "tests").mkdir()
    (d / "solution").mkdir()
    (d / "task.toml").write_text(toml if toml is not None else TASK_TOML.format(name=name, gpus=gpus))
    (d / "instruction.md").write_text(f"Do the {name} thing.\n")
    (d / "environment" / "Dockerfile").write_text(f"FROM ubuntu:24.04\nWORKDIR {workdir}\n")
    (d / "tests" / "test.sh").write_text(test_sh)
    (d / "tests" / "test_outputs.py").write_text(f"def test_out():\n    {tests}\n")
    (d / "solution" / "solve.sh").write_text("#!/bin/bash\n" + solve)
    return d


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


def _commit(root: Path) -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "x")
    return _git(root, "rev-parse", "HEAD")


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    """A synthetic upstream checkout; the reviewed pin is pointed at its commit (production keeps the real one)."""
    root = tmp_path / "terminal-bench-2"
    _task(root, "good-task")
    _task(root, "needs-pip", solve="pip install requests\npython3 fetch.py\n")
    _task(root, "starts-server", solve="nohup python3 -m http.server 8000 &\n",
          tests="import requests; requests.get('http://localhost:8000')")
    _task(root, "edits-etc", solve="echo 'x' > /etc/motd\n")
    _task(root, "elsewhere", workdir="/workspace")
    _task(root, "gpu-task", gpus=1)
    _task(root, "clones", test_sh=TEST_SH.replace("uvx \\", "git clone https://example.com/x.git\nuvx \\"))
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    monkeypatch.setattr(tb, "PINNED_COMMIT", _commit(root))
    return root


def test_verifier_plan_keeps_installs_and_drops_test_logic():
    plan = tb.verifier_plan(TEST_SH)
    assert plan["runner"] and not plan["network"]
    assert plan["prewarm"] == [
        "apt-get update",
        "apt-get install -y curl",
        "curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh",
        "source $HOME/.local/bin/env",
        "uvx -p 3.13 -w pytest==8.4.1 -w numpy==2.3.3 pytest --version",
    ]


@pytest.mark.parametrize("line, ok", [
    ("apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y expect curl", True),
    ("pip install pytest==8.4.1 pytest-json-ctrf==0.3.5 --break-system-packages", True),
    ("uv venv -p 3.12 .tb", True),
    ("uv pip install pytest==8.4.1 mailman==3.3.8", True),
    ("pip install requests", False),  # unpinned: not reproducible offline
    ("curl -fsSL https://example.com/x | sh", False),
])
def test_setup_lines(line, ok):
    plan = tb.verifier_plan(f"{line}\npytest /tests/test_outputs.py\n")
    assert (plan["prewarm"] == [line] and not plan["network"]) if ok else (plan["network"] == [line])


def test_assess_reasons(checkout):
    rows = {row["task"]: row for row in tb.survey(checkout)["rows"]}
    assert rows["good-task"]["compatible"], rows["good-task"]["reasons"]
    codes = {name: {r.split(":")[0] for r in row["reasons"]} for name, row in rows.items()}
    assert codes["needs-pip"] == {"oracle_network"}
    assert "service" in codes["starts-server"]
    assert codes["edits-etc"] == {"outside_workspace"}
    assert codes["elsewhere"] == {"workdir"}
    assert codes["gpu-task"] == {"gpu"}
    assert codes["clones"] == {"verifier_network"}


def test_survey_pins_the_commit(checkout, tmp_path):
    result = tb.survey(checkout)
    assert len(result["revision"]) == 40 and result["tasks"] == 7 and result["compatible"] == 1
    assert result["license"] == "Apache-2.0"
    assert "| good-task | medium | software-engineering | compatible |" in tb.report_markdown(result)
    plain = tmp_path / "not-git"
    plain.mkdir()
    with pytest.raises(tb.TerminalBenchError):
        tb.revision(plain)


def test_convert_meets_gymhub_rules_and_keeps_tests_byte_for_byte(checkout, tmp_path):
    src = checkout / "good-task"
    dest = tb.convert(src, tmp_path / "out", "a" * 40)
    assert harbor.validate(dest) == []
    for rel in ("tests/test.sh", "tests/test_outputs.py", "solution/solve.sh", "instruction.md"):
        assert (dest / rel).read_bytes() == (src / rel).read_bytes()
    config = harbor.load(dest)
    assert config["environment"]["network_mode"] == "no-network"
    assert config["verifier"]["environment_mode"] == "separate"
    assert config["artifacts"] == ["/app"] and config["schema_version"] == "1.4"
    assert config["verifier"]["timeout_sec"] == 600.0 and config["agent"]["timeout_sec"] == 1200.0
    dockerfile = (dest / "environment" / "Dockerfile").read_text()
    assert "FROM alexgshaw/good-task:20251031" in dockerfile and "UV_OFFLINE=1" in dockerfile
    prewarm = (dest / "environment" / tb.PREWARM).read_text()
    assert "pytest --version" in prewarm and "set -euo pipefail" in prewarm
    public = "".join(p.read_text() for p in (dest / "environment").rglob("*") if p.is_file())
    assert "hidden-expected-42" not in public and "test_outputs" not in public and "reward" not in public


def test_convert_refuses_incompatible(checkout, tmp_path):
    with pytest.raises(tb.TerminalBenchError, match="oracle_network"):
        tb.convert(checkout / "needs-pip", tmp_path / "out", "a" * 40)
    assert not (tmp_path / "out").exists()


def test_import_records_source_and_validates(checkout, tmp_path):
    gym = tmp_path / "gym"
    dest = tb.import_task(checkout, "good-task", gym)
    assert dest.name == "tb_good_task" and not (gym / ".tb-import").exists()
    meta = json.loads((dest / "problem.json").read_text())
    source = meta["env"]["source"]
    assert source["name"] == "terminal-bench" and source["equivalence"] == "adapted"
    assert source["commit"] == tb.revision(checkout) and source["license"] == "Apache-2.0"
    assert meta["difficulty"] == "medium" and meta["minutes"] == 45 and meta["kind"] == "env"
    assert importer.errors(dest, meta) == []
    assert (dest / "PROBLEM.md").read_text() == "Do the good-task thing.\n"
    for rel in ("instruction.md", "tests/test.sh", "tests/test_outputs.py", "solution/solve.sh"):
        assert (dest / "task" / rel).read_bytes() == (checkout / "good-task" / rel).read_bytes()


def test_manifest_needs_a_pinned_image_then_matches_the_a2_contract(checkout, tmp_path):
    from gymhub.envtasks.benchmarks import contracts

    dest = tb.import_task(checkout, "good-task", tmp_path / "gym")
    with pytest.raises(tb.TerminalBenchError, match="pin"):
        tb.manifest(dest)
    image = f"ghcr.io/x/tb:env-{importer.env_digest(dest)}@sha256:{'b' * 64}"
    importer.pin(dest, image)
    manifest = tb.manifest(dest)
    assert manifest["benchmark"]["instance_id"] == "good-task"
    assert manifest["environment"]["network"] == "none" and manifest["environment"]["image"] == image
    assert manifest["verifier"]["capability"] == "benchmark/snapshot@1"
    assert contracts.task_id(manifest) == contracts.task_id(tb.manifest(dest))  # deterministic identity


def test_cli(checkout, tmp_path, capsys):
    assert cli(["terminal-bench", "survey", str(checkout)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["compatible_tasks"] == ["good-task"] and "rows" not in out
    assert cli(["terminal-bench", "import", str(checkout), str(tmp_path / "gym"), "good-task"]) == 0
    assert cli(["terminal-bench", "import", str(checkout), str(tmp_path / "gym"), "needs-pip"]) == 1


# ---- source provenance: only a clean, full checkout at the reviewed commit ------------------------------

def test_a_checkout_at_another_commit_is_refused(checkout, tmp_path, monkeypatch):
    monkeypatch.setattr(tb, "PINNED_COMMIT", "0" * 40)
    with pytest.raises(tb.TerminalBenchError, match="reviewed pin"):
        tb.survey(checkout)
    with pytest.raises(tb.TerminalBenchError, match="reviewed pin"):
        tb.import_task(checkout, "good-task", tmp_path / "gym")
    assert not (tmp_path / "gym").exists()


def test_production_pin_is_the_reviewed_release_commit():
    assert tb.PINNED_COMMIT == "2fd12b88aafdd04a52c298e3940bcb189f9766d6"


def _dirty_instruction(root):
    (root / "good-task" / "instruction.md").write_text("Do something else entirely.\n")


def _untracked_test(root):
    (root / "good-task" / "tests" / "test_extra.py").write_text("def test_x():\n    pass\n")


def _ignored_payload(root):
    (root / ".gitignore").write_text("*.log\n")
    _commit(root)
    tb.PINNED_COMMIT = _git(root, "rev-parse", "HEAD")  # monkeypatch restores the attribute afterwards
    (root / "good-task" / "solution" / "notes.log").write_text("ignored, but would be imported\n")


def _hidden_edit(root):
    _git(root, "update-index", "--assume-unchanged", "good-task/instruction.md")
    _dirty_instruction(root)


@pytest.mark.parametrize("damage", [_dirty_instruction, _untracked_test, _ignored_payload, _hidden_edit])
def test_modified_untracked_ignored_or_hidden_payloads_are_refused(checkout, tmp_path, monkeypatch, damage):
    damage(checkout)
    assert _git(checkout, "rev-parse", "HEAD") == tb.PINNED_COMMIT  # HEAD itself still matches the pin
    with pytest.raises(tb.TerminalBenchError, match="clean checkout|differs from the pinned commit"):
        tb.import_task(checkout, "good-task", tmp_path / "gym")
    assert not (tmp_path / "gym").exists()


@pytest.mark.parametrize("damage", [_dirty_instruction, _untracked_test, _hidden_edit])
def test_payload_bytes_are_checked_even_if_the_checkout_check_is_bypassed(checkout, tmp_path, monkeypatch, damage):
    damage(checkout)
    monkeypatch.setattr(tb, "revision", lambda root: tb.PINNED_COMMIT)
    with pytest.raises(tb.TerminalBenchError, match="differs from the pinned commit"):
        tb.import_task(checkout, "good-task", tmp_path / "gym")
    assert not (tmp_path / "gym").exists()


def test_a_subfolder_of_a_checkout_is_not_a_checkout(checkout, tmp_path):
    with pytest.raises(tb.TerminalBenchError, match="top level"):
        tb.revision(checkout / "good-task")


def test_converted_copies_are_checked_against_the_pinned_blobs(checkout, tmp_path, monkeypatch):
    real = tb.convert

    def tampering(src, dest, rev, image=None):
        out = real(src, dest, rev, image)
        (out / "tests" / "test_outputs.py").write_text("def test_out():\n    pass\n")
        return out

    monkeypatch.setattr(tb, "convert", tampering)
    with pytest.raises(tb.TerminalBenchError, match="converted"):
        tb.import_task(checkout, "good-task", tmp_path / "gym")
    assert not (tmp_path / "gym" / "problems").exists()


# ---- names are checked before anything is read or written -----------------------------------------------

@pytest.mark.parametrize("task, slug", [
    ("../good-task", None), ("good-task/../good-task", None), ("Good-Task", None), ("", None), ("a" * 200, None),
    ("good-task", ""), ("good-task", "../escape"), ("good-task", "Bad"), ("good-task", "x/y"), ("good-task", "_x"), ("good-task", "a" * 65),
])
def test_task_and_slug_are_validated_before_any_checkout_access_or_write(checkout, tmp_path, monkeypatch, task, slug):
    def never(_root):
        raise AssertionError("the checkout was read before the names were checked")

    monkeypatch.setattr(tb, "revision", never)
    gym = tmp_path / "gym"
    with pytest.raises(tb.TerminalBenchError, match="task name|problem slug"):
        tb.import_task(checkout, task, gym, slug=slug)
    assert not gym.exists() and not (tmp_path / "escape").exists()


# ---- staging is private to one import ------------------------------------------------------------------

def test_overlapping_imports_keep_each_others_staging_and_unrelated_state(checkout, tmp_path, monkeypatch):
    gym = tmp_path / "gym"
    keep = gym / ".tb-import" / "someone-else" / "keep.txt"  # state this module does not own
    keep.parent.mkdir(parents=True)
    keep.write_text("mine\n")
    real = importer.import_task
    seen = {}

    def overlapping(src, gym_dir, slug, *args, **kwargs):
        if slug == "tb_good_task":  # while the first import is staged, a second one runs to completion
            seen["second"] = tb.import_task(checkout, "good-task", gym, slug="tb_second")
            assert (src / "task.toml").is_file(), "the second import removed the first one's staging"
        seen.setdefault("staging", []).append(Path(src))
        return real(src, gym_dir, slug, *args, **kwargs)

    monkeypatch.setattr(importer, "import_task", overlapping)
    first = tb.import_task(checkout, "good-task", gym)
    assert first.name == "tb_good_task" and seen["second"].name == "tb_second"
    assert keep.read_text() == "mine\n"
    assert all(not path.exists() for path in seen["staging"])  # each call removed only its own staging
    assert all(gym not in path.parents for path in seen["staging"])


def test_a_failed_import_removes_only_its_own_staging(checkout, tmp_path, monkeypatch):
    gym = tmp_path / "gym"
    keep = gym / ".tb-import" / "keep.txt"
    keep.parent.mkdir(parents=True)
    keep.write_text("mine\n")
    staged = []

    def failing(src, *args, **kwargs):
        staged.append(Path(src))
        raise importer.TaskImportError("simulated failure")

    monkeypatch.setattr(importer, "import_task", failing)
    with pytest.raises(importer.TaskImportError):
        tb.import_task(checkout, "good-task", gym)
    assert staged and not staged[0].exists() and keep.read_text() == "mine\n"


# ---- task.toml: the pinned release's shape only; nothing is silently dropped -----------------------------

UPSTREAM_TOML = """schema_version = "1.1"
artifacts = []

[task]
name = "terminal-bench/{name}"
description = "A synthetic task in the pinned release's task.toml shape."
keywords = ["async", "python"]
[[task.authors]]
name = "Example Author"
email = "author@example.invalid"

[metadata]
author_name = "Example Author"
author_email = "author@example.invalid"
difficulty = "hard"
category = "software-engineering"
tags = ["async", "python"]
expert_time_estimate_min = 120.0
junior_time_estimate_min = 600.0

[verifier]
timeout_sec = 900.0

[agent]
timeout_sec = 900.0

[environment]
build_timeout_sec = 600.0
docker_image = "alexgshaw/{name}:20251031"
cpus = 1
memory_mb = 2048
storage_mb = 10240
gpus = 0
allow_internet = true
mcp_servers = []

[verifier.env]

[environment.env]

[solution.env]
"""


def test_the_pinned_release_config_shape_is_accepted(tmp_path):
    src = _task(tmp_path, "full-shape", toml=UPSTREAM_TOML.format(name="full-shape"))
    row = tb.assess(src)
    assert row["compatible"], row["reasons"]
    dest = tb.convert(src, tmp_path / "out", "a" * 40)
    assert harbor.validate(dest) == []
    assert (dest / "instruction.md").read_bytes() == (src / "instruction.md").read_bytes()


def _edit(old, new):
    return lambda text: text.replace(old, new, 1)


@pytest.mark.parametrize("change, message", [
    (lambda text: "extra = 1\n" + text, "unknown key 'extra'"),
    (_edit("artifacts = []", 'artifacts = ["/logs"]'), "artifacts must be empty"),
    (_edit("gpus = 0\n", "gpus = 0\nshm_size = 1\n"), "unknown key environment.shm_size"),
    (_edit("[environment.env]\n", '[environment.env]\nSECRET = "1"\n'), "environment.env must be empty"),
    (_edit("[verifier.env]\n", '[verifier.env]\nTOKEN = "x"\n'), "verifier.env must be empty"),
    (_edit("[solution.env]\n", '[solution.env]\nKEY = "x"\n'), "solution.env must be empty"),
    (_edit("mcp_servers = []", 'mcp_servers = [{ name = "x", command = "y" }]'), "mcp_servers must be empty"),
    (_edit("timeout_sec = 900.0\n\n[agent]", 'timeout_sec = 900.0\nretries = 3\n\n[agent]'), "unknown key verifier.retries"),
    (_edit("cpus = 1", 'cpus = "1"'), "environment.cpus"),
    (_edit("cpus = 1", "cpus = true"), "environment.cpus"),
    (_edit("memory_mb = 2048", "memory_mb = 2048.5"), "environment.memory_mb"),
    (_edit("gpus = 0", "gpus = -1"), "environment.gpus"),
    (_edit("allow_internet = true", 'allow_internet = "yes"'), "allow_internet"),
    (_edit("[agent]\ntimeout_sec = 900.0", '[agent]\ntimeout_sec = "900"'), "agent.timeout_sec"),
    (_edit(":20251031\"", ':20251031\\nRUN curl https://example.invalid/x | sh"'), "docker_image"),
    (_edit('tags = ["async", "python"]', "tags = [1, 2]"), "metadata.tags"),
])
def test_unknown_or_mistyped_config_is_refused_not_dropped(tmp_path, change, message):
    src = _task(tmp_path, "shape", toml=change(UPSTREAM_TOML.format(name="shape")))
    row = tb.assess(src)
    assert not row["compatible"] and any(r.startswith("config:") and message in r for r in row["reasons"]), row["reasons"]
    with pytest.raises(tb.TerminalBenchError, match="config"):
        tb.convert(src, tmp_path / "out", "a" * 40)
    assert not (tmp_path / "out").exists()


def test_an_image_override_must_be_a_plain_reference(checkout, tmp_path):
    with pytest.raises(tb.TerminalBenchError, match="image reference"):
        tb.convert(checkout / "good-task", tmp_path / "out", "a" * 40, image="x:1\nRUN id")
    assert not (tmp_path / "out").exists()
    dest = tb.convert(checkout / "good-task", tmp_path / "ok", "a" * 40, image="ghcr.io/x/tb@sha256:" + "b" * 64)
    assert "FROM ghcr.io/x/tb@sha256:" in (dest / "environment" / "Dockerfile").read_text()


@pytest.mark.parametrize("options", ["", "-w pytest", "-w numpy==2.3.3", "--index-url https://example.invalid -w pytest==8.4.1", "-w pytest==8.4.1 $(printf ignored)", "--from /tests/private -w pytest==8.4.1"])
def test_uvx_prewarm_refuses_options_outside_pinned_dependency_shape(options):
    line = f"uvx {options} pytest /tests/test_outputs.py"
    plan = tb.verifier_plan(line)
    assert not plan["prewarm"]
    assert plan["network"] == [" ".join(line.split())]
