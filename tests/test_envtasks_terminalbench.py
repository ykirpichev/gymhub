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
          workdir="/app", gpus=0):
    d = root / name
    (d / "environment").mkdir(parents=True)
    (d / "tests").mkdir()
    (d / "solution").mkdir()
    (d / "task.toml").write_text(TASK_TOML.format(name=name, gpus=gpus))
    (d / "instruction.md").write_text(f"Do the {name} thing.\n")
    (d / "environment" / "Dockerfile").write_text(f"FROM ubuntu:24.04\nWORKDIR {workdir}\n")
    (d / "tests" / "test.sh").write_text(test_sh)
    (d / "tests" / "test_outputs.py").write_text(f"def test_out():\n    {tests}\n")
    (d / "solution" / "solve.sh").write_text("#!/bin/bash\n" + solve)
    return d


@pytest.fixture
def checkout(tmp_path):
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
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"], check=True)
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
