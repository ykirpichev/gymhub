"""Cross-check the lessons, downloadable CPU lab and its independent oracle."""
import shutil
import subprocess
import sys
from zipfile import ZipFile

import pytest

from examples.rv32 import lab, package
from gymhub import courses, packages
from gymhub.runner.validate import validate
from gymkit.gym import load_gym


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["computer-architecture"])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("architecture"))


def test_course_and_answer_keys(course):
    assert not course.manifest["requires"]["gpu"]
    result = validate(course.root)
    assert result["ok"] and not result["warnings"], result["checks"]
    assert len(result["enrich"]) == 11
    assert len(course.slugs()) == 42
    lessons = [s for s in course.slugs() if course.meta(s)["kind"] == "lesson"]
    assert len(lessons) == 22
    assert all("Show the reasoning" in course.statement(slug) for slug in lessons)
    for slug in course.slugs():
        if slug in result["enrich"]:
            assert course.hints(slug) and course.editorial(slug)
        elif course.meta(slug)["kind"] != "lesson":
            assert course.answer_key(slug)["explanation"]
    blanks = course.answer_key("sub_decode")["blanks"]
    assert [b["answers"] for b in blanks.values()] == [["25"], ["14"], ["100"]]
    assert "/static/rv32-lab.zip" in course.statement("cpu_project")


def test_every_aligned_branch_and_immediate_signs(course):
    gym = load_gym(course.root)
    decode = gym.load("imm_gen").reference
    encode = gym.load("assemble_bne").reference
    for delta in range(-4096, 4096, 4):
        word = lab.encode(("bne", 1, 2, delta))
        assert encode(4096, 4096 + delta, 1, 2) == word
        assert decode(word) == delta
    for op in ("lw", "sw", "addi", "jalr"):
        for delta in range(-2048, 2048):
            assert decode(lab.encode((op, 31, 19, delta))) == delta
    for delta in (-1048576, -2048, -4, 0, 4, 2048, 1048572):
        assert decode(lab.encode(("jal", 31, delta))) == delta


def test_reduction_matches_lessons(course):
    gym = load_gym(course.root)
    run = gym.load("run_loop").reference
    timing = gym.load("cycle_model").reference
    interlock = gym.load("stall_unit").reference
    for _, name, program, data in lab.programs():
        if name not in ("scheduled", "sum"):
            continue
        retired, stores = lab.interpret(program, data)
        assert stores == [(12, 8)]
        end, total, memory, visits = run(program[:-1], [n & lab.MASK for n in data] + [0], 50)
        assert (end, total, memory[-1]) == (24, 8, 8)
        assert visits + [24] == [r[0] for r in retired]
        trace = []
        for pc, word, rd, value in retired:
            op, *args = program[pc//4]
            a = args[0] if op == "bne" else 0 if op == "jal" else args[1]
            b = {"bne": args[1], "sw": args[0], "add": args[-1]}.get(op, 0)
            redirect = op == "jal" or retired[len(trace)+1][0] != pc+4
            trace.append([rd if op == "lw" else 0, a, b, int(redirect)])
        assert timing(trace)[-1] == (26 if name == "sum" else 23)
        stalls = [i for i in range(1, 15) if interlock(retired[i-1][1], 1, retired[i][1], 1)]
        assert stalls == ([2, 6, 10] if name == "sum" else [])


def test_download_is_current():
    assert package.starter() == (package.ROOT / "cpu.sv").read_text()
    with ZipFile(package.ZIP) as kit:
        for name in ("README.md", "cpu.sv", "tb.sv", "lab.py", "solution/cpu.sv"):
            assert kit.read("rv32-lab/" + name) == (package.ROOT / name).read_bytes()


@pytest.mark.skipif(not (shutil.which("verilator") or shutil.which("verilator-cli")), reason="requires Verilator")
def test_downloaded_cpu(tmp_path):
    with ZipFile(package.ZIP) as kit:
        kit.extractall(tmp_path)
    folder = tmp_path / "rv32-lab"

    def run(*options):
        return subprocess.run([sys.executable, "lab.py", *options], cwd=folder, capture_output=True,
                              text=True, timeout=150)

    # Stage 1 runs stage 0 first. The starter should compile and fail at the first R operation.
    starter = run("--stage", "1")
    assert "PASS smoke" in starter.stdout and starter.returncode != 0, starter.stderr
    assert "alu: retirement 5" in starter.stderr
    solution = run("--reference")
    assert solution.returncode == 0 and "PASS all 19 programs" in solution.stdout, solution.stderr
    assert "26 cycles,  3 stalls" in solution.stdout and "23 cycles,  0 stalls" in solution.stdout
