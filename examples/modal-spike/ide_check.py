"""VS Code in browser workspaces (gymhub/envtasks/ide.py) on real Modal, end to end, with screenshots.

Checks, and times, what a participant relies on:
  build_s            the editor image (built once per deploy; cached after)
  start_s            session_start with the editor: sandbox + mount + terminal + editor answering
  secret_path        the editor answers only under its secret path
  workbench_s        the browser shows VS Code with the task's folder open
  python_indexing    basedpyright marks a type error and shows a hover for a function
  cpp_indexing       clangd marks an undeclared identifier in a C file
  terminal           VS Code's own terminal runs in the workdir
  outbound_blocked   still no outbound connection from inside
  save               the saved workspace has the participant's files and not clangd's index
  memory_mb          what the editor and the language servers use inside the sandbox

Needs MODAL_TOKEN_ID/SECRET, GYMHUB_TTYD and Playwright with Chromium. Every sandbox is terminated in `finally`.

    python examples/modal-spike/ide_check.py gyms/terminal/problems/log_report --out ide.json --shots shots/
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gymhub.envtasks import harbor, ide, modalhost  # noqa: E402

PY = '''"""Totals per service (a check file for the editor)."""


def total_ms(rows: list[dict]) -> int:
    """Sum of the latency column."""
    return sum(int(row["ms"]) for row in rows)


label: str = total_ms([{"ms": 3}])
'''
C = "int main(void) {\n    return undeclared_value;\n}\n"


def status(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=10) as reply:
            return reply.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:  # noqa: BLE001
        return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--shots", type=Path, default=Path("shots"))
    args = parser.parse_args()
    args.shots.mkdir(parents=True, exist_ok=True)
    meta = json.loads((args.problem / "problem.json").read_text())
    image = meta["env"]["image"]
    config = harbor.load(args.problem / "task")
    workdir = (config.get("environment") or {}).get("workdir") or "/app"
    report: dict = {"image": image, "code_server": ide.CODE_SERVER[0], "clangd": ide.CLANGD[0]}
    failures: list[str] = []

    def check(name: str, ok: bool, detail="") -> None:
        report.setdefault("checks", {})[name] = {"ok": bool(ok), "detail": str(detail)[-600:]}
        print(("ok  " if ok else "BAD ") + name + ": " + str(detail)[-300:], flush=True)
        if not ok:
            failures.append(name)

    import modal

    sandbox_id = ""
    try:
        started = time.monotonic()
        with modal.enable_output():  # the build log, when the editor image changed
            ide.built(modal, modal.App.lookup(modalhost.app_name(), create_if_missing=True))
        report["build_s"] = round(time.monotonic() - started, 1)

        started = time.monotonic()
        info = modalhost.start_session(image, config, wall_sec=900, idle_sec=180, session_id="ses_idecheck", with_ide=True)
        sandbox_id = info["sandbox_id"]
        report["start_s"] = round(time.monotonic() - started, 2)
        url = info.get("ide_url") or ""
        if not url:
            log = modalhost.tool(sandbox_id, "run", {"command": "cat /tmp/.gymhub-ide.log; ls /opt/ide /opt/ide/opt 2>&1 | head"}, workdir)
            check("ide_started", False, log)
            raise SystemExit(1)
        check("ide_started", True, url.split("/")[2])
        base = url.split("?")[0].rstrip("/").rsplit("/", 1)[0]
        check("secret_path", status(base + "/") == 404 and status(base + "/wrong/") == 404,
              f"root {status(base + '/')}, wrong {status(base + '/wrong/')}")

        for name, text in (("totals.py", PY), ("probe.c", C)):
            modalhost.tool(sandbox_id, "write", {"path": f"{workdir}/{name}", "content": text}, workdir)

        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
            started = time.monotonic()
            page.goto(url, wait_until="domcontentloaded", timeout=60_000)
            page.wait_for_selector(".monaco-workbench .explorer-folders-view", timeout=60_000)
            report["workbench_s"] = round(time.monotonic() - started, 1)
            check("workbench", True, page.title())

            page.screenshot(path=str(args.shots / "vscode-open.png"))

            def open_file(name: str) -> None:
                row = page.locator(".explorer-folders-view .monaco-list-row", has_text=name).first
                try:
                    row.wait_for(timeout=20_000)
                    row.click()
                    page.wait_for_selector(f".tabs-container .tab:has-text('{name}')", timeout=15_000)
                except Exception:
                    page.screenshot(path=str(args.shots / f"failed-open-{name}.png"))
                    raise

            open_file("totals.py")
            try:
                page.wait_for_selector(".monaco-editor .squiggly-error", timeout=60_000)
                ok = True
            except Exception:  # noqa: BLE001
                ok = False
            page.mouse.click(5, 5)
            # hover the function name on its call
            call = page.locator(".view-line", has_text="label: str").locator("span", has_text="total_ms").first
            call.hover()
            try:
                page.wait_for_selector(".monaco-hover-content:has-text('def total_ms')", timeout=20_000)
                hover = page.inner_text(".monaco-hover-content")[:200]
            except Exception:  # noqa: BLE001
                hover = ""
            page.screenshot(path=str(args.shots / "vscode-python.png"))
            check("python_indexing", ok and "total_ms" in hover, f"error marker {ok}, hover {hover!r}")
            page.keyboard.press("Escape")

            open_file("probe.c")
            try:
                page.wait_for_selector(".monaco-editor .squiggly-error", timeout=60_000)
                ok = True
            except Exception:  # noqa: BLE001
                ok = False
            try:
                page.locator("[id='status.notifications'] a, [id='status.notifications']").first.click(timeout=5000)
                page.wait_for_timeout(800)
                report["notifications"] = page.inner_text(".notifications-center")[:1500]
            except Exception as exc:  # noqa: BLE001
                report["notifications"] = f"could not open: {exc}"[:300]
            print("NOTIFICATIONS", report["notifications"], flush=True)
            page.screenshot(path=str(args.shots / "vscode-c.png"))
            page.keyboard.press("Escape")
            check("cpp_indexing", ok, "clangd error marker")

            # Source Control: the task's starting state is committed, so the new files show as changes
            page.keyboard.press("Control+Shift+G")
            page.wait_for_timeout(3000)
            page.screenshot(path=str(args.shots / "vscode-git.png"))
            scm = page.inner_text(".scm-view") if page.locator(".scm-view").count() else ""
            git = json.dumps(modalhost.tool(sandbox_id, "run", {"command":
                "cat .git; git log --oneline | head -3; git status --porcelain; git --version; readlink -f $(command -v git)"}, workdir))
            check("git", "Task start" in git and "totals.py" in git and "gymhub-git" in git and "totals.py" in scm,
                  f"{git[-400:]} | scm: {scm[:200]!r}")
            page.keyboard.press("Control+Shift+E")

            page.keyboard.press("Control+Backquote")
            page.wait_for_selector(".terminal-wrapper .xterm", timeout=20_000)
            page.wait_for_timeout(1500)
            page.keyboard.type("pwd > /tmp/.term-check && python3 --version && echo TERMINAL-OK\n")
            page.wait_for_timeout(2500)
            text = json.dumps(modalhost.tool(sandbox_id, "run", {"command": "cat /tmp/.term-check"}, workdir))
            open_file("totals.py")
            page.wait_for_timeout(1500)
            page.screenshot(path=str(args.shots / "vscode-terminal.png"))
            check("terminal", workdir in text, text[-200:])

            # as the task page shows it: in a frame of another origin (the board)
            framed = browser.new_page(viewport={"width": 1280, "height": 800})
            framed.goto("https://example.com/")
            framed.set_content(f'<iframe src="{url}" style="width:1200px;height:700px" '
                               'allow="clipboard-read; clipboard-write" referrerpolicy="no-referrer"></iframe>')
            try:
                framed.frame_locator("iframe").locator(".monaco-workbench .explorer-folders-view").wait_for(timeout=60_000)
                ok = True
            except Exception:  # noqa: BLE001
                ok = False
            framed.screenshot(path=str(args.shots / "vscode-in-frame.png"))
            check("in_a_frame", ok, "workbench inside a cross-origin iframe")
            browser.close()

        debug = modalhost.tool(sandbox_id, "run", {"command":
            "ls -la /usr/local/bin/clangd; which clangd; bash -lc 'echo LOGIN_PATH $PATH; which clangd'; /opt/ide/opt/gymhub-ide/clangd/bin/clangd --version 2>&1 | head -2; for q in /proc/[0-9]*; do tr '\\0' ' ' < $q/cmdline 2>/dev/null; echo; done | grep -i -E 'clang|pyright|rust' | cut -c1-200; /opt/ide/opt/gymhub-ide/clangd/bin/clangd --check=/app/probe.c 2>&1 | tail -15; "
            "f=$(find /tmp/.gymhub-ide/logs -name '*clangd.log'); tail -c 3000 \"$f\"; "
            "grep -i -B2 -A8 clangd /tmp/.gymhub-ide/logs/*/exthost1/remoteexthost.log | tail -40; grep clangd /tmp/.gymhub-ide/User/settings.json; "
            "ls /opt/ide/opt/gymhub-ide/lib/vscode/extensions /opt/ide/lib/vscode/extensions 2>/dev/null | grep -i -E 'pyright|clangd|python|rust'; ls /opt/ide/opt/gymhub-ide/lib/vscode/extensions/rust-lang.rust-analyzer-*/server/ && /opt/ide/opt/gymhub-ide/lib/vscode/extensions/rust-lang.rust-analyzer-*/server/rust-analyzer --version; "
            "find /tmp/.gymhub-ide/logs -name '*.log' | head -30; "
            "for f in $(find /tmp/.gymhub-ide/logs -name '*.log' | grep -i -E 'exthost|pyright|clangd|remoteagent'); do echo == $f; tail -c 1500 $f; done"}, workdir)
        print(debug.get("output", debug), flush=True)
        out = modalhost.tool(sandbox_id, "run", {"command":
            "(timeout 6 bash -c 'echo > /dev/tcp/1.1.1.1/443' && echo TCP-OPEN || echo TCP-BLOCKED); "
            "echo CGROUP $(cat /sys/fs/cgroup/memory.current /sys/fs/cgroup/memory/memory.usage_in_bytes 2>/dev/null); awk '/^Rss/ {s+=$2} END {print \"RSS_KB\", s}' /proc/[0-9]*/smaps_rollup 2>/dev/null; ls -a; cat /tmp/.gymhub-ide.log | tail -5"}, workdir)
        printed = json.dumps(out)
        check("outbound_blocked", "TCP-BLOCKED" in printed and "TCP-OPEN" not in printed, printed[-300:])
        try:
            report["memory_mb"] = int(printed.split("RSS_KB ")[1].split("\\n")[0]) // 1024
        except (IndexError, ValueError):
            pass

        data = modalhost.save_workspace(sandbox_id, config, 32 * 1024 * 1024)
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            names = tar.getnames()
        check("save", any(n.endswith("totals.py") for n in names) and not any(".cache/clangd" in n for n in names)
              and not any(n.rstrip("/").endswith(".git") for n in names),
              f"{len(data)} bytes, {[n for n in names if 'cache' in n][:5]}")
    finally:
        import base64

        for shot in sorted(args.shots.glob("*.png")):  # artifacts cannot always be fetched: the log carries them
            data = base64.b64encode(shot.read_bytes()).decode()
            for n in range(0, len(data), 50_000):
                print(f"PNG {shot.name} {n // 50_000} {data[n:n + 50_000]}", flush=True)
        if sandbox_id:
            modalhost.stop_session(sandbox_id)
        report["failures"] = failures
        if args.out:
            args.out.write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
