"""RFC 003 on real Modal: "Bring in main" for a member's running browser workspace
(gymhub/envtasks/modalhost.py sync_workspace, the session_sync job).

One sandbox from a pilot task's pinned image, started from a small "main rev 0" as a member's workspace
is. Then, as the member would in the terminal, two files are changed inside it, and main "rev 1" is
brought in. Checks the workspace afterwards, file by file:

  main's change to a file the member did not touch comes in; a file main added comes in;
  a file main removed is gone (one of them is named like an option, another has a space and a quote);
  the member's own change stays; a file both changed keeps the member's, with main's beside it as .main;
  a second sync with nothing new changes nothing.

Needs MODAL_TOKEN_ID/SECRET and GYMHUB_TTYD. The sandbox is terminated in `finally`; a run is well under
a sandbox-minute of one core (a fraction of a cent).

    python examples/modal-sync/sync_check.py gyms/terminal/problems/log_report --out sync.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gymhub.envtasks import harbor, modalhost, snapshot, teamwork  # noqa: E402

LIMIT = 16 * 1024 * 1024
ODD = "notes/it's here.txt"


def tar(files: dict[str, bytes]) -> bytes:
    return teamwork.pack({path: ("f", 0o644, data) for path, data in files.items()})


def files_of(snap: bytes) -> dict[str, bytes]:
    return {path: entry[2] for path, entry in teamwork.tree(snapshot.normalize(snap)).items()}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    image = json.loads((args.problem / "problem.json").read_text())["env"]["image"]
    config = harbor.load(args.problem / "task")
    workdir = (config.get("environment") or {}).get("workdir") or "/app"
    base = {"a.py": b"old\n", "b.py": b"1\n", "c.py": b"1\n", "gone.py": b"1\n", "-rf.py": b"1\n", ODD: b"1\n", "keep/d.txt": b"same\n"}
    rev1 = {"a.py": b"theirs\n", "b.py": b"2\n", "c.py": b"1\n", "keep/d.txt": b"same\n", "pkg/new.py": b"new\n"}
    want = {"a.py": b"mine\n", "a.py.main": b"theirs\n", "b.py": b"2\n", "c.py": b"eve\n", "keep/d.txt": b"same\n", "pkg/new.py": b"new\n"}
    report: dict = {"image": image}
    failures: list[str] = []

    def check(name: str, ok: bool, detail="") -> None:
        report.setdefault("checks", {})[name] = {"ok": bool(ok), "detail": str(detail)[:400]}
        if not ok:
            failures.append(f"{name}: {detail}")

    import modal

    sandbox_id = ""
    try:
        started = time.monotonic()
        info = modalhost.start_session(image, config, wall_sec=300, idle_sec=120, session_id="ses_sync_check", files=tar(base))
        sandbox_id = info["sandbox_id"]
        report["start_s"] = round(time.monotonic() - started, 2)
        sandbox = modal.Sandbox.from_id(sandbox_id)
        check("starts_from_main", files_of(modalhost.save_workspace(sandbox_id, config, LIMIT)) == base, "the workspace is not main rev 0")
        edit = sandbox.exec("sh", "-c", f"cd {workdir} && printf 'mine\\n' > a.py && printf 'eve\\n' > c.py")
        check("member_edits", edit.wait() == 0)

        started = time.monotonic()
        both = modalhost.sync_workspace(sandbox_id, config, LIMIT, tar(base), tar(rev1))
        report["sync_s"] = round(time.monotonic() - started, 2)
        check("conflicts_named", both == ["a.py"], both)
        got = files_of(modalhost.save_workspace(sandbox_id, config, LIMIT))
        for path in sorted(set(want) | set(got)):
            check(f"file {path}", got.get(path) == want.get(path), f"got {got.get(path)!r}, want {want.get(path)!r}")
        check("still_running", not modalhost.ended(sandbox_id))

        # Nothing new on main: the member's files (and the .main copy they have not dealt with yet) stay as they are.
        again = modalhost.sync_workspace(sandbox_id, config, LIMIT, tar(rev1), tar(rev1))
        check("second_sync_changes_nothing", again == [] and files_of(modalhost.save_workspace(sandbox_id, config, LIMIT)) == want, again)
    except Exception as exc:  # noqa: BLE001
        failures.append(f"{type(exc).__name__}: {exc}")
    finally:
        if sandbox_id:
            try:
                modal.Sandbox.from_id(sandbox_id).terminate()
            except Exception:  # noqa: BLE001
                pass
    report["failures"] = failures
    text = json.dumps(report, indent=2)
    print(text)
    if args.out:
        args.out.write_text(text)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
