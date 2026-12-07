"""python -m gymhub.envtasks import|check|env-digest|pin ... (see importer.py)."""

import argparse
import json
import sys
from pathlib import Path

from gymhub.envtasks import importer


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m gymhub.envtasks")
    sub = parser.add_subparsers(dest="command", required=True)
    imp = sub.add_parser("import", help="copy a Harbor task into a gym's problems/<slug>/")
    imp.add_argument("task")
    imp.add_argument("gym")
    imp.add_argument("slug")
    imp.add_argument("--title", required=True)
    imp.add_argument("--difficulty", default="medium", choices=["easy", "medium", "hard"])
    imp.add_argument("--summary", default="")
    imp.add_argument("--minutes", type=int)
    imp.add_argument("--source-url", default="")
    imp.add_argument("--source-commit", default="")
    imp.add_argument("--license", default="")
    chk = sub.add_parser("check", help="in Docker: starter fails, reference passes, wrong answers fail")
    chk.add_argument("problem")
    chk.add_argument("--image", help="a pinned image to use instead of building task/environment")
    chk.add_argument("--verify-on", choices=["docker", "modal"], default="docker",
                     help="where the checks run (modal: Modal sandboxes from the pinned image, as the Modal task host)")
    dig = sub.add_parser("env-digest", help="the env-<digest> tag CI gives the task's image")
    dig.add_argument("problem")
    pin = sub.add_parser("pin", help="record a CI-built image (repo:env-<digest>@sha256:...) in problem.json")
    pin.add_argument("problem")
    pin.add_argument("image")
    args = parser.parse_args(argv)
    if args.command == "env-digest":
        print(importer.env_digest(Path(args.problem)))
        return 0
    if args.command == "pin":
        try:
            importer.pin(Path(args.problem), args.image)
        except importer.TaskImportError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"pinned {args.image}")
        return 0
    if args.command == "import":
        source = {k: v for k, v in {"url": args.source_url, "commit": args.source_commit, "license": args.license}.items() if v}
        try:
            dest = importer.import_task(Path(args.task), Path(args.gym), args.slug, args.title, args.difficulty,
                                        args.summary, args.minutes, source)
        except importer.TaskImportError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"imported into {dest}")
        return 0
    result = importer.check(Path(args.problem), args.image, args.verify_on)
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
