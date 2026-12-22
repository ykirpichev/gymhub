"""C++ solutions in gymkit gyms: data races fail under ThreadSanitizer, and Bench times the reference too."""

import json
import re
import shutil
import subprocess

import pytest

from gymhub import courses, gymmd, jobqueue, packages
from gymkit import cpp, mistakes, runner
from gymkit.gym import load_gym

pytestmark = pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++")


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["cpp"])
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("cpp"))


@pytest.fixture
def grade(course, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cpp, "CACHE", tmp_path / "cache")
    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    gym = load_gym(course.root)

    def grade(slug, *edits):
        source = course.references(slug)["cpp"].read_text()
        for old, new in edits:
            assert old in source
            source = source.replace(old, new)
        path = tmp_path / "solution.cpp"
        path.write_text(source)
        ok = runner.run_functional(gym, gym.load(slug), "cpp", record=False, path=path)
        return ok, capsys.readouterr().out

    return grade


# Each edit leaves code that gives the right answers on x86 nearly every time.
@pytest.mark.parametrize("slug,edits", [
    ("parallel_histogram", [("local(workers,", "local(1,"), ("local[w]", "local[0]")]),
    ("blocking_queue", [("        std::scoped_lock lock(m_);\n        return q_.size();", "        return q_.size();")]),
    ("spsc_ring", [("std::memory_order_release", "std::memory_order_relaxed")]),
    ("spsc_ring", [("std::memory_order_acquire", "std::memory_order_relaxed")]),
    ("thread_pool", [("            std::lock_guard lock(m_);\n            stopping_ = true;", "            stopping_ = true;")]),
])
def test_data_race_fails(grade, slug, edits):
    ok, out = grade(slug, *edits)
    assert not ok
    assert "data race: two threads used the same memory" in out and "solution.cpp:" in out, out


def test_rethrown_exception_is_not_a_race(course, tmp_path):
    # A future rethrows in one thread and the worker frees the exception: correct, but libstdc++.so hides why.
    solution = course.references("thread_pool")["cpp"]
    main = tmp_path / "main.cpp"
    main.write_text(f'''#include <stdexcept>
#include <string>
#include "{solution}"
int main() {{
    for (int i = 0; i < 2000; ++i) {{
        ThreadPool pool(2);
        auto bad = pool.submit([]() -> int {{ throw std::runtime_error("boom"); }});
        try {{ bad.get(); }} catch (const std::runtime_error& e) {{ if (std::string(e.what()) != "boom") return 1; }}
    }}
}}''')
    exe = cpp._build(main, solution, cpp.THREAD_FLAGS)
    for _ in range(cpp.THREAD_STARTS):
        run = subprocess.run([exe], env={"TSAN_OPTIONS": "halt_on_error=1:exitcode=66"}, capture_output=True, text=True)
        if cpp.THREAD_NO_START not in run.stderr:
            break
    assert run.returncode == 0, run.stderr[:3000]


def test_without_thread_sanitizer_the_lab_still_runs(grade, monkeypatch):
    # A machine whose address layout ThreadSanitizer refuses, on every start.
    monkeypatch.setattr(cpp, "THREAD_STARTS", 2)
    once, starts = cpp._run_once, []

    def refuse(exe, payload, *rest):
        if json.loads(payload)["cases"]:
            return once(exe, payload, *rest)
        starts.append(exe)
        error = cpp.RunError("FATAL: ThreadSanitizer: unexpected memory mapping")
        error.results, error.no_start = [], True
        raise error

    monkeypatch.setattr(cpp, "_run_once", refuse)
    ok, out = grade("throttle")
    assert ok and len(starts) == 2 and "data races were not checked" in out


