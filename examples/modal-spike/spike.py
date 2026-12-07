"""M2 Modal spike: is a Modal Sandbox fast enough for a remote task session?

Measures, from wherever it runs:
  start_uncached_s   new image (unique layer) -> sandbox runs its first command
  start_cached_s     same image again (p50/p95 over N starts)
  start_snapshot_s   sandbox started from snapshot_filesystem() of a session
  exec_rtt_ms        one `sandbox.exec("true")` round trip (p50/p95)
  stdin_rtt_ms       a line written to a running `cat`, read back (keystroke echo, p50/p95)
  http_rtt_ms        GET through a connect-token URL to a server in the sandbox (p50/p95)
  snapshot_s         tar of /app read out of the sandbox
  verify_s           fresh --block-network sandbox: write the tar, unpack, run a check

Cost guard: every sandbox gets cpu=0.5, memory=1 GiB, timeout=600 s and is
terminated in `finally`; a full run uses ~10 sandbox-minutes (well under $0.05).

Run:  pip install modal && modal setup && python examples/modal-spike/spike.py
      (or the "Modal spike" workflow with MODAL_TOKEN_ID / MODAL_TOKEN_SECRET secrets)
Prints one JSON object; --out also writes it to a file.
"""

from __future__ import annotations

import argparse
import io
import json
import statistics
import sys
import tarfile
import time
import urllib.request
import uuid

import modal

APP_NAME = "gymhub-m2-spike"
BASE = "python:3.12-slim"
LIMITS = dict(cpu=0.5, memory=1024, timeout=600)


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = min(len(xs) - 1, max(0, round(q / 100 * (len(xs) - 1))))
    return round(xs[k], 1)


def summary(xs):
    return {"n": len(xs), "p50": pct(xs, 50), "p95": pct(xs, 95), "max": round(max(xs), 1) if xs else None}


def first_command(sb):
    p = sb.exec("true")
    p.wait()


