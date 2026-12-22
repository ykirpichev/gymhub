"""Rattle labs keep the starter interface and require a checked executable."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from gymhub import courses, gymmd, packages, routing
from gymkit import rattle
from gymkit.cpp import CompileError
from gymkit.gym import load_gym


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["rattle"])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("rattle"))


def header(starter):
    return rattle._header(rattle._plain(rattle._split(starter)[0]))


def test_course(course, tmp_path):
    assert packages.validate_upload(course) == []
    assert packages.requirements(course) == routing.requirements("rattle", None, "rattle") == {
        "tools": ["rattle"], "gpu": False, "arch": "amd64", "os": "linux", "avx2": True,
    }
    tracks = course.manifest["tracks"]
    assert len(tracks) == 28
    assert tracks[0]["exercises"][:2] == ["why_proofs", "battery_gauge"]
    assert tracks[1]["exercises"][0] == "first_program"
    assert load_gym(course.root).lang("rattle").kind == "rattle"
    rebuilt = gymmd.build(gymmd.export(course), tmp_path / "rebuilt")
    labs = []
    for slug in course.slugs():
        kind = course.meta(slug)["kind"]
        if kind == "code":
            labs.append(slug)
            assert course.hints(slug) and course.editorial(slug)
            assert set(course.starters(slug)) == set(course.references(slug)) == {"rattle"}
            assert rebuilt.starters(slug) == course.starters(slug)
            assert rebuilt.references(slug)["rattle"].read_text() == course.references(slug)["rattle"].read_text()
    assert len(labs) == 120 and labs[-2:] == ["search_rows", "parallel_search"]
    contracts = [slug for slug in labs if rattle._contract(header(course.starters(slug)["rattle"]))]
    assert len(contracts) == 75 and contracts[-2:] == ["exact_visits", "search_rows"]
    for track in tracks:
        assert course.meta(track["exercises"][0])["kind"] == "lesson"
        activities = track["exercises"]
        assert len(set(labs).intersection(activities)) >= 2
        assert [course.meta(slug)["kind"] for slug in activities] == ["lesson", "code"] * (len(activities) // 2)
        assert sum(course.statement(slug).count("**Chapter check**") for slug in activities) == 1


def test_lab_drivers(course):
    """Exercise the real cases and fixed headers even without the proof image."""
    gym = load_gym(course.root)
    for slug in course.slugs():
        if course.meta(slug)["kind"] != "code":
            continue
        problem = gym.load(slug)
        inputs = [[case[p] for p in problem.params] for case in problem.functional_cases()]
        starter = course.starters(slug)["rattle"]
        solution = course.references(slug)["rattle"].read_text()
        assert inputs and starter != solution
        rattle._program(starter, starter, inputs)
        rattle._program(solution, starter, inputs)
        _, mode = rattle._interface(header(starter))
        for row in inputs:
            expected = problem.reference(*row)
            output = " ".join(map(str, expected)) if mode == "mutable" else json.dumps(expected)
            assert rattle._result(output, mode) == expected


def test_project_drivers(course):
    read = course.starters("read_journal")["rattle"]
    code = rattle._program(read, read, [[None], [[]], [[0, 255]]])
    assert 'solve("input-0.bin")' in code and 'write("input-0.bin"' not in code
    assert 'write("input-1.bin", data1)' in code and "let data1: &[u8] = &[];" in code
    assert "let data2: &[u8] = &[0, 255];" in code
    export = course.starters("journal_export")["rattle"]
    code = rattle._program(export, export, [[None], [[49]]])
    assert 'solve("input-0.bin", "output-0.bin")' in code
    assert 'std::fs::read("output-1.bin").unwrap()' in code
    tcp = course.starters("tcp_service")["rattle"]
    code = rattle._program(tcp, tcp, [[[2, 0, 9]], [[]]])
    assert code.count("fn exchange(") == 1 and "exchange(&[2, 0, 9])" in code
    assert "Ipv4Addr::LOCALHOST, 0u16" in code
    assert code.index("Shutdown::Write") < code.index("solve(server)") < code.index("read_to_end(&mut client")
    for starter in (read, export, tcp):
        for invalid in ("../path", "127.0.0.1:80", [False], [-1], [0] * 257):
            with pytest.raises(CompileError, match="case 1"):
                rattle._program(starter, starter, [[invalid]])
        with pytest.raises(CompileError, match="signature"):
            rattle._program(starter.removeprefix("#[unconfined]\n"), starter, [[[]]])
    with pytest.raises(CompileError, match="1 arguments"):
        rattle._program(export, export, [[[], "out"]])
    with pytest.raises(CompileError, match="expected a list"):
        rattle._program(tcp, tcp, [[None]])


@pytest.mark.parametrize("mode, row", [
    ("tcp", "[0]"), ("tcp", "[0, [256]]"), ("tcp", "[true, []]"),
    ("file_output", "[0, 1]"), ("file_output", "[0, [], []]"),
    ("Vec<u8>", "[null]"), ("Vec<u8>", "[-1]"), ("Vec<u8>", "[[]]"),
    ("u8", "false"), ("u8", "0.0"), ("mutable", "1 256"), ("mutable", "[1, 2]"),
])
def test_malformed_driver_output(mode, row):
    with pytest.raises(CompileError, match="Malformed output"):
        rattle._result(row, mode)


def test_project_boundaries(course):
    gym = load_gym(course.root)
    read = gym.load("read_journal").reference
    assert read(None) == [1] and read([]) == [0]
    export = gym.load("journal_export").reference
    assert export(None) == [255, []]
    assert export(list(b"\n+1\n255\n256\n 5\n00\n\xff")) == [4, [255, 0]]
    assert export(list(b"x\n" * 128)) == [128, []]
    service = gym.load("tcp_service").reference
    assert service([0, 1, 7, 2, 4]) == [1, []]
    assert service([0, 1, 7, 2, 4, 3]) == [0, [0, 7, 4]]
    assert service([]) == [0, []]
    report = gym.load("worker_report").reference
    assert report([8], 8) == [0, 0, 0, 1]
    assert report([2, 9, 8, 1, 7], 7) == [1, 1, 1, 2]
    dispatch = gym.load("async_dispatch").reference
    assert dispatch([0, 0, 1, 0], 0) == [0, 0, 0]
    assert dispatch([255, 0, 1], 255) == [255, 255, 0]
    search = gym.load("parallel_search").reference
    assert search(None) == search(list(b"\nempty query")) == [0, []]
    assert search(list(b"X\nX1\nXX\nA\nX1")) == [3, list(b"X1\nXX\nX1\n")]


def test_slice_driver(course):
    src = course.references("first_alarm")["rattle"].read_text()
    code = rattle._program(src, src, [[[], 5], [[0, 255], 42], [[1] * 256, 2]])
    assert "solve(&[], 5)" in code and "solve(&[0, 255], 42)" in code
    for invalid in (0, "1", [True], [1.5], [256], [-1], [[0]], [0] * 257):
        with pytest.raises(CompileError, match="case 1: expected a list"):
            rattle._program(src, src, [[invalid, 0]])
    with pytest.raises(CompileError, match="expected unsigned bytes"):
        rattle._program(src, src, [[[0], [1]]])
    with pytest.raises(CompileError, match="2 arguments"):
        rattle._program(src, src, [[[]]])


def test_practice_headers_and_local_helpers(course):
    src = course.references("digit_sum")["rattle"].read_text()
    assert "fn sum(" in rattle._program(src, src, [[208]])
    dialect = "#![dialect(Rust)]\n"
    for changed in (src + "fn main() {}", dialect + src, src.replace("fn sum", "unsafe fn sum")):
        with pytest.raises(CompileError, match="solution.rt"):
            rattle._program(changed, src, [[208]])
    channel = course.references("channel_job")["rattle"].read_text()
    with pytest.raises(CompileError, match="signature"):
        rattle._program(channel.removeprefix(dialect), channel, [[[], 0]])
    total = course.starters("space_left")["rattle"]
    with pytest.raises(CompileError, match="signature"):
        rattle._program("pub fn solve(capacity: u8, used: u8) -> u8 { 0 }", total, [[0, 0]])


def test_contracts_of_functions_that_join_threads(course):
    source = course.references("zone_report")["rattle"].read_text()
    starter = course.starters("zone_report")["rattle"]
    assert "#[total]\n    fn below" in rattle._program(source, starter, [[[7], 7]])
    for old, new in [("2 < this-call", "9 < this-call"), ("panics_only_if { ⊥ }", "panics_only_if { ⊤ }"),
                     ("    total_if { 2 < this-call.lock_limit }\n", ""), ("length data.now ≤ 255", "length data.now ≤ 9")]:
        assert old in source
        with pytest.raises(CompileError, match="signature"):
            rattle._program(source.replace(old, new, 1), starter, [[[7], 7]])
    # A practice function has no contract, and a learner can't add one.
    practice = course.references("worker_report")["rattle"].read_text()
    assert not rattle._contract(rattle._header(practice))
    added = practice.replace("-> Vec<u8> {", "-> Vec<u8>\n    total_if { ⊤ }\n    panics_only_if { ⊥ }\n    ensures { ⊤ }\n{", 1)
    with pytest.raises(CompileError, match="signature"):
        rattle._program(added, practice, [[[7], 7]])


def test_unsafe_only_in_contract_labs(course):
    # The checker proves each unsafe use. Practice labs still reject the word (above).
    source = course.references("guarded_read")["rattle"].read_text()
    assert "get_unchecked" in rattle._program(source, course.starters("guarded_read")["rattle"], [[[4, 9], 1]])


def test_sequence_and_parallel_boundaries(course):
    gym = load_gym(course.root)
    assert gym.load("scan_sum").reference([1, 0, 2, 255, 9]) == 3
    assert gym.load("utf8_length").reference([195, 169]) == 1
    assert gym.load("utf8_length").reference([195]) == 255
    assert gym.load("parse_label").reference([48], 91) == 0
    assert gym.load("sorted_rank").reference([0] * 256, [1, 0]) == [255, 0]
    assert gym.load("stack_check").reference([1, 2, 3, 4]) == 0
    assert gym.load("parallel_peak").reference([]) == 0
    assert gym.load("channel_job").reference([8, 2, 6], 6) == 14
    merge = gym.load("parallel_distinct").reference
    assert merge([2, 2, 7, 7, 3, 0]) == 3
    assert merge(list(range(256))) == 255


def test_algorithm_and_shift_boundaries(course):
    gym = load_gym(course.root)
    search = gym.load("lower_bound").reference
    assert [search(2, 5, 5, key) for key in (2, 3, 5, 6)] == [0, 1, 1, 3]
    with pytest.raises(ValueError):
        search(2, 5, 3, 4)
    shift = gym.load("dock_shift").reference
    accepted, used = shift(9, 10, 4, 8)
    assert (accepted, used) == (5, 10)
    assert shift(used, 10, 3, 1) == [1, 8]
    assert shift(255, 255, 255, 255) == [255, 255]
    with pytest.raises(ValueError):
        shift(5, 10, 6, 0)


def test_fixed_contract(course):
    src = course.references("space_left")["rattle"].read_text()
    solution = "// note\n" + src.replace("used ≤", "used  ≤").replace("    capacity - used", "    prove! { used ≤ capacity };\n    capacity - used")
    code = rattle._program(solution, src, [[12, 5]])
    assert code.startswith(solution.replace("// note", " " * 7)) and "solve(12, 5)" in code
    for changed in [src.replace("≤", "<"), src.replace("result", "0"),
                    src.replace("#[total]", ""), src.replace("capacity: u8", "capacity: u32"),
                    src + "fn main() {}", src + "/*"]:
        with pytest.raises(CompileError, match="solution.rt"):
            rattle._program(changed, src, [[12, 5]])
    with pytest.raises(CompileError, match="unsigned bytes"):
        rattle._program(src, src, [[-1, 5]])


def test_proof_files(course, tmp_path, monkeypatch):
    starter = course.starters("peak_proof")["rattle"]
    solution = course.references("peak_proof")["rattle"].read_text()
    code, files = rattle._split(rattle._program(solution, starter, [[[3, 9]]]))
    assert "fn main()" in code and "//@" not in code
    assert list(files) == ["specs/Lib.antt", "proofs/Invariants.antt"] and "peak" in files["specs/Lib.antt"]
    invariants = "//@ proofs/Invariants.antt"
    for changed, message in [
        (solution.replace("peak [] = 0", "peak [] = 1"), "restore the starter’s specs/Lib.antt"),
        (solution.replace("abbrev pub peak", "-- abbrev pub peak"), "restore the starter’s specs/Lib.antt"),
        (solution.split(invariants)[0], "keep the starter’s //@ lines"),
        (solution + "//@ proofs/Lib.antt\n", "keep the starter’s //@ lines"),
        (solution + invariants + "\n", "at most once"),
        (solution.replace(invariants, "//@ ../inputs/x.antt"), "at most once"),
        (solution.replace("//@ specs", "#[unconfined] fn extra() {}\n//@ specs"), "only the body"),
    ]:
        assert changed != solution
        with pytest.raises(CompileError, match=re.escape(message)):
            rattle._program(changed, starter, [[[3]]])

    # A proof error names the line in the editor as well as the one in the proof file.
    line = next(i for i, text in enumerate(solution.splitlines(), 1) if "loop-x =" in text)
    inner = files["proofs/Invariants.antt"].strip().splitlines()
    inner = next(i for i, text in enumerate(inner, 1) if "loop-x =" in text)
    assert rattle._locate(f" --> proofs/Invariants.antt:{inner}:3", solution).endswith(f"(solution.rt:{line}:3)")
    assert rattle._locate("solution.rt:2:1 proofs/Lib.antt:1:1", solution) == "solution.rt:2:1 proofs/Lib.antt:1:1"

    monkeypatch.setattr(rattle, "ROOT", tmp_path / "root")
    for folder in ("inputs", "proofs"):
        (tmp_path / "root" / folder).mkdir(parents=True)
    (tmp_path / "root/proofs/Lib.antt").write_text("default\n")
    (tmp_path / "root/actions.json").write_text(json.dumps({s: [s, "--checked-logic", "logic"] for s in ("theorem", "verdict")}))
    work = tmp_path / "work"
    work.mkdir()
    calls = []

    def invoke(command, folder, timeout):
        calls.append(command[1:])
        (work / f"dock.{command[1]}").touch()
        return ""

    monkeypatch.setattr(rattle, "_invoke", invoke)
    rattle._verify(solution, work)
    assert calls == [["theorem", "--spec", "Lib.antt=lab/specs/Lib.antt", "--antt", "Invariants.antt=lab/proofs/Invariants.antt",
                      "--checked-logic", "logic"], ["verdict", "--checked-logic", "logic"]]
    assert (work / "lab/proofs/Lib.antt").read_text() == "default\n"
    assert (work / "lab/specs/Lib.antt").read_text().startswith("from Prim")


def test_helper_types_in_contract_labs(course):
    source = course.references("bin_invariant")["rattle"].read_text()
    starter = course.starters("bin_invariant")["rattle"]
    assert "ghost fits" in rattle._program(source, starter, [[9, 4, 200]])
    for attribute in ("#[unconfined]", "#[partial]", "#[derive(Drop)] #![total]"):
        with pytest.raises(CompileError, match="only the body"):
            rattle._program(source.replace("#[derive(Drop)]", attribute), starter, [[9, 4, 200]])


def test_labs_with_several_source_files(course, tmp_path, monkeypatch):
    starter = course.starters("quota_module")["rattle"]
    solution = course.references("quota_module")["rattle"].read_text()
    row = [[9, 4, 3]]
    code, files = rattle._split(rattle._program(solution, starter, row))
    assert code.count("mod quota;") == 1 and "solve(9, 4, 3)" in code
    assert list(files) == ["src/quota.rt"] and "ghost Quota" in files["src/quota.rt"]
    module = "//@ src/quota.rt"
    for changed, message in [
        (solution.replace("quota.take(second);", ""), "restore the first file"),
        (solution.replace("ensures { result ≡ limit - (first + second) }", "ensures { ⊤ }"), "restore the first file"),
        (solution.split(module)[0], "keep the starter’s //@ lines"),
        (solution + "//@ src/more.rt\nfn more() {}\n", "keep the starter’s //@ lines"),
        (solution.replace(module, "//@ src/main.rt"), "at most once"),
        (solution.replace(module, "//@ src/../quota.rt"), "at most once"),
        (solution + "mod more;\n", "a module can have"),
        (solution + "extern crate more;\n", "a module can have"),
        (solution + "unsafe extern fn more() {}\n", "a module can have"),
        (solution + "#[path(more)] fn more() {}\n", "a module can have"),
        (solution + "#[unconfined] fn more() {}\n", "a module can have"),
        (solution + "}\n", "src/quota.rt: check the braces of this module"),
        (solution + "fn more() {\n", "src/quota.rt: check the braces of this module"),
        (solution.replace("impl Quota", "}\nimpl Quota"), "src/quota.rt: check the braces of this module"),
        (solution + 'fn more() { print("{") }\n', "src/quota.rt: write comments"),
        # A line ends where the compiler ends it, so that a comment can't swallow the next one.
        (solution.replace("your module.\n", "your module.\u2028"), "restore the first file"),
    ]:
        assert changed != solution
        with pytest.raises(CompileError, match=re.escape(message)):
            rattle._program(changed, starter, row)

    # A given module comes back unchanged. Another one is the learner's.
    starter = course.starters("pair_budget")["rattle"]
    solution = course.references("pair_budget")["rattle"].read_text()
    row = [[[1, 9], 10]]
    rattle._program(solution.replace("let mut left = 0;", "let mut left = 0 + 0;"), starter, row)
    with pytest.raises(CompileError, match="restore the starter’s src/shelf.rt"):
        rattle._program(solution.replace("self.coins -= 1;", ""), starter, row)

    # An error in a module names the line in the editor.
    line = next(i for i, text in enumerate(solution.splitlines(), 1) if "let mut left" in text)
    inner = rattle._split(solution)[1]["src/pairs.rt"].strip().splitlines()
    inner = next(i for i, text in enumerate(inner, 1) if "let mut left" in text)
    assert rattle._locate(f" --> src/pairs.rt:{inner}:5", solution).endswith(f"(solution.rt:{line}:5)")

    monkeypatch.setattr(rattle, "ROOT", tmp_path / "root")
    for folder in ("inputs", "proofs"):
        (tmp_path / "root" / folder).mkdir(parents=True)
    (tmp_path / "root/actions.json").write_text(json.dumps({s: [s, "--checked-logic", "logic"] for s in ("theorem", "verdict")}))
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setattr(rattle, "_invoke", lambda command, folder, timeout: (work / f"dock.{command[1]}").touch() or "")
    rattle._verify(solution, work)
    assert sorted(path.name for path in (work / "lab/src").iterdir()) == ["main.rt", "pairs.rt", "shelf.rt"]
    assert (work / "lab/src/pairs.rt").read_text().splitlines()[inner - 1].strip() == "let mut left = 0;"


def test_limits_on_system_calls_are_fixed(course):
    starter = course.starters("quiet_rules")["rattle"]
    solution = course.references("quiet_rules")["rattle"].read_text()
    # A practice lab's module may do IO. The list in specs says how much.
    assert "#[unconfined]\npub fn load" in rattle._program(solution, starter, [[[5, 7]]])
    for changed in (solution.replace('("rules", allocations)', '("rules", unrestricted)'),
                    solution.replace('  ("rules", allocations),\n', "")):
        assert changed != solution
        with pytest.raises(CompileError, match="restore the starter’s specs/Allows.antt"):
            rattle._program(changed, starter, [[[5, 7]]])
    with pytest.raises(CompileError, match="mod and use lines"):
        rattle._program(solution.replace("mod store;", "mod store;\nuse rules::accepted;"), starter, [[[5, 7]]])
    with pytest.raises(CompileError, match="restore the starter’s specs/Lib.antt"):
        rattle._program(solution.replace("pub mod Allows", ""), starter, [[[5, 7]]])


def test_worker_required(course, monkeypatch):
    monkeypatch.setattr(rattle, "available", lambda: False)
    with pytest.raises(CompileError, match="AVX2"):
        rattle.grade(None, None, [])


def test_proof_before_execution(course, tmp_path, monkeypatch):
    monkeypatch.setattr(rattle, "available", lambda: True)
    monkeypatch.setattr(rattle, "ROOT", tmp_path)
    (tmp_path / "inputs").mkdir()
    (tmp_path / "actions.json").write_text(json.dumps({name: [name, "--checked-logic", "logic"]
                                                       for name in ("theorem", "verdict")}))
    calls = []

    def invoke(command, work, timeout):
        if len(command) == 1:
            assert command[0] == str(work / "dock.verdict")
            calls.append("execution")
            return "4 254\n"
        step = command[1]
        calls.append(step)
        source = (work / "lab/src/main.rt").read_text()
        assert "solve(&mut stock0, 254, 9)" in source and "value0, stock0" in source
        if "prove!" in source:
            raise CompileError("unclosed goal")
        (work / f"dock.{step}").touch()
        return ""

    monkeypatch.setattr(rattle, "_invoke", invoke)
    gym = load_gym(course.root)
    problem = gym.load("admit_batch")
    path = course.references(problem.slug)["rattle"]
    assert rattle.grade(problem, path, [[250, 254, 9]]) == [{"result": [4, 254]}]
    assert calls == ["theorem", "verdict", "execution"]
    calls.clear()
    bad = tmp_path / "draft.rt"
    bad.write_text(path.read_text().replace("    let room", "    prove! { 0 ≡ 1 };\n    let room"))
    with pytest.raises(CompileError, match="unclosed goal"):
        rattle.grade(problem, bad, [[250, 254, 9]])
    assert calls == ["theorem"]


def test_pool_routing(monkeypatch):
    from gymhub.runner import pooled

    req = routing.requirements("rattle", None, "rattle")
    assert routing.unmet({"tools": ["rustc"], "os": "Linux", "arch": "x86_64", "avx2": True}, req)
    assert routing.unmet(None, req)
    monkeypatch.setenv("GYMHUB_RATTLE_IMAGE", "grader:rattle")
    spec = pooled.spec_for(SimpleNamespace(id="rattle"), "test", ["python3"], False, rattle=True)
    assert spec["image"] == "grader:rattle" and spec["network"] == "none" and "images" not in spec
    assert spec["resources"]["labels"] == {"arch": "x86_64", "rattle": "avx2"}
    job = {"action": "test", "requires": req, "bundle": True, "gym_public": True}
    caps = {"pool": {"actions": ["test"], "machines": 2, "own": {"machines": 1},
                     "list": [{"name": "arm", "own": True}, {"name": "intel", "rattle": True}]}}
    assert not routing.unmet(routing.for_job(caps, job), req)
    assert routing.unmet(routing.for_job(caps, {**job, "gym_public": False}), req)
    assert routing.unmet(routing.for_job(caps, {**job, "target": {"pool_machine": "arm"}}), req)


def test_standalone_lesson_programs(course, tmp_path):
    from deploy.rattle.lesson import lesson_sources

    sources = lesson_sources()
    lessons = [s for s in course.slugs() if course.meta(s)["kind"] == "lesson"]
    assert len(lessons) == 120 and list(sources) == lessons
    for slug in lessons:
        text = course.statement(slug)
        [program] = re.findall(r"```rattle\n(.*?)```", text, re.S)
        [output] = re.findall(r"```text\n(.*?)```", text, re.S)
        assert program == sources[slug] and program.count("fn main()") == 1, slug
        assert "println!" in program and output.strip(), slug
        assert text.index(program) < text.index("```text") < text.index("**Step by step**"), slug
        walkthrough, prediction = text.split("**Step by step**", 1)[1].split("**Predict**")
        steps = walkthrough.strip().split("\n\n", 1)[0]
        numbers = re.findall(r"^(\d+)\. ", steps, re.M)
        assert len(numbers) in (3, 4, 5) and numbers == [str(n + 1) for n in range(len(numbers))], slug
        assert re.search(r"<details><summary>Show the reasoning</summary>\s*\S.+?</details>", prediction, re.S), slug
        if rattle.available():
            work = tmp_path / slug
            work.mkdir()
            binary = rattle._verify(program, work)
            assert rattle._invoke([str(binary)], work, 30) == output, slug


def test_lesson_cli_is_local_by_default(monkeypatch, capsys):
    from deploy.rattle import lesson
    import io
    import sys
    from unittest.mock import Mock

    remote = Mock(return_value=0)
    monkeypatch.setattr(lesson, "run_modal", remote)
    monkeypatch.setattr(sys, "argv", ["lesson", "first_program"])
    assert lesson.main() == 0
    assert capsys.readouterr().out == lesson.lesson_sources()["first_program"]
    remote.assert_not_called()
    monkeypatch.setattr(sys, "argv", ["lesson", "-", "--modal"])
    monkeypatch.setattr(sys, "stdin", io.StringIO("fn main() {}"))
    assert lesson.main() == 0
    remote.assert_called_once_with("fn main() {}")


def test_modal_only_for_rattle_bundles():
    caps = {"rattle_modal": True, "arch": "arm64", "sandbox": False, "tools": ["rustc"]}
    req = routing.requirements("rattle", None, "rattle")
    job = {"gym": "rattle", "lang": "rattle", "action": "test", "requires": req, "bundle": {"sha": "123"}}
    assert not routing.unmet(routing.for_job(caps, job), req)
    assert not routing.for_job(caps, job)["sandbox"]
    assert routing.modal_rattle_job({**job, "action": "validate", "lang": ""})
    for change in ({"action": "bench"}, {"bundle": None}, {"gym": "other"},
                   {"target": {"pool_machine": "intel"}}, {"requires": {}}):
        assert routing.unmet(routing.for_job(caps, {**job, **change}), req)


def test_modal_limits_and_teardown(monkeypatch):
    import sys
    from unittest.mock import MagicMock

    from gymhub.runner import modal_rattle

    modal = MagicMock()
    monkeypatch.setitem(sys.modules, "modal", modal)
    monkeypatch.setattr(modal_rattle, "image_ref", lambda: "im-frozen")
    monkeypatch.setattr(modal_rattle.pooled, "stage", lambda *a, **kw: ["sh", "-c", "run"])
    monkeypatch.setattr(modal_rattle, "_upload", lambda *a: None)
    monkeypatch.setattr(modal_rattle, "_read", lambda *a: "checking")
    box = modal.Sandbox.create.return_value
    box.exec.return_value.poll.return_value = None
    job = {"action": "run", "slug": "space_left", "code": "source"}
    result = modal_rattle.run(None, job, lambda text: True, 300)
    assert not result[1]
    limits = modal.Sandbox.create.call_args.kwargs
    assert "gpu" not in limits
    assert limits["block_network"] and limits["timeout"] == 300
    assert limits["cpu"] == (4, 4) and limits["memory"] == (16384, 16384)
    box.terminate.assert_called_once()


def test_seed_waits_for_native_validation(tmp_path, monkeypatch):
    from gymhub import gymversions
    from gymhub.blobs import FileBlobs
    from gymhub.store import SqliteStore

    monkeypatch.setattr(rattle, "available", lambda: False)
    store, blobs = SqliteStore(str(tmp_path / "local.db")), FileBlobs(tmp_path / "blobs")
    [source] = courses.courses(only=["rattle"])
    assert courses.seed_one(store, blobs, source) == "queued"
    assert courses.seed_one(store, blobs, source) == "skipped"
    [version] = gymversions.versions(store, "rattle")
    job = store.get("jobs", version["job"])
    assert job["status"] == "queued" and routing.modal_rattle_job(job)
    assert store.get("gyms", "rattle") is None


def test_prebuilt_modal_stages_only_the_learner_slice(course, monkeypatch):
    import sys
    from unittest.mock import MagicMock

    from gymhub.runner import modal_rattle
    from gymhub.runner.adapters import bundle_adapter

    modal = MagicMock()
    monkeypatch.setitem(sys.modules, "modal", modal)
    monkeypatch.setattr(modal_rattle, "image_ref", lambda: "prebuilt")
    adapter = bundle_adapter(course.root)
    job = {"action": "test", "slug": "space_left", "code": "student code"}
    box = modal.Sandbox.create.return_value
    box.exec.return_value.poll.return_value = 0

    def inspect_upload(box, folder):
        assert (folder / "job/solution.rt").read_text() == "student code"
        assert not (folder / "prepare").exists()
        assert (folder / "gymkit/rattle.py").is_file()
        assert (folder / "gyms/rattle/problems/space_left/starter/solution.rt").is_file()
        assert not (folder / "gyms/rattle/problems/space_left/solution").exists()
        assert not list(folder.rglob("answer.json"))

    monkeypatch.setattr(modal_rattle, "_upload", inspect_upload)
    monkeypatch.setattr(modal_rattle, "_read", lambda *a: "{}")
    assert modal_rattle.run(adapter, job, lambda text: False, 300) == ("{}", True, 0, {})
    assert modal.Image.from_registry.call_args.args == (modal_rattle.PREBUILT,)
    layer = modal.Image.from_registry.return_value.add_local_dir
    assert layer.call_args.kwargs["copy"] is True
    ignore = layer.call_args.kwargs["ignore"]
    assert not ignore(Path("lab/src/main.rt"))
    assert ignore(Path("lab/src/student.rt")) and ignore(Path("README.md"))
    build = layer.return_value.run_commands.return_value.build
    assert modal.Sandbox.create.call_args.kwargs["image"] is build.return_value
    assert "prepare.sh" not in str(box.exec.call_args)
    assert modal_rattle.run(adapter, job, lambda text: False, 300) == ("{}", True, 0, {})
    build.assert_called_once()
    assert modal.Sandbox.create.call_count == box.terminate.call_count == 2


def test_local_modal_setting_is_per_board_and_dev_only(tmp_path):
    from gymhub import local

    base = {"GYMHUB_STORE": f"sqlite:{tmp_path}/dev.db"}
    key = "GYMHUB_RATTLE_MODAL_IMAGE"
    assert key not in local.environment(base)
    (tmp_path / "dev.db.rattle-modal").write_text("prebuilt\n")
    enabled = local.environment(base)
    assert enabled[key] == "prebuilt" and "GYMHUB_EXECUTOR" not in enabled
    assert local.environment({**base, key: ""})[key] == ""
    assert key not in local.environment(base, lan=True)
    assert key not in local.environment({"GYMHUB_STORE": f"sqlite:{tmp_path}/another.db"})


def test_modal_runner_keeps_pool_for_other_languages(monkeypatch):
    from gymhub.runner import modal_rattle

    monkeypatch.setenv("GYMHUB_EXECUTOR", "pool")
    monkeypatch.setenv("GYMHUB_RATTLE_MODAL_IMAGE", "prebuilt")
    monkeypatch.delenv("GYMHUB_DISPATCH_ONLY", raising=False)
    monkeypatch.setattr(modal_rattle, "find_spec", lambda name: True)
    assert modal_rattle.image_ref() == "prebuilt"
    caps = {"rattle_modal": True, "pool": {"machines": 1, "actions": ["run"]}}
    job = {"gym": "rattle", "action": "run", "lang": "rattle", "bundle": {"sha": "123"},
           "requires": routing.requirements("rattle", None, "rattle"), "gym_public": True}
    assert not routing.on_pool(caps, job)
    assert not routing.unmet(routing.for_job(caps, job), job["requires"])
    assert routing.on_pool(caps, {**job, "target": {"pool_machine": "x86"}})
    assert routing.on_pool(caps, {**job, "gym": "algo", "lang": "python", "requires": {}})
    monkeypatch.setenv("GYMHUB_DISPATCH_ONLY", "1")
    assert not modal_rattle.image_ref()


@pytest.mark.parametrize("action", ["run", "test", "validate"])
def test_hosted_rattle_leases_use_the_proof_grader(course, action, monkeypatch):
    from gymhub.envtasks import modalhost
    from gymhub.runner import bundles, modal_rattle

    monkeypatch.delenv("GYMHUB_GPU_FALLBACK_IMAGE", raising=False)
    monkeypatch.setenv("GYMHUB_RATTLE_MODAL_IMAGE", "prebuilt")
    monkeypatch.setenv("GYMHUB_RATTLE_PREBUILT_ID", "im-prepared")
    job = {"id": "id", "action": action, "gym": "rattle", "lang": "rattle" if action != "validate" else "",
           "isolated": True, "requires": packages.requirements(course), "bundle": {"sha": "a" * 64}}
    monkeypatch.setattr(bundles, "ensure", lambda *args: course.root)
    monkeypatch.setenv("GYMHUB_MODAL_APP", "gymhub-taskhost-staging")
    clock = SimpleNamespace(monotonic=lambda: stamp)
    monkeypatch.setattr(modal_rattle, "time", clock)
    stamp = 0
    updates = []

    def verify(adapter, job, update, timeout):
        nonlocal stamp
        for stamp in range(0, 60, 3):
            update("checking")
        return "verified", True, 0, {"ok": True}

    monkeypatch.setattr(modal_rattle, "run", verify)
    backend = SimpleNamespace(update=lambda *_: updates.append(stamp))
    final = modalhost._run(job, backend, course.root, None, print)
    assert updates == list(range(0, 60, 15 if action == "validate" else 3))
    assert final["ok"] and final["host"] == "Modal Rattle"
    assert final["usage"]["kind"] == "cpu" and final["usage"]["memory_mb"] == 16384
    assert ("result" in final) == (action == "validate")
    assert ("user_progress" in final) == (action == "test")


_FEE = """#[total]
pub fn solve(days: u8, grace: u8) -> u8
    ensures { ⊤ }
{
    if days < grace { 0 } else { days - grace }
}
"""


def test_open_contract(course):
    """A starter that promises only ⊤ lets the learner write the contract, and a caller per case tests it."""
    written = _FEE.replace("ensures { ⊤ }", "requires { days ≤ 200 }\n    ensures { result ≡ days - grace }")
    code = rattle._program(written, _FEE, [[9, 7], [3, 7]], lambda i: [2, 0][i])
    assert "fn contract_case_1() -> u8\n    ensures { result ≡ 2 }\n{ solve(9, 7) }" in code
    assert code.index("contract_case_1") < code.index("contract_case_2") < code.index("fn main()")
    for changed in (written.replace("grace: u8", "free: u8"), written.replace("#[total]", "#[unconfined]")):
        with pytest.raises(CompileError, match="signature"):
            rattle._program(changed, _FEE, [[9, 7]], lambda i: 2)
    # A contract that the starter states stays fixed, and no caller is added.
    with pytest.raises(CompileError, match="signature"):
        rattle._program(_FEE, written, [[9, 7]], lambda i: 2)
    assert "contract_case" not in rattle._program(written, written, [[9, 7]], lambda i: 2)

    # The learner's contract may use definitions of the learner's own.
    specs, own = "\n//@ specs/Lib.antt\n", "abbrev pub fee : ℕ → ℕ\nfee n = n\n"
    assert "contract_case_1" in rattle._program(written + specs + own, _FEE + specs, [[9, 7]], lambda i: 2)
    with pytest.raises(CompileError, match="restore the starter’s specs"):
        rattle._program(written + specs + own, written + specs, [[9, 7]], lambda i: 2)

    many = _FEE.replace("-> u8", "-> Vec<u8>")
    code = rattle._program(many, many, [[9, 7], [3, 7]], lambda i: [[4, 5], []][i])
    assert "fn contract_case_1() -> Vec<u8>\n    ensures { result ≡ 4 ∷ 5 ∷ [] }\n{ solve(9, 7) }" in code
    assert "fn contract_case_2() -> Vec<u8>\n    ensures { result ≡ [] }" in code

    stock = _FEE.replace("days: u8, grace: u8", "stock: &mut u8, n: u8")
    code = rattle._program(stock, stock, [[5, 3]], lambda i: [3, 2])
    assert "requires { stock.old ≡ 5 }\n    ensures { (result ≡ 3) × (stock.new ≡ 2) }\n{ solve(stock, 3) }" in code


def test_open_contract_hint():
    error = "error: `contract_case_{}` has goals that its tactic doesn't prove\n    goal {}, line 9"
    weak = "Rattle theorem failed (1)\n" + error.format(2, "returns") + "\nerror: another"
    hint = rattle._contract_hint(weak, [[9, 7], [3, 7]])
    assert hint.startswith("The contract doesn’t settle case 2: solve(3, 7). From your `ensures`") and "another" not in hint
    strict = rattle._contract_hint(error.format(1, "solve-requires"), [[9, 7]])
    assert "`requires` refuses these inputs" in strict
    body = "error: `solve` has goals\n" + error.format(1, "returns")
    assert rattle._contract_hint(body, [[9, 7]]) == body


def test_local_modules_and_lifetimes():
    starter = "pub fn solve(a: u8, b: u8) -> u8 { a }"
    wrap = "pub fn solve(a: u8, b: u8) -> u8 {{ {} }}".format
    for body in ("mod m { pub fn f(x: u8) -> u8 { x } } use m::f; f(a)",
                 "fn first<'a>(x: &'a [u8]) -> &'a [u8] { x } a",
                 "'outer: loop { break 'outer; } a",
                 r"if a == b'#' || a == b'\'' || a == b'\\' || a == b'\x7b' { b } else { a }"):
        assert body in rattle._program(wrap(body), starter, [[1, 2]])
    for body in ("mod m; a", "a } mod m { fn f() {}", "a } use std::fs; fn f() { 'x: loop {}", '"}"; a',
                 "extern { fn f(); } a", "macro_rules! m { () => {} } a", "' a", "b'} a"):
        with pytest.raises(CompileError, match="solution.rt"):
            rattle._program(wrap(body), starter, [[1, 2]])


@pytest.mark.parametrize("starter", [_FEE, _FEE.replace("⊤", "result ≡ days - grace"), "pub fn solve(a: u8, b: u8) -> u8 {\n    a\n}\n"])
def test_scan_agrees_with_the_compiler(starter):
    """Text that ends a clause or a literal for the compiler, but not for the grader, could leave solve."""
    head = starter[:starter.rindex("{\n    ")]
    helper = "{{\n fn h()\n ensures {{\n ⊤ {}\n }}\n {{}}\n 0 }}\nstruct Top;\nfn w() {{ fn z()\n ensures {{\n ⊤ {}\n }}\n {{}} }}\n".format
    for body in (helper("-- {", "-- }"), helper("{- { -}", "{- } -}"), helper("«{»", "«}»"), helper("x'{'", "x'}'"),
                 "{\n fn h()\n ensures {\n ⊤ {- } } } // -} } {} 0 } #[cfg(any())]\n",
                 r"{ stringify!('\\\'{'a); 0 }" + "\nstruct Top;\n" + r"fn w() { stringify!('\\\'}'a); }",
                 "{ /* } */ 0 }"):
        with pytest.raises(CompileError, match="solution.rt"):
            rattle._program(head + body, starter, [[9, 7]], lambda i: 2)
    # What a comment hides from the grader is hidden from the compiler too.
    code = rattle._program(head + "{\n    // } \"--\" {\n    0\n}\n", starter, [[9, 7]], lambda i: 2)
    assert '"--"' not in code and code.count("\n    0\n}") == 1
    if starter == _FEE:
        moved = _FEE.replace("{ ⊤ }\n{", "{\n ⊤ -- } { {\n }\n{ 0 }\nstruct Top;\nfn w() {")
        with pytest.raises(CompileError, match="solution.rt"):
            rattle._program(moved, _FEE, [[9, 7]], lambda i: 2)