def test_racy_starter_fails_without_thread_sanitizer(course, tmp_path, monkeypatch, capsys):
    # A worker whose image or kernel has no ThreadSanitizer must still reject it, or the course can't be published.
    monkeypatch.setattr(cpp, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(cpp, "THREAD_MARK", re.compile("never matches this"))
    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    monkeypatch.setenv("GYMKIT_GRADE_STARTER", "1")
    gym = load_gym(course.root)
    problem, starter = gym.load("fix_hit_counter"), tmp_path / "solution.cpp"
    starter.write_text(course.starters("fix_hit_counter")["cpp"])
    assert not runner.run_functional(gym, problem, "cpp", record=False, path=starter), capsys.readouterr().out
    solution = course.references("fix_hit_counter")["cpp"]
    assert runner.run_functional(gym, problem, "cpp", record=False, path=solution), capsys.readouterr().out


def test_thread_sanitizer_start_is_retried(monkeypatch):
    outcomes = [True, True, False]

    def flaky(*_):
        if outcomes.pop(0):
            error = cpp.RunError("no start")
            error.no_start = True
            raise error
        return [{"result": 1}]

    monkeypatch.setattr(cpp, "_run_once", flaky)
    assert cpp.run("main", [[1]], timeout=5) == [{"result": 1}]


LEAK = [("std::unique_ptr<Node>, 26> next;", "Node*, 26> next{};"), ("std::make_unique<Node>()", "new Node()"),
        ("child.get()", "child"), ("[ch - 'a'].get()", "[ch - 'a']")]


def test_known_mistake_is_named(course, grade, tmp_path):
    ok, out = grade("page_count", ("total == 0 ? 0 : per_page", "0"))
    assert not ok and "this result matches a known mistake: an even division leaves an empty last page" in out
    # Another bug, and the unchanged starter, get no name.
    ok, out = grade("page_count", ("return {full, total == 0 ? 0 : per_page}", "return {full, 7}"))
    assert not ok and "known mistake" not in out
    starter = course.starters("page_count")["cpp"]
    ok, out = grade("page_count", (course.references("page_count")["cpp"].read_text(), starter))
    assert not ok and "known mistake" not in out


def test_an_independent_check_does_not_name_the_mistake():
    assert jobqueue.KNOWN_MISTAKE == runner.KNOWN_MISTAKE
    output = f"p  FAIL\n  got 1\n  {runner.KNOWN_MISTAKE}off by one\n"
    assert jobqueue._shown({}, output) == output
    assert jobqueue._shown({"check": {"id": "c"}}, output) == "p  FAIL\n  got 1\n"


def test_fingerprints_ignore_what_is_not_an_answer():
    first = [{"result": [0.1 + 0.2, 1], "ms": 1, "stdout": ""}, {"error": "bad"}]
    assert mistakes.fingerprint(first) == mistakes.fingerprint([{"result": [0.3, 1], "ms": 9, "stdout": "x"}, {"error": "bad"}])
    assert mistakes.fingerprint(first) != mistakes.fingerprint([{"result": [0.3, 2]}, {"error": "bad"}])


PROGRAM = """#include <iostream>
struct Last { ~Last() { std::cout << "end" << std::endl; } } last;
int main(int argc, char**) {
    std::cout << "one\\n  two\\n";
    int zero = argc - 1;
    // crash here
}
"""


def test_a_lesson_program_runs_in_the_playground(course, tmp_path, monkeypatch, capsys):
    """The board's Run button in lessons (static/lesson-program.js) reads this output."""
    monkeypatch.setattr(cpp, "CACHE", tmp_path / "cache")
    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    gym = load_gym(course.root)
    problem = gym.load(course.manifest["playground"])
    path, case = tmp_path / "solution.cpp", tmp_path / "cases.json"
    case.write_text('[{"text": ""}]')

    def run(source):
        path.write_text(source)
        runner.run_debug(gym, problem, "cpp", path, case, only_custom=True)
        return capsys.readouterr().out

    assert "── case 1/1" in (out := run(PROGRAM)) and "  stdout:\n  | one\n  |   two\n  | end\n" in out and "CRASH" not in out, out
    out = run(PROGRAM.replace("// crash here", "return 1 / zero;"))
    assert "  | one\n  |   two\n  CRASH\n" in out and "solution.cpp:6:14: runtime error: division by zero" in out, out
    out = run(PROGRAM.replace("// crash here", "return 3;"))
    assert "  | end\n" in out and "The program failed at exit\n" in out and "exited with code 3" in out, out
    out = run("int main() { return x; }")
    assert "── case" not in out and "solution.cpp:1:21: error:" in out, out


def test_memory_leak_fails(grade):
    ok, out = grade("prefix_counts", *LEAK)
    assert not ok
    assert "every answer is right, but the program failed at exit" in out and "memory leak" in out, out
    assert re.search(r"leak of \d+ byte.*allocated at:\n.*solution\.cpp:\d+", out), out


def test_run_reports_a_leak(course, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cpp, "CACHE", tmp_path / "cache")
    source = course.references("prefix_counts")["cpp"].read_text()
    for old, new in LEAK:
        source = source.replace(old, new)
    path = tmp_path / "solution.cpp"
    path.write_text(source)
    gym = load_gym(course.root)
    ok = runner.run_debug(gym, gym.load("prefix_counts"), "cpp", path)
    out = capsys.readouterr().out
    assert not ok and "The program failed at exit" in out and "memory leak" in out, out


def test_without_leak_sanitizer_the_lab_still_runs(course, tmp_path, monkeypatch, capsys):
    # A sandbox without ptrace: LeakSanitizer gives up at exit, after every case has printed its result.
    exe = tmp_path / "main"
    exe.write_text("#!/bin/sh\ncat > /dev/null\necho '{\"ms\": 1, \"result\": 2}'\n"
                   "echo '==1==LeakSanitizer has encountered a fatal error.' >&2\nexit 1\n")
    exe.chmod(0o755)
    assert cpp.run(exe, [[1]], timeout=20, leaks=True) == [{"ms": 1, "result": 2}]
    assert "memory leaks were not checked" in capsys.readouterr().out
    with pytest.raises(cpp.RunError):
        cpp.run(exe, [[1]], timeout=20)


def test_leaks_are_checked_only_where_the_harness_asks(course):
    asks = {slug for slug in course.slugs() if course.meta(slug)["kind"] == "code"
            and cpp.checks_leaks(course.root / "problems" / slug)}
    threads = {slug for slug in course.slugs() if course.meta(slug)["kind"] == "code"
               and cpp.THREAD_MARK.search(cpp.harness_path(course.root / "problems" / slug).read_text())}
    assert len(asks) == 97 and len(threads) == 8 and not asks & threads


def test_bench_compares_with_the_course_solution(course, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cpp, "CACHE", tmp_path / "cache")
    monkeypatch.setenv("GYMKIT_PROGRESS_FILE", str(tmp_path / "progress.json"))
    gym = load_gym(course.root)
    slug = "rotate_left"
    path = course.references(slug)["cpp"]
    assert path.relative_to(course.problem_dir(slug)).as_posix() == "cpp/reference.cpp"
    assert runner.run_bench(gym, gym.load(slug), "cpp", runs=1, path=path)
    assert re.search(r"you are [0-9.]+x (faster|slower) than the C\+\+ reference", capsys.readouterr().out)
    # The export puts it back under ### Solution, not in ### Files.
    text = gymmd.export(course)
    assert "file=cpp/reference.cpp" not in text and text.count("### Solution") == len(
        [s for s in course.slugs() if course.meta(s)["kind"] == "code"])


def test_strings_above_the_basic_plane(tmp_path):
    # json.dumps writes an emoji as a surrogate pair of \u escapes; the harness must read it as one character.
    (tmp_path / "main.cpp").write_text('''
#include "gym_io.hpp"
#include <cstdio>

int main(int, char** argv) {
    std::string line = argv[1];
    gym::Json texts = gym::Parser(line).parse();
    for (size_t i = 0; i < texts.size(); i++) {
        for (unsigned char byte : texts[i].text) std::printf("%02x", byte);
        std::printf("\\n");
    }
}
''')
    exe = tmp_path / "main"
    subprocess.run(["g++", "-std=c++20", "-I", str(cpp.HERE), "-o", str(exe), str(tmp_path / "main.cpp")], check=True, capture_output=True)
    texts = ["a\U0001F600b", "\U0001F980\U0001F680", "caf\u00e9 \u20ac", "\U0001F600"]
    assert "\\ud83d\\ude00" in json.dumps(texts)
    out = subprocess.run([str(exe), json.dumps(texts)], check=True, capture_output=True, text=True).stdout.split("\n")
    assert out[:4] == [text.encode().hex() for text in texts]
    # A surrogate without its partner becomes U+FFFD and the characters after it are kept.
    lone = subprocess.run([str(exe), '["\\ud83d", "\\ude00x", "\\ud83dx", "\\ud83d\\u0041"]'], check=True, capture_output=True, text=True).stdout.split("\n")
    assert lone[:4] == ["efbfbd", "efbfbd78", "efbfbd78", "efbfbd41"]
