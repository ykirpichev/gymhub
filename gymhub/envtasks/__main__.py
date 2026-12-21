"""python -m gymhub.envtasks import|check|env-digest|pin|terminal-bench ... (see importer.py, terminalbench.py)."""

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
    chk.add_argument("--jobs", type=int, default=1,
                     help="run this many checks at once (each its own workspace and verifier)")
    dig = sub.add_parser("env-digest", help="the env-<digest> tag CI gives the task's image")
    dig.add_argument("problem")
    pin = sub.add_parser("pin", help="record a CI-built image (repo:env-<digest>@sha256:...) in problem.json")
    pin.add_argument("problem")
    pin.add_argument("image")
    tb = sub.add_parser("terminal-bench", help="Terminal-Bench 2 tasks: compatibility survey and import")
    tb_sub = tb.add_subparsers(dest="tb_command", required=True)
    tb_survey = tb_sub.add_parser("survey", help="assess every task of a pinned terminal-bench-2 checkout")
    tb_survey.add_argument("root")
    tb_survey.add_argument("--json", action="store_true", help="every task's row, not just the summary")
    tb_survey.add_argument("--markdown", action="store_true", help="the compatibility report as Markdown")
    tb_imp = tb_sub.add_parser("import", help="convert tasks and import them into a gym as problems/tb_<task>/")
    tb_imp.add_argument("root")
    tb_imp.add_argument("gym")
    tb_imp.add_argument("tasks", nargs="+")
    tb_par = tb_sub.add_parser("parity", help="Docker + network (CI): GymHub's offline check vs the upstream run")
    tb_par.add_argument("root")
    tb_par.add_argument("work", help="a scratch gym directory")
    tb_par.add_argument("tasks", nargs="+")
    args = parser.parse_args(argv)
    if args.command == "terminal-bench":
        from gymhub.envtasks import terminalbench

        return terminalbench.cli(args)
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
    result = importer.check(Path(args.problem), args.image, args.verify_on, jobs=args.jobs)
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
