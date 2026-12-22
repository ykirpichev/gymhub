"""Check every Rattle lesson and lab with the real compiler.

Runs each lesson program against its expected output and each lab's solution
against its cases, and requires every lab's starter to fail. Needs a prepared
toolchain in /opt/gym/rattle. `--shard 2/5` checks the second fifth.
"""

import argparse
import json
import re
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from deploy.rattle.lesson import COURSE
from gymhub import gymmd
from gymkit import rattle
from gymkit.cpp import CompileError
from gymkit.gym import load_gym


def lesson(course, slug: str) -> str:
    text = course.statement(slug)
    [program] = re.findall(r"^```rattle\n(.*?)^```$", text, re.M | re.S)
    [output] = re.findall(r"^```text\n(.*?)^```$", text, re.M | re.S)
    with tempfile.TemporaryDirectory() as tmp:
        binary = rattle._verify(program, Path(tmp))
        got = rattle._invoke([str(binary)], Path(tmp), 30)
    return "" if got == output else f"printed {got!r}, the lesson says {output!r}"


def lab(problem, starter: Path, code: Path) -> str:
    inputs = [[case[p] for p in problem.params] for case in problem.functional_cases()]
    got = [row.get("result") for row in rattle.grade(problem, code, inputs)]
    expected = json.loads(json.dumps([problem.reference(*row) for row in inputs]))
    got = json.loads(json.dumps(got))
    return "" if got == expected else f"returned {got}, expected {expected}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slugs", nargs="*", help="lessons and labs to check (default: all)")
    parser.add_argument("--shard", default="1/1")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    part, parts = map(int, args.shard.split("/"))
    if not rattle.available():
        raise SystemExit("needs the Rattle toolchain in /opt/gym/rattle and a CPU with AVX2")

    with tempfile.TemporaryDirectory() as tmp:
        course = gymmd.build(COURSE.read_text(), Path(tmp) / "rattle")
        gym = load_gym(course.root)

        def check(item) -> tuple[str, float, str]:
            slug, step = item
            began = time.monotonic()
            try:
                if step == "lesson":
                    problem = lesson(course, slug)
                else:
                    files = {"solution": course.references(slug)["rattle"],
                             "starter": course.root / "problems" / slug / "starter/solution.rt"}
                    problem = lab(gym.load(slug), files["starter"], files[step])
            except CompileError as exc:
                problem = str(exc)
            if step == "starter":
                problem = "" if problem else "the starter already passes"
            return f"{slug} ({step})", time.monotonic() - began, problem

        items = []
        for slug in args.slugs or course.slugs():
            items += [(slug, step) for step in
                      (["lesson"] if course.meta(slug)["kind"] == "lesson" else ["solution", "starter"])]
        items = items[part - 1::parts]
        failed = 0
        with ThreadPoolExecutor(args.jobs) as pool:
            for name, seconds, problem in pool.map(check, items):
                print(f"{'FAIL' if problem else 'ok  '} {seconds:5.1f} s  {name}", flush=True)
                if problem:
                    failed += 1
                    print(problem, flush=True)
    print(f"{len(items) - failed} of {len(items)} checks passed")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
