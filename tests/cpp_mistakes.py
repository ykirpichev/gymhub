"""Write the fingerprints of the C++ course's wrong solutions into the course (gymkit/mistakes.py).

    python tests/cpp_mistakes.py [lab ...]        # all labs take about 20 minutes on 4 cores

Run it for a lab after its cases, its harness or its wrong solutions (tests/test_cpp_course_mutants.py) change.
Wrong solutions that don't compile, crash or run out of time have no fingerprint: their output names the cause.
Labs that measure time or use the machine's SIMD width have none either: there, a mistake's answers differ by machine.
"""

import json
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gymhub import courses, packages  # noqa: E402
from gymkit import cpp, mistakes  # noqa: E402
from gymkit.gym import load_gym  # noqa: E402
from tests.test_cpp_course_mutants import MUTANTS, edited  # noqa: E402

COURSE = Path(__file__).resolve().parents[1] / "gymhub" / "curricula" / "cpp.gym.md"
MACHINE = re.compile(r"sleep_for|steady_clock|SO_RCVTIMEO|<experimental/simd>")


def answers(problem, inputs, source, folder):
    """The fingerprint of a solution, or None if it has no stable one."""
    path = folder / "solution.cpp"
    folder.mkdir()
    path.write_text(source)
    leaks = cpp.checks_leaks(problem.directory)
    try:
        exe = cpp.build(problem.directory, path, "test")
        prints = {mistakes.fingerprint(cpp.run(exe, inputs, timeout=30, leaks=leaks)) for _ in range(2)}
    except (cpp.CompileError, cpp.RunError):
        return None
    return prints.pop() if len(prints) == 1 else None


def known(course, gym, slug, folder, pool):
    problem = gym.load(slug)
    if any(MACHINE.search(path.read_text()) for path in (cpp.harness_path(problem.directory), course.references(slug)["cpp"])):
        return {}
    inputs = [[case[name] for name in problem.params] for case in problem.functional_cases()]
    names = [name for name in MUTANTS[slug] if not re.match(r"(compile|slow|hang): ", name)]
    sources = [course.starters(slug)["cpp"], *(edited(course, slug, MUTANTS[slug][name]) for name in names)]
    starter, *prints = pool.map(lambda item: answers(problem, inputs, item[1], folder / f"{slug}-{item[0]}"), enumerate(sources))
    found = {}
    for name, value in zip(names, prints):
        if value and value != starter:  # an unchanged starter isn't a mistake
            found[value] = f"{found[value]}, or {name}" if value in found else name
    return found


def write(text, slug, found):
    start = re.search(rf"^id: {slug}$", text, re.M).start()
    grader = text.index("```cpp file=cpp/harness.cpp\n", start)
    before = re.sub(r"```json file=mistakes\.json\n.*?```\n", "", text[start:grader], flags=re.S)
    block = f"```json file=mistakes.json\n{json.dumps(found, indent=1, ensure_ascii=False)}\n```\n" if found else ""
    return text[:start] + before + block + text[grader:]


def main(slugs):
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        [source] = courses.courses(only=["cpp"])
        course = packages.unpack(courses._pack(source), Path(tmp) / "cpp")
        gym = load_gym(course.root)
        for slug in slugs or MUTANTS:
            found = known(course, gym, slug, Path(tmp), pool)
            COURSE.write_text(write(COURSE.read_text(), slug, found))
            print(f"{slug}: {len(found)} of {len(MUTANTS[slug])}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
