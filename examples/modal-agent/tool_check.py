"""RFC 003 on real Modal: an agent's steps in its hosted workspace (gymhub/envtasks/modalhost.py `tool`,
what the attempt's MCP server relays: run a command, read a file, write a file).

One sandbox from a pilot task's pinned image, as an agent's workspace is started. Checks:

  a file written with the tool is there for a command, and read back the same;
  a command's exit code and output come back; a failing command is a result, not an error;
  only the end of a long output comes back; a command over its time limit ends and the sandbox lives on;
  nothing inside reaches the internet; a step in a sandbox that ended says "gone".

Also times a step (the board adds one HTTPS hop to this). Needs MODAL_TOKEN_ID/SECRET and GYMHUB_TTYD.
The sandbox is terminated in `finally`; a run is about a sandbox-minute of one core (a fraction of a cent).

    python examples/modal-agent/tool_check.py gyms/terminal/problems/log_report --out tool.json
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gymhub.envtasks import harbor, modalhost  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    image = json.loads((args.problem / "problem.json").read_text())["env"]["image"]
    config = harbor.load(args.problem / "task")
    workdir = (config.get("environment") or {}).get("workdir") or "/app"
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
        sandbox_id = modalhost.start_session(image, config, wall_sec=300, idle_sec=120, session_id="ses_tool_check")["sandbox_id"]
        report["start_s"] = round(time.monotonic() - started, 2)

        def step(op, **a):
            return modalhost.tool(sandbox_id, op, a, workdir)

        out = step("write", path="agent/hello.py", content="print('hi from the agent')\n")
        check("write", out.get("ok"), out)
        out = step("run", command="python3 agent/hello.py && pwd")
        check("run_sees_the_file", out.get("ok") and out.get("exit") == 0 and out.get("output") == f"hi from the agent\n{workdir}\n", out)
        out = step("read", path="agent/hello.py")
        check("read_back", out.get("output") == "print('hi from the agent')\n", out)
        out = step("run", command="echo to-stderr >&2; exit 3")
        check("failing_command_is_a_result", out.get("ok") and out.get("exit") == 3 and "to-stderr" in out.get("output", ""), out)
        out = step("run", command="head -c 300000 /dev/zero | tr '\\0' x; echo END")
        check("long_output_keeps_its_end", out.get("ok") and out.get("exit") == 0 and len(out.get("output", "")) <= modalhost.MAX_TOOL_OUT
              and out.get("output", "").endswith("END\n"), len(out.get("output", "")))
        out = step("read", path="no/such/file")
        check("missing_file", out.get("ok") and out.get("exit") == 1, out)
        out = step("run", command="python3 -c \"import urllib.request; urllib.request.urlopen('https://example.com', timeout=5)\"", timeout=20)
        check("no_internet_inside", out.get("ok") and out.get("exit") != 0, out)
        times = []
        for _ in range(8):
            t0 = time.monotonic()
            step("run", command="true")
            times.append(time.monotonic() - t0)
        report["step_p50_ms"] = round(statistics.median(times) * 1000)
        report["step_max_ms"] = round(max(times) * 1000)
        t0 = time.monotonic()
        out = step("run", command="sleep 60; echo late", timeout=3)
        report["timeout_s"] = round(time.monotonic() - t0, 1)
        report["timeout_result"] = {k: str(v)[:200] for k, v in out.items()}
        check("a_command_over_its_limit_ends", time.monotonic() - t0 < 30 and "late" not in str(out.get("output")), out)
        check("still_running_after_it", step("run", command="echo ok").get("output") == "ok\n" and not modalhost.ended(sandbox_id))
        modal.Sandbox.from_id(sandbox_id).terminate()
        time.sleep(2)
        check("gone_after_the_end", step("run", command="true").get("gone") is True)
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