def start(app, image, **kw):
    t = time.perf_counter()
    sb = modal.Sandbox.create(app=app, image=image, **{**LIMITS, **kw})
    first_command(sb)
    return sb, time.perf_counter() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--starts", type=int, default=5)
    ap.add_argument("--pings", type=int, default=40)
    ap.add_argument("--out")
    ap.add_argument("--gpu", default="", help="also start one GPU sandbox of this type, e.g. L4 (a few cents)")
    args = ap.parse_args()

    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    nonce = uuid.uuid4().hex[:12]
    # A layer no one has built yet: forces the uncached path.
    image = modal.Image.from_registry(BASE).run_commands(f"echo {nonce} > /etc/spike-nonce", "mkdir -p /app")
    out = {"modal": modal.__version__, "base": BASE, "limits": LIMITS, "errors": []}
    live = []

    def keep(sb):
        live.append(sb)
        return sb

    try:
        sb, s = start(app, image)
        keep(sb)
        out["start_uncached_s"] = round(s, 2)
        sb.terminate()

        cached = []
        for _ in range(args.starts):
            sb, s = start(app, image)
            keep(sb)
            cached.append(s)
            sb.terminate()
        out["start_cached_s"] = summary(cached)

        # One "session": server on 8080 for the connect-token path, plus a workspace.
        sess, s = start(app, image, encrypted_ports=[8080], workdir="/app")
        keep(sess)
        out["session_start_s"] = round(s, 2)

        rtts = []
        for _ in range(args.pings):
            t = time.perf_counter()
            sess.exec("true").wait()
            rtts.append((time.perf_counter() - t) * 1000)
        out["exec_rtt_ms"] = summary(rtts)

        cat = sess.exec("cat")
        lines = iter(cat.stdout)
        echo = []
        for i in range(args.pings):
            t = time.perf_counter()
            cat.stdin.write(f"k{i}\n".encode())
            cat.stdin.drain()
            got = next(lines)
            echo.append((time.perf_counter() - t) * 1000)
            if f"k{i}" not in got:
                out["errors"].append(f"stdin echo mismatch: {got!r}")
                break
        cat.stdin.write_eof()
        cat.stdin.drain()
        out["stdin_rtt_ms"] = summary(echo)

        try:
            sess.exec("sh", "-c", "nohup python -m http.server 8080 -d /app >/tmp/http.log 2>&1 &").wait()
            creds = sess.create_connect_token(user_metadata={"spike": nonce}, port=8080)
            req = lambda: urllib.request.Request(creds.url, headers={"Authorization": f"Bearer {creds.token}"})
            deadline = time.time() + 30
            while True:
                try:
                    urllib.request.urlopen(req(), timeout=10).read()
                    break
                except Exception:
                    if time.time() > deadline:
                        raise
                    time.sleep(0.5)
            http = []
            for _ in range(args.pings):
                t = time.perf_counter()
                urllib.request.urlopen(req(), timeout=10).read()
                http.append((time.perf_counter() - t) * 1000)
            out["http_rtt_ms"] = summary(http)
            # Without the token the URL must refuse.
            try:
                urllib.request.urlopen(creds.url, timeout=10).read()
                out["errors"].append("connect URL answered without a token")
            except Exception as e:
                out["no_token"] = str(getattr(e, "code", e))
        except Exception as e:  # connect tokens may need a plan feature
            out["errors"].append(f"connect token: {e!r}")

        # Browser path without headers: the plain tunnel URL (a secret path guards it in M2).
        try:
            url = sess.tunnels()[8080].url
            urllib.request.urlopen(url, timeout=10).read()
            tun = []
            for _ in range(args.pings):
                t = time.perf_counter()
                urllib.request.urlopen(url, timeout=10).read()
                tun.append((time.perf_counter() - t) * 1000)
            out["tunnel_rtt_ms"] = summary(tun)
        except Exception as e:
            out["errors"].append(f"tunnel: {e!r}")

        # Can a session have no outbound network and still take inbound terminal traffic?
        try:
            sb = keep(modal.Sandbox.create(app=app, image=image, block_network=True, encrypted_ports=[8080], **LIMITS))
            sb.exec("sh", "-c", "nohup python -m http.server 8080 >/dev/null 2>&1 &").wait()
            url = sb.tunnels(timeout=20)[8080].url
            time.sleep(2)
            urllib.request.urlopen(url, timeout=10).read()
            out["block_network_with_inbound"] = "works"
            sb.terminate()
        except Exception as e:
            out["block_network_with_inbound"] = f"no: {e!r}"[:300]

        # Participant work, then submit = tar of /app.
        sess.exec("sh", "-c", "for i in $(seq 200); do echo line $i > /app/f$i.txt; done; echo ok > /app/answer").wait()
        t = time.perf_counter()
        sess.exec("tar", "-C", "/app", "-cf", "/tmp/work.tar", ".").wait()
        work = sess.filesystem.read_bytes("/tmp/work.tar")
        out["snapshot_s"] = round(time.perf_counter() - t, 2)
        out["snapshot_bytes"] = len(work)

        try:
            t = time.perf_counter()
            snap = sess.snapshot_filesystem()
            out["snapshot_filesystem_s"] = round(time.perf_counter() - t, 2)
            sb, s = start(app, snap)
            keep(sb)
            out["start_snapshot_s"] = round(s, 2)
            p = sb.exec("cat", "/app/answer")
            p.wait()
            if p.stdout.read().strip() != "ok":
                out["errors"].append("snapshot image lost /app/answer")
            sb.terminate()
        except Exception as e:
            out["errors"].append(f"snapshot_filesystem: {e!r}")
        sess.terminate()

        # Verifier: fresh sandbox, no network, the tar written in, check run.
        t = time.perf_counter()
        ver = keep(modal.Sandbox.create(app=app, image=image, block_network=True, **LIMITS))
        ver.filesystem.write_bytes(work, "/tmp/work.tar")
        p = ver.exec("sh", "-c", "tar -C /app -xf /tmp/work.tar && test \"$(cat /app/answer)\" = ok && echo 1")
        p.wait()
        reward = p.stdout.read().strip()
        net = ver.exec("python", "-c", "import urllib.request;urllib.request.urlopen('https://example.com',timeout=5)")
        net.wait()
        out["verify_s"] = round(time.perf_counter() - t, 2)
        out["verify_reward"] = reward
        out["verify_network_blocked"] = net.returncode != 0
        ver.terminate()

        # Fail fast: a failing check -> sandbox gone. Time from the failure to terminated.
        sb = keep(modal.Sandbox.create(app=app, image=image, block_network=True, **LIMITS))
        p = sb.exec("python", "-c", "import sys; sys.exit('syntax error in submission')")
        p.wait()
        t = time.perf_counter()
        sb.terminate()
        while sb.poll() is None and time.perf_counter() - t < 60:
            time.sleep(0.2)
        out["fail_to_terminated_s"] = round(time.perf_counter() - t, 2)
        out["fail_exit_code"] = p.returncode

        # Same with a main process that exits on SIGTERM (a bare `sleep` as PID 1 ignores it, so Modal waits
        # out its grace period before killing).
        sb = keep(modal.Sandbox.create("sh", "-c", "trap 'exit 0' TERM; while :; do sleep 1; done",
                                       app=app, image=image, block_network=True, **LIMITS))
        p = sb.exec("python", "-c", "import sys; sys.exit('syntax error in submission')")
        p.wait()
        t = time.perf_counter()
        sb.terminate()
        while sb.poll() is None and time.perf_counter() - t < 60:
            time.sleep(0.2)
        out["fail_to_terminated_with_trap_s"] = round(time.perf_counter() - t, 2)

        # No outbound network but an open port (the terminal): block_network refuses ports, so try an
        # outbound allowlist holding only loopback.
        try:
            sb = keep(modal.Sandbox.create(app=app, image=image, encrypted_ports=[8080],
                                           outbound_cidr_allowlist=["127.0.0.1/32"], **LIMITS))
            sb.exec("sh", "-c", "nohup python -m http.server 8080 >/dev/null 2>&1 &").wait()
            url = sb.tunnels(timeout=20)[8080].url
            time.sleep(2)
            urllib.request.urlopen(url, timeout=10).read()
            net = sb.exec("python", "-c", "import urllib.request;urllib.request.urlopen('https://example.com',timeout=5)")
            net.wait()
            dns = sb.exec("python", "-c", "import socket;socket.getaddrinfo('example.com',443)")
            dns.wait()
            out["allowlist_inbound_ok"] = True
            out["allowlist_outbound_blocked"] = net.returncode != 0
            out["allowlist_dns_blocked"] = dns.returncode != 0
            t = time.perf_counter()
            sb.terminate()
            time.sleep(1)
            try:
                urllib.request.urlopen(url, timeout=5).read()
                out["tunnel_after_terminate"] = "still answers"
            except Exception as e:
                out["tunnel_after_terminate"] = f"closed ({type(e).__name__})"
        except Exception as e:
            out["allowlist"] = f"error: {e!r}"[:300]

        if args.gpu:
            # One GPU sandbox: start time and that the card is there; terminated at once.
            t = time.perf_counter()
            sb = keep(modal.Sandbox.create(app=app, image=image, gpu=args.gpu, cpu=1, memory=2048, timeout=120))
            p = sb.exec("nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader")
            p.wait()
            out["gpu"] = {"type": args.gpu, "start_s": round(time.perf_counter() - t, 2),
                          "nvidia_smi": p.stdout.read().strip()[:200]}
            t = time.perf_counter()
            sb.terminate()
            while sb.poll() is None and time.perf_counter() - t < 60:
                time.sleep(0.2)
            out["gpu"]["terminated_s"] = round(time.perf_counter() - t, 2)
    except Exception as e:
        out["errors"].append(f"fatal: {e!r}")
    finally:
        for sb in live:
            try:
                sb.terminate()
            except Exception:
                pass

    text = json.dumps(out, indent=2)
    print(text)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text + "\n")
    return 1 if any(e.startswith("fatal") for e in out["errors"]) else 0


if __name__ == "__main__":
    sys.exit(main())
