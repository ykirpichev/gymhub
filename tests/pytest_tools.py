"""Optional local test tools. Never install or download anything during pytest."""

import hashlib
from importlib.util import find_spec
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import pytest


CACHE = Path(__file__).resolve().parents[1] / ".cache"
JAVA = CACHE / "pytest-java/jdk4py/java-runtime/bin/java"
EMULATOR = CACHE / "cloud-firestore-emulator-v1.23.0.jar"
# firebase-tools 16.0.1, lib/emulator/downloadableEmulatorInfo.json
SHA256 = "05fc86a1b77fd2c2cb145b54a23755a48fdd990699aff2916b8d560bff55867a"


def configure(config):
    env = pytest.MonkeyPatch()
    config.add_cleanup(env.undo)
    # The venv's console scripts may not be on PATH when invoked as .venv/bin/pytest.
    for folder in (Path(sys.executable).parent, CACHE / "go-course-tools/go/bin"):
        if folder.is_dir() and str(folder) not in os.get_exec_path():
            env.setenv("PATH", os.environ["PATH"] + os.pathsep + str(folder))
    modules = CACHE / "pytest-pw/node_modules"
    if modules.is_dir() and not os.environ.get("NODE_PATH"):
        env.setenv("NODE_PATH", str(modules))

    checkout = CACHE / "pytest-swebench"
    if (checkout / ".git").is_dir() and find_spec("swebench") and not os.environ.get("GYMHUB_SWEBENCH_CHECKOUT"):
        env.setenv("GYMHUB_SWEBENCH_CHECKOUT", str(checkout))
        env.setenv("HF_HUB_OFFLINE", "1")
        env.setenv("HF_DATASETS_OFFLINE", "1")

    if os.environ.get("FIRESTORE_EMULATOR_HOST") or not (JAVA.is_file() and EMULATOR.is_file()):
        return
    if not any(Path(arg).name == "tests" or "test_benchmark_" in arg for arg in config.args):
        return
    # Workers use Firestore in-process and exec fresh CLI interpreters.
    # gRPC's fork handlers can write diagnostics to the child's stderr on macOS.
    if sys.platform == "darwin" and "GRPC_ENABLE_FORK_SUPPORT" not in os.environ:
        env.setenv("GRPC_ENABLE_FORK_SUPPORT", "0")
    digest = hashlib.sha256()
    with EMULATOR.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != SHA256:
        raise pytest.UsageError(f"Unexpected Firestore emulator checksum: {EMULATOR}")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        host, port = sock.getsockname()
    log = CACHE / f"pytest-firestore-{os.getpid()}.log"
    with log.open("w") as output:
        process = subprocess.Popen([
            str(JAVA), "-Xmx512m", "-XX:ActiveProcessorCount=4", "-jar", str(EMULATOR),
            "--host", host, "--port", str(port), "--project_id", "demo-gymhub-tests",
        ], stdout=output, stderr=subprocess.STDOUT)

    ready = False

    def stop():
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        if ready:
            log.unlink(missing_ok=True)

    config.add_cleanup(stop)
    deadline = time.monotonic() + 20
    while process.poll() is None and time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.5):
                ready = True
                env.setenv("FIRESTORE_EMULATOR_HOST", f"{host}:{port}")
                return
        except OSError:
            time.sleep(0.1)
    raise pytest.UsageError(f"Local Firestore emulator did not start. See {log}")
