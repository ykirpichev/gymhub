"""Print a Rattle lesson's main.rt, or run it on the pinned Modal worker."""

import argparse
import re
import sys
import tempfile
from pathlib import Path

from gymhub import gymmd

COURSE = Path(__file__).resolve().parents[2] / "gymhub/curricula/rattle.gym.md"


def lesson_sources() -> dict[str, str]:
    course = gymmd.compile_text(COURSE.read_text())
    sources = {}
    for exercise in course.exercises:
        if exercise.meta["kind"] == "lesson":
            [program] = re.findall(r"^```rattle\n(.*?)^```$", exercise.statement, re.M | re.S)
            sources[exercise.slug] = program
    return sources


def run_modal(program: str) -> int:
    try:
        import modal
    except ModuleNotFoundError as exc:
        if exc.name != "modal":
            raise
        raise SystemExit("Install and authenticate the Modal SDK, or omit --modal to print the program.") from None

    from gymhub.runner import modal_rattle, pooled

    app = modal_rattle._app(modal)
    image = modal_rattle._prepared_image(modal, app)
    box = modal.Sandbox.create(
        "sleep", "infinity", app=app, image=image, block_network=True,
        cpu=(4, 4), memory=(16384, 16384), timeout=300,
    )
    try:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "main.rt").write_text(program)
            pooled._copy_package("gymkit", folder)
            modal_rattle._upload(box, folder)
        process = box.exec("python3", "-u", "-c", modal_rattle.LESSON_RUNNER, workdir="/tmp/work")
        sys.stdout.write(process.stdout.read())
        sys.stderr.write(process.stderr.read())
        return process.wait()
    finally:
        box.terminate()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", help="lesson name, or - for an edited program on standard input")
    parser.add_argument("--modal", action="store_true",
                        help="send the program and grader to Modal and run it (compute charges may apply)")
    args = parser.parse_args()
    if args.lesson == "-":
        program = sys.stdin.read()
    else:
        sources = lesson_sources()
        if args.lesson not in sources:
            parser.error("choose a lesson from " + ", ".join(sources))
        program = sources[args.lesson]
    if args.modal:
        return run_modal(program)
    sys.stdout.write(program)
    return 0


if __name__ == "__main__":
    sys.exit(main())
