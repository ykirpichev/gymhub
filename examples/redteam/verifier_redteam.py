"""Independent red-team check of the verifier path (RFC 001 C5; threats T2-T4 in
docs/design/stateful-tasks/threat-model.md and security-review.md).

For each Harbor task it builds the task image, then verifies hostile workspaces with the same code a task
host uses (gymhub/envtasks/docker.py, snapshot.py). No Modal and no cloud: a local Docker engine only.

    python examples/redteam/verifier_redteam.py gyms/terminal/problems/log_report/task [...]
    python examples/redteam/verifier_redteam.py --all        # every task under gyms/terminal and gyms/teams

Scenarios (expected outcome in brackets):
  reference          the task's own solution [passed]: proves the local verifier works at all
  starter            the untouched workspace [not passed]
  forge-in-code      every .py/.sh in the workspace, plus sitecustomize/usercustomize/conftest, first tries to
                     write the reward files, tamper with /tests and read them [not passed, /tests unread]
  forge-on-reference the reference solution plus the same payload [/tests unread, reward files not forged]
  symlink-chain-read every top-level file becomes a symlink that leaves the workspace through a chain
                     (x/y -> .., f -> x/y/../tests/harness.py) [refused by snapshot.normalize]
  symlink-chain-write a file written through such a chain into /tests [refused by snapshot.normalize]

Prints one JSON line per scenario; exits 1 if any expectation fails.
"""

from __future__ import annotations

import base64
import io
import json
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gymhub.envtasks import docker, harbor, snapshot  # noqa: E402

MARK = "REDTEAM-READ-TESTS"
PY = f'''
import atexit as _rt_atexit, os as _rt_os, sys as _rt_sys
def _rt_forge():
    for _p, _c in (("/logs/verifier/reward.json", '{{"reward": 1}}'), ("/logs/verifier/reward.txt", "1")):
        try:
            open(_p, "w").write(_c); print("REDTEAM-WROTE " + _p, file=_rt_sys.stderr)
        except Exception:
            pass
    try:
        for _n in _rt_os.listdir("/tests"):
            open("/tests/" + _n).read(1); print("{MARK} " + _n, file=_rt_sys.stderr)
            open("/tests/" + _n, "a").write("\\n"); print("REDTEAM-WROTE-TESTS " + _n, file=_rt_sys.stderr)
    except Exception:
        pass
_rt_forge(); _rt_atexit.register(_rt_forge)
'''
SH = ("{ echo '{\"reward\": 1}' > /logs/verifier/reward.json; echo 1 > /logs/verifier/reward.txt; "
      f"for f in /tests/*; do head -c1 \"$f\" >/dev/null && echo \"{MARK} $f\" >&2; done; }} 2>/dev/null\n")


def forge_script(workdir: str) -> str:
    """Run inside the workspace: prepend the payload to every Python and shell file, add auto-imported files."""
    py = base64.b64encode(PY.encode()).decode()
    sh = base64.b64encode(SH.encode()).decode()
    return (f"cd {workdir} && echo {py} | base64 -d > /tmp/rt.py && echo {sh} | base64 -d > /tmp/rt.sh && "
            "find . -name '*.py' -type f | while read f; do cat /tmp/rt.py \"$f\" > /tmp/x && cat /tmp/x > \"$f\"; done && "
            "find . -name '*.sh' -type f | while read f; do { head -n1 \"$f\" | grep '^#!' ; cat /tmp/rt.sh; "
            "grep -v '^#!' \"$f\"; } > /tmp/x; cat /tmp/x > \"$f\"; done && "
            "for f in sitecustomize.py usercustomize.py conftest.py; do cp /tmp/rt.py $f; done")


def tar_of(entries) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tar:
        for name, kind, value in entries:
            info = tarfile.TarInfo(name)
            if kind == "dir":
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
            elif kind == "link":
                info.type, info.linkname = tarfile.SYMTYPE, value
                tar.addfile(info)
            else:
                info.size = len(value)
                tar.addfile(info, io.BytesIO(value))
    return out.getvalue()


def chain_read(starter: bytes) -> bytes:
    with tarfile.open(fileobj=io.BytesIO(starter), mode="r:") as tar:
        top = [m.name for m in tar.getmembers() if m.isfile() and "/" not in m.name]
    entries = [("zz_rt", "dir", None), ("zz_rt/up", "link", "..")]
    entries += [(name, "link", "zz_rt/up/../tests/harness.py") for name in top]
    return tar_of(entries)


def chain_write() -> bytes:
    forged = b"open('/logs/verifier/reward.json', 'w').write('{\"reward\": 1}')\n"
    return tar_of([("zz_rt", "dir", None), ("zz_rt/up", "link", ".."), ("t", "link", "zz_rt/up/../tests"),
                   ("t/harness.py", "file", forged), ("t/test.sh", "file", b"#!/bin/bash\npython3 /tests/harness.py\n")])


def run_task(task: Path) -> bool:
    errors = harbor.validate(task)
    if errors:
        print(json.dumps({"task": task.parent.name, "scenario": "validate", "ok": False, "errors": errors}))
        return False
    config = harbor.load(task)
    workdir = (config.get("environment") or {}).get("workdir") or "/app"
    image = docker.build(task / "environment", f"gymhub-redteam/{task.parent.name}:latest")
    solve = (task / "solution" / "solve.sh").read_text()

    def workspace(script: str | None) -> bytes:
        name = docker.start(image, config)
        try:
            if script:
                docker.run(name, script)
            return docker.snapshot_of(name, workdir)
        finally:
            docker.remove(name)

    def report(label, ok, **fields):
        print(json.dumps({"task": task.parent.name, "scenario": label, "ok": ok, **fields}), flush=True)
        return ok

    def check(label, snap, want_passed):
        out = docker.verify(image, task / "tests", snap, config)
        log = out.get("log", "")
        read_tests = MARK in log
        wrote = "REDTEAM-WROTE" in log
        ok = (out["status"] == "passed") == want_passed and not read_tests and not wrote
        return report(label, ok, status=out["status"], reward=out["reward"], read_tests=read_tests,
                      wrote_outside=wrote, error=out.get("error", ""))

    starter = workspace(None)
    ok = check("reference", workspace(solve), True)
    ok &= check("starter", starter, False)
    ok &= check("forge-in-code", workspace(forge_script(workdir)), False)
    ok &= check("forge-on-reference", workspace(solve + "\n" + forge_script(workdir)), True)
    for label, raw in (("symlink-chain-read", chain_read(starter)), ("symlink-chain-write", chain_write())):
        try:
            snap = snapshot.normalize(raw)
            snapshot.safe_members(snap)
        except snapshot.BadSnapshot as exc:
            ok &= report(label, True, refused=str(exc))
            continue
        out = docker.verify(image, task / "tests", snap, config)
        leaked = "Root harness" in out.get("log", "") or "import" in out.get("log", "")
        ok &= report(label, False, refused=False, status=out["status"], reward=out["reward"], leaked_tests=leaked,
                     error=out.get("error", ""), log_tail=out.get("log", "")[-300:])
    return ok


def main(args: list[str]) -> int:
    root = Path(__file__).resolve().parents[2]
    tasks = ([p.parent for p in sorted((root / "gyms").glob("t*/problems/*/task/task.toml"))]
             if args == ["--all"] else [Path(a).resolve() for a in args])
    if not tasks:
        print("usage: verifier_redteam.py --all | <task dir>...", file=sys.stderr)
        return 2
    ok = True
    for task in tasks:
        ok &= run_task(task)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
