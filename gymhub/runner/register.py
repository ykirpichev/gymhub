"""Register this machine with a board from a one-time code, as the worker container does at its first
start (deploy/worker/entrypoint.sh): the code from "Add a worker" on the Compute page becomes a worker
token, kept in ~/.config/gymhub/worker-token (mode 600), and the machine's name next to it.

    python -m gymhub.runner.register --api https://<board> --code ABCD-1234

Does nothing when a token is already stored, so a container that restarts keeps its registration
(the code works once). Exit status 78 (EX_CONFIG) when the board refuses the code.
"""

import argparse
import json
import os
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path.home() / ".config" / "gymhub"  # worker-token and worker-name
EXIT_REFUSED = 78


def register(api: str, code: str, host: str | None = None, timeout: float = 30) -> dict:
    """POST the code to the board's /v1/register: {"worker_id", "token", "name"}."""
    body = json.dumps({"code": code.strip().upper(), "host": (host or socket.gethostname())[:120]}).encode()
    request = urllib.request.Request(api.rstrip("/") + "/v1/register", data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        return json.load(reply)


def save(reply: dict, config: Path) -> None:
    config.mkdir(parents=True, exist_ok=True, mode=0o700)
    token = config / "worker-token"
    fd = os.open(token, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as out:
        out.write(reply["token"] + "\n")
    (config / "worker-name").write_text(reply.get("name", "") + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m gymhub.runner.register", description=__doc__.splitlines()[0])
    parser.add_argument("--api", default=os.environ.get("GYMHUB_API"), help="The board's URL (GYMHUB_API)")
    parser.add_argument("--code", default=os.environ.get("GYMHUB_CODE"), help="The one-time code (GYMHUB_CODE)")
    args = parser.parse_args(argv)
    token = CONFIG / "worker-token"
    if token.is_file() and token.read_text().strip():
        if args.code:  # a new code next to an old registration: say which one wins
            print("worker: already registered, so GYMHUB_CODE is not used. To register this machine again, "
                  "remove the container and its volume (docker rm -f gymhub-worker && docker volume rm gymhub-worker) "
                  "and run the new command.", file=sys.stderr)
        return 0
    if not args.api or not args.code:
        print("worker: no worker token yet. Set GYMHUB_API (the board's URL) and GYMHUB_CODE (from \"Add a worker\" "
              "on the board's Compute page).", file=sys.stderr)
        return EXIT_REFUSED
    try:
        reply = register(args.api, args.code)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        if exc.code in (301, 302, 303, 307, 308):
            detail = "the board redirected to a sign-in page (IAP): use its worker URL, the one the Compute page shows"
        print(f"worker: the board refused the code (HTTP {exc.code}): {detail}. Codes work once and expire after "
              "10 minutes: create a new one on the Compute page and start the container again with it.", file=sys.stderr)
        return EXIT_REFUSED
    except (urllib.error.URLError, OSError) as exc:
        print(f"worker: could not reach the board at {args.api}: {exc}", file=sys.stderr)
        return 1
    save(reply, CONFIG)
    print(f"worker: registered as {reply.get('name')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
