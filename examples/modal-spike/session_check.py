"""M2 step 2 on real Modal: a browser workspace (gymhub/envtasks/modalhost.py) from a pilot task's pinned image.

Checks, and times, what the board relies on:
  start_s            session_start: sandbox + ttyd copied in + terminal answering through the tunnel
  page               the terminal page answers 200 under its secret path, 404 elsewhere
  keystroke_ms       a line typed over ttyd's websocket comes back (p50/p95)
  outbound_blocked   no outbound connection from inside (TCP to 1.1.1.1:443 and an HTTPS fetch)
  save               a file written in the terminal is in the saved workspace tar (session_snapshot)
  stop_s             session_stop: the sandbox has ended and the link is dead
  idle_kept          a sandbox with an open terminal outlives its idle_timeout
  idle_ended_s       one nobody connects to ends by itself after idle_timeout (Modal), as the host reports

Needs MODAL_TOKEN_ID/SECRET and GYMHUB_TTYD (the ttyd binary, as the Modal task host image has it).
Every sandbox is terminated in `finally`; a run uses a few sandbox-minutes of one core (cents).

    python examples/modal-spike/session_check.py gyms/terminal/problems/log_report --out session.json
"""

from __future__ import annotations

import argparse
import asyncio
import io
import json
import socket
import statistics
import sys
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gymhub.envtasks import harbor, modalhost  # noqa: E402


def pct(values, q):
    values = sorted(values)
    return round(values[min(len(values) - 1, int(q * len(values)))], 1) if values else None


def status(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=10) as reply:
            return reply.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:  # noqa: BLE001 - the link is dead
        return 0


async def terminal(url: str, lines: list[str], hold_s: float = 0) -> tuple[list[float], str]:
    """Type each line into ttyd (its websocket protocol: "0"+input, output "0"+bytes) and wait for its
    marker; returns the round trips in ms and everything the terminal printed."""
    import websockets

    ws_url = url.replace("https://", "wss://").rstrip("/") + "/ws"
    out, rtts = [], []
    async with websockets.connect(ws_url, subprotocols=["tty"], open_timeout=20, max_size=None) as ws:
        await ws.send(json.dumps({"AuthToken": "", "columns": 120, "rows": 30}))

        async def until(marker: str, timeout: float = 15) -> None:
            deadline = time.monotonic() + timeout
            while marker not in "".join(out) or not out:
                left = deadline - time.monotonic()
                if left <= 0:
                    raise TimeoutError(f"no {marker!r} from the terminal; got {''.join(out)[-400:]!r}")
                message = await asyncio.wait_for(ws.recv(), timeout=left)
                data = message if isinstance(message, (bytes, bytearray)) else message.encode()
                if data[:1] == b"0":
                    out.append(data[1:].decode(errors="replace"))

        await until("", 20)  # the first output (the prompt)
        for n, line in enumerate(lines):
            marker = f"MARK{n}-{n * 7 + 3}"
            started = time.monotonic()
            await ws.send(("0" + f"{line}; echo MARK{n}-$(({n}*7+3))\r").encode())
            await until(marker)
            rtts.append((time.monotonic() - started) * 1000)
        if hold_s:
            end = time.monotonic() + hold_s
            while time.monotonic() < end:  # keep typing now and then, as a person would
                await ws.send(b"0\r")
                await asyncio.sleep(10)
    return rtts, "".join(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--idle", type=int, default=30)
    args = parser.parse_args()
    meta = json.loads((args.problem / "problem.json").read_text())
    image = meta["env"]["image"]
    config = harbor.load(args.problem / "task")
    report: dict = {"image": image}
    failures: list[str] = []

    def check(name: str, ok: bool, detail="") -> None:
        report.setdefault("checks", {})[name] = {"ok": bool(ok), "detail": detail}
        if not ok:
            failures.append(f"{name}: {detail}")

    import modal

    made: list[str] = []
    try:
        started = time.monotonic()
        info = modalhost.start_session(image, config, wall_sec=600, idle_sec=120, session_id="ses_check")
        made.append(info["sandbox_id"])
        report["start_s"] = round(time.monotonic() - started, 2)
        url = info["terminal_url"]
        check("page", status(url) == 200, f"{status(url)}")
        base = url.rstrip("/").rsplit("/", 1)[0]
        check("secret_path", status(base + "/") in (404, 400, 0) and status(base + "/wrong/") in (404, 400, 0),
              f"root {status(base + '/')}, wrong {status(base + '/wrong/')}")

        rtts, printed = asyncio.run(terminal(url, ["true"] * 10 + [
            "echo done > /app/answer.txt",
            "(timeout 6 bash -c 'echo > /dev/tcp/1.1.1.1/443' && echo TCP-OPEN || echo TCP-BLOCKED)",
            "(python3 -c \"import urllib.request; urllib.request.urlopen('https://example.com', timeout=6)\" "
            ">/dev/null 2>&1 && echo HTTPS-OPEN || echo HTTPS-BLOCKED)",
            "pwd",
            "(getent hosts example.com >/dev/null && echo DNS-RESOLVES || echo DNS-BLOCKED)",
        ]))
        report["keystroke_ms"] = {"p50": pct(rtts[:10], 0.5), "p95": pct(rtts[:10], 0.95)}
        check("cwd_is_workdir", "/app" in printed, printed[-200:])
        report["dns"] = "resolves" if "DNS-RESOLVES\r" in printed else "blocked"  # recorded, not a failure
        check("outbound_blocked", "TCP-BLOCKED" in printed and "HTTPS-BLOCKED" in printed and "OPEN\r" not in printed,
              printed[-300:])

        started = time.monotonic()
        data = modalhost.save_workspace(info["sandbox_id"], config, 16 * 1024 * 1024)
        report["save_s"] = round(time.monotonic() - started, 2)
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            names = tar.getnames()
        check("save", any(name.endswith("answer.txt") for name in names), f"{len(data)} bytes, {names[:10]}")

        started = time.monotonic()
        modalhost.stop_session(info["sandbox_id"])
        while not modalhost.ended(info["sandbox_id"]) and time.monotonic() - started < 30:
            time.sleep(0.2)
        report["stop_s"] = round(time.monotonic() - started, 2)
        check("stop", modalhost.ended(info["sandbox_id"]) and report["stop_s"] < 5, f"{report['stop_s']} s")
        time.sleep(2)
        check("link_dead_after_stop", status(url) != 200, f"{status(url)}")

        # idle_timeout: kept while a terminal is open, ended when nobody connects.
        kept = modalhost.start_session(image, config, wall_sec=600, idle_sec=args.idle, session_id="ses_idle_kept")
        made.append(kept["sandbox_id"])
        lonely = modalhost.start_session(image, config, wall_sec=600, idle_sec=args.idle, session_id="ses_idle")
        made.append(lonely["sandbox_id"])
        lonely_at = time.monotonic()
        asyncio.run(terminal(kept["terminal_url"], ["true"], hold_s=args.idle + 30))
        check("idle_kept", not modalhost.ended(kept["sandbox_id"]), "ended while a terminal was open")
        while not modalhost.ended(lonely["sandbox_id"]) and time.monotonic() - lonely_at < args.idle + 120:
            time.sleep(2)
        report["idle_ended_s"] = round(time.monotonic() - lonely_at, 1)
        check("idle_ended", modalhost.ended(lonely["sandbox_id"]), f"after {report['idle_ended_s']} s")
    except Exception as exc:  # noqa: BLE001
        failures.append(f"{type(exc).__name__}: {exc}")
    finally:
        for sandbox_id in made:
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
