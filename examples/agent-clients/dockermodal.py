"""A stand-in for the `modal` package that runs each "sandbox" as a local Docker container, so the task
host (gymhub/envtasks/modalhost.py) runs unchanged with no Modal account and no spend.

Only what modalhost uses: App.lookup, Image.from_registry, Sandbox.create / from_id / exec / filesystem /
poll / terminate / tunnels, OutboundPolicy / OutboundRoute. Containers run with no network
(`--network none`), like Modal's blocked egress. The terminal (ttyd) is not started: agents work
through the MCP tools, not the terminal, so `tunnels` returns a placeholder link.

    import dockermodal; dockermodal.install(images={pinned_ref: local_tag})   # before modalhost is used

`images` maps a pinned image to a local tag (built from the task's environment/ when the registry
cannot be reached); without an entry the pinned image itself is used (docker pulls it).
"""

from __future__ import annotations

import re
import secrets
import subprocess
import sys
import types

RUN_LABEL = "gymhub.check=" + secrets.token_hex(16)
IMAGES: dict[str, str] = {}
MADE: list[str] = []  # every container started, so a run can remove them at the end
KEEP = ("sh", "-c", "trap 'exit 0' TERM; while :; do sleep 1; done")


def _docker(*args, data: bytes | None = None, timeout: float | None = 120) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *args], input=data, capture_output=True, timeout=timeout)


class _Stream:
    def __init__(self, text: str):
        self.text = text

    def read(self) -> str:
        return self.text


class _Process:
    def __init__(self, cid: str, args: tuple, timeout: float | None):
        try:
            done = _docker("exec", cid, *args, timeout=timeout)
            self.code, out = done.returncode, done.stdout
        except subprocess.TimeoutExpired as exc:
            self.code, out = -1, exc.stdout or b""
        self.stdout = _Stream(out.decode("utf-8", "replace"))

    def wait(self) -> int:
        return self.code


class _Files:
    def __init__(self, cid: str):
        self.cid = cid

    def write_bytes(self, data: bytes, path: str) -> None:
        done = _docker("exec", "-i", self.cid, "sh", "-c", 'cat > "$1"', "sh", path, data=bytes(data))
        if done.returncode:
            raise OSError(f"write {path}: {done.stderr.decode(errors='replace')}")

    def read_bytes(self, path: str) -> bytes:
        done = _docker("exec", self.cid, "cat", path)
        if done.returncode:
            raise FileNotFoundError(path)
        return done.stdout


class Sandbox:
    def __init__(self, cid: str):
        self.object_id = cid
        self.filesystem = _Files(cid)

    @classmethod
    def create(cls, *command, image=None, cpu=1.0, memory=1024, timeout=600, **_):
        ref = IMAGES.get(str(image), str(image))
        # Docker has one ceiling. Modal accepts either a request or (request, limit).
        if isinstance(cpu, tuple):
            cpu = cpu[1]
        if isinstance(memory, tuple):
            memory = memory[1]
        done = _docker("run", "-d", "--network", "none", f"--cpus={min(float(cpu), 2.0)}", f"--memory={int(memory)}m",
                       "--label", "gymhub=dockermodal", "--label", RUN_LABEL, ref, *KEEP, timeout=600)
        if done.returncode:
            raise RuntimeError(f"docker run {ref}: {done.stderr.decode(errors='replace')[-400:]}")
        cid = done.stdout.decode().strip()
        MADE.append(cid)
        return cls(cid)

    @classmethod
    def from_id(cls, cid: str):
        return cls(cid)

    def exec(self, *args, timeout=None, **_):
        return _Process(self.object_id, args, timeout)

    def poll(self):
        done = _docker("inspect", "-f", "{{.State.Running}} {{.State.ExitCode}}", self.object_id)
        if done.returncode:
            return 0
        running, code = done.stdout.decode().split()
        return None if running == "true" else int(code)

    def terminate(self, *, wait: bool = False) -> None:
        result = _docker("rm", "-f", self.object_id)
        if wait and result.returncode:
            raise RuntimeError("Could not confirm sandbox removal")

    def tunnels(self, timeout=30):
        return {7681: types.SimpleNamespace(url=f"https://terminal.invalid/{self.object_id[:12]}")}


class _Route:
    @staticmethod
    def any():
        return types.SimpleNamespace(block=lambda: "block-everything")


def install(images: dict[str, str] | None = None) -> types.ModuleType:
    """Put this module in sys.modules as `modal` and make modalhost skip waiting for the terminal."""
    IMAGES.update(images or {})
    module = types.ModuleType("modal")
    module.App = types.SimpleNamespace(lookup=lambda name, create_if_missing=False: ("app", name))
    module.Image = types.SimpleNamespace(from_registry=lambda ref: ref)
    module.Sandbox = Sandbox
    module.OutboundRoute = _Route
    module.OutboundPolicy = lambda routes: ("policy", tuple(routes))
    module.is_local = lambda: True
    sys.modules["modal"] = module
    from gymhub.envtasks import modalhost

    modalhost._wait_http = lambda url, seconds=20: None
    return module


def inventory() -> set[str]:
    """All containers for this process, including stopped ones. A failed query is never an empty inventory."""
    result = _docker("ps", "--all", "--no-trunc", "--quiet", "--filter", f"label={RUN_LABEL}", timeout=10)
    ids = result.stdout.decode("ascii").splitlines()
    if result.returncode or any(not re.fullmatch("[0-9a-f]{64}", cid) for cid in ids):
        raise RuntimeError("cannot verify Docker container inventory")
    return set(ids)


def cleanup() -> None:
    for cid in MADE:
        _docker("rm", "-f", cid)
