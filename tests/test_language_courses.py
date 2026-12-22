"""Each language has a standalone course, editor, grader and reader."""

import ast
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from gymhub import courses, packages
from gymhub.runner.validate import validate
from gymkit import rattle


@pytest.fixture(scope="module", params=["python", "rust", "cpp", "rattle"])
def course(tmp_path_factory, request):
    [source] = courses.courses(only=[request.param])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp(source.id))


def test_activities(course):
    assert packages.validate_upload(course) == []
    assert not course.manifest["requires"]["gpu"]
    assert [lang["id"] for lang in course.langs] == [course.id]
    tracks = {
        "python": 18,
        "rust": 38,
        "cpp": 27,
        "rattle": 28,
    }
    assert len(course.manifest["tracks"]) == tracks[course.id]
    labs = {}
    for slug in course.slugs():
        kind = course.meta(slug)["kind"]
        if kind == "code":
            labs[slug] = set(course.starters(slug))
            assert labs[slug] == set(course.references(slug)) == {course.id}
            assert course.hints(slug) and course.editorial(slug)
        elif kind != "lesson":
            assert course.answer_key(slug)["explanation"]
    lab_counts = {
        "cpp": 121,
        "rust": 82,
        "python": 106,
        "rattle": 121,
    }
    assert len(labs) == lab_counts[course.id]
    # Each course climbs from a short exercise to a guided one before its hardest lab.
    ladder = {"python": ["fence_length", "clock_parts", "bill_shipping", "count_slow", "log_line", "retry_waits", "duration_part", "parse_duration", "sum_lines", "low_stock", "cart_total", "folder_usage", "skip_missing", "disk_quota", "box_office", "rate_limiter", "error_messages", "first_errors", "merge_logs", "expense_storage", "expense_report", "expense_cli", "warehouse_steps", "product_codes", "png_size", "open_invoices", "customer_totals", "download_log", "import_log", "run_build", "status_page"],
              "rust": ["rust_program", "numbers", "clock_parts", "rust_loops", "ownership", "split_borrows",
                       "rust_text", "utf8_prefix", "rust_patterns", "stack_machine", "rust_result", "retry_setting", "rust_iterators", "peak_window",
                       "rust_lifetimes", "rust_traits", "rule_objects", "rule_check", "generic_bounds", "key_extremes",
                       "rust_modules", "cargo_library", "shared_log", "weak_links", "tree_path", "scoped_workers",
                       "rust_reader", "text_stats", "rust_cli",
                       "borrow_or_own", "batch_flush", "drop_guard", "section_guard", "closure_factory", "slice_runs",
                       "price_at", "smallest_positions", "sensor_order",
                       "parse_version", "error_chain", "rotate_array", "all_macro", "decode_records", "retry_delays",
                       "endpoint_list", "frame_buffer", "ordered_messages", "id_source", "countdown_poll", "stream_search", "search_cli",
                       "derive_traits", "task_order", "tally_ext", "grid_iter", "sorted_vec", "memo_steps", "borrowed_config", "variance",
                       "gen_arena", "box_list", "list_reverse", "bst_remove", "lru_bytes", "route_match", "first_fit",
                       "raw_pointers", "pair_mut", "inline_vec", "raw_deque", "repr_c_layout", "job_outcomes",
                       "job_queue", "parallel_map", "single_flight", "spin_lock", "thread_pool", "run_tasks", "join_limit",
                       "named_enum", "server_config", "merge_sorted", "request_head", "station_stats",
                       "replay_log", "kv_store", "compact_segments", "kv_cli"],
              "rattle": ["why_proofs", "battery_gauge", "first_program", "syntax_units", "dock_contract", "space_left", "native_proof",
                         "undo_log", "thermometer", "dock_borrow", "dequeue", "loop_invariant", "peak_proof", "clamp_proof", "fair_split_proof",
                         "pyramid_proof", "admit_batch", "dock_shift", "withdrawal_contract", "settle_hold", "magic_sevenths", "count_up_to", "guarded_read", "store_and_return", "journal_export",
                         "tcp_service", "channel_job", "worker_report", "async_dispatch", "proved_dispatch", "parallel_search"],
              "cpp": ["cpp_routes", "cpp_program", "page_count", "longest_outage", "cpp_basics", "append_levels", "catch_bugs", "repair_averages", "cpp_strings", "tidy_settings", "cpp_pointers", "merge_late", "cpp_classes", "scoreboard",
                      "cpp_containers", "room_bookings", "cpp_algorithms", "account_report", "cpp_lifetimes", "owned_slab", "bounded_stack", "ring_buffer", "connection_pool", "cpp_inheritance", "undo_history", "message_template", "text_format", "traced_call", "move_only_task", "runs_by", "cpp_graphs", "failing_links", "cpp_dijkstra", "critical_tasks", "backup_plan", "roll_out", "kv_store", "kv_session", "load_once", "fetch_all", "closest_customers", "speed_up_report", "changed_pixels", "blur_image", "decode_fields", "hide_members", "typed_amounts", "release_order", "borrow_callable", "resp_parser", "expiring_database", "poll_server", "wait_for_work", "tensor_views", "broadcast_ops", "autograd", "einsum", "price_levels", "order_book", "order_types"]}[course.id]
    slugs = course.slugs()
    assert [s for s in slugs if s in ladder] == ladder
    # Same shape as the Rust course: no quizzes, and a short lesson right before every lab. Only the Python
    # course's challenges and labs on existing code stand without one: choosing the technique is the exercise.
    kinds = [course.meta(slug).get("kind", "code") for slug in slugs]
    assert set(kinds) == {"lesson", "code"}
    unprepared = [course.meta(slug)["title"] for i, slug in enumerate(slugs)
                  if kinds[i] == "code" and kinds[i - 1] != "lesson"]
    openings = ("Challenge: ", "Repair: ", "Refactor: ", "Test: ", "Review: ") if course.id == "python" else ()
    assert [title for title in unprepared if not title.startswith(openings)] == []


def python_310_errors(source):
    """Syntax Python 3.10 rejects: the Jetson worker still runs it."""
    try:
        tree = ast.parse(source, feature_version=(3, 10))
    except SyntaxError as error:
        return [f"line {error.lineno}: {error.msg}"]
    # Newer parsers accept these f-strings whatever feature_version says.
    return [f"line {node.lineno}: backslash inside an f-string expression"
            for node in ast.walk(tree) if isinstance(node, ast.FormattedValue)
            and "\\" in (ast.get_source_segment(source, node.value) or "")]


def test_graders_parse_on_python_310(course):
    assert python_310_errors('f"{header.strip(b\' \\t\')}"') or sys.version_info < (3, 12)
    assert python_310_errors('f"{header}\\n"') == []
    errors = {str(path.relative_to(course.root)): found for path in course.root.rglob("*.py")
              if (found := python_310_errors(path.read_text()))}
    assert errors == {}


def test_language_graders(course):
    if course.id == "rattle" and not rattle.available():
        pytest.skip("needs native Rattle proof image")
    compiler = {"rust": "rustc", "cpp": "g++"}.get(course.id)
    if compiler and not shutil.which(compiler):
        pytest.skip(f"needs a compiler for {course.id}")
    result = validate(course.root)
    assert result["ok"] and not result["warnings"], result["checks"]


@pytest.mark.skipif(not shutil.which("rustc"), reason="needs a Rust compiler")
@pytest.mark.parametrize("course", ["rust"], indirect=True, scope="module")
def test_rust_lesson_examples(course, tmp_path):
    # Every example runs unmodified in a new Cargo project's working directory.
    (tmp_path / "Cargo.toml").write_text('[package]\nname = "hello"\nversion = "0.1.0"\n')
    for slug in course.slugs():
        if course.meta(slug)["kind"] != "lesson":
            continue
        [source] = re.findall(r"```rust\n(.*?)```", course.statement(slug), re.S)
        binary = tmp_path / slug
        compiler = ["rustc", "--edition=2021", "--crate-name", slug, "-", "-o", str(binary)]
        subprocess.run(compiler, input=source, text=True, check=True)
        sample = "café au\nlait"
        run = subprocess.run([binary], cwd=tmp_path, input=sample, capture_output=True, text=True, check=True)
        if slug == "rust_cli":
            assert run.stdout.strip() == "2 3 13"
            path = tmp_path / "sample.txt"
            path.write_text(sample)
            assert subprocess.check_output([binary, path], text=True) == run.stdout
        if slug == "search_cli":
            assert run.stdout == "1:café au\n2:lait\n"
            path = tmp_path / "drinks.txt"
            path.write_bytes("tea\ncafé\r\ntea tea".encode())
            assert subprocess.check_output([binary, "tea", path], text=True) == "1:tea\n3:tea tea\n"
            assert subprocess.check_output([binary, "fé"], input=sample, text=True) == "1:café au\n"
        if slug == "kv_cli":
            path = tmp_path / "shop.log"
            def kv(*args):
                return subprocess.check_output([binary, path, *args], text=True)
            kv("put", "tea", "green")
            kv("put", "milk", "oat")
            path.write_bytes(path.read_bytes()[:-3])
            assert (kv("get", "tea"), kv("get", "milk"), path.stat().st_size) == ("green\n", "not found\n", 18)
            assert (kv("delete", "tea"), kv("get", "tea")) == ("true\n", "not found\n")
        if "#[test]" in source:
            subprocess.run([*compiler, "--test"], input=source, text=True, check=True)
            subprocess.run([binary], cwd=tmp_path, check=True)


@pytest.mark.skipif(not shutil.which("rustc"), reason="needs a Rust compiler")
@pytest.mark.parametrize("course", ["rust"], indirect=True, scope="module")
@pytest.mark.parametrize("slug,old,new,code", [
    ("rust_program", "width * height", "width * height;", "E0308"),
    ("bindings", "let mut elapsed", "let elapsed", "E0384"),
    ("rust_branches", "_ => 0,", "", "E0004"),
    ("ownership", "let greeting = finish(name);", 'let greeting = finish(name);\n    println!("{name}");', "E0382"),
    ("first_reading", "assert_eq!(total(middle), 7);\n    double(&mut numbers[1..3]);",
     "double(&mut numbers[1..3]);\n    assert_eq!(total(middle), 7);", "E0502"),
    ("split_borrows", "let (left, right) = trays.split_at_mut(from.max(to));",
     "move_one(&mut trays[from], &mut trays[to]);\n    let (left, right) = trays.split_at_mut(from.max(to));", "E0499"),
    ("rust_text", 'let word: &str = "café";', 'let word: &str = "café";\n    let _ = word[3];', "E0277"),
    ("rust_lifetimes", "saved = answer.to_owned();", "saved = answer;", "E0597"),
    ("rust_modules", "fn main() {", 'fn main() {\n    names::valid("a");', "E0603"),
    ("take_replace", "mem::take(&mut self.lines)", "self.lines", "E0507"),
    ("typed_state", "let signed = draft.sign", "draft.render();\n    let signed = draft.sign", "E0599"),
    ("typed_state", "assert_eq!(signed.render()", "draft.len();\n    assert_eq!(signed.render()", "E0382"),
    ("rust_patterns", '        Shape::Rect { width, .. } => format!("rect {width} wide"),\n', "", "E0004"),
    ("derive_traits", "    text: String,\n}", "    text: String,\n    score: f64,\n}", "E0277"),
    ("dispatch_choice", "    fn area(&self) -> f64;\n", "    fn area(&self) -> f64;\n    fn twin(&self) -> Self;\n", "E0038"),
    ("struct_lifetimes", "fn next_word(&mut self) -> Option<&'a str>", "fn next_word(&mut self) -> Option<&str>", "E0502"),
    ("struct_lifetimes", "fn next_word(&mut self) -> Option<&'a str>", "fn next_word(&mut self) -> Option<&str>", "E0499"),
    ("struct_lifetimes", "struct Highlight<'t, 'p> {\n    text: &'t str,\n    pattern: &'p str,\n}\n\nimpl<'t, 'p> Highlight<'t, 'p>",
     "struct Highlight<'t> {\n    text: &'t str,\n    pattern: &'t str,\n}\n\nimpl<'t> Highlight<'t>", "E0597"),
    ("closure_lifetimes", "-> impl Fn(&str) -> String + 'a {", "-> impl Fn(&str) -> String {", "E0700"),
    ("phantom_types", "    raw: u32,\n    _kind: PhantomData<fn() -> T>,\n", "    raw: u32,\n", "E0392"),
    ("phantom_types", "user_name(&users, user)", "user_name(&users, order)", "E0308"),
    ("raw_pointers", "let last = unsafe { get_unchecked_copy(&[7, 8, 9], 2) };", "let last = get_unchecked_copy(&[7, 8, 9], 2);", "E0133"),
    ("send_sync", "assert_send::<RefCell<u8>>();", "assert_sync::<RefCell<u8>>();", "E0277"),
    ("pin_basics", "assert!(is_unpin(&Ticks(1)));", 'assert!(is_unpin(&label(1, "x")));', "E0277"),
    ("generic_bounds", "T: PartialOrd + Copy", "T: Copy", "E0369"),
    ("assoc_types", '    assert_eq!(titles, ["Dune", "Emma"]);', '    assert_eq!(titles, ["Dune", "Emma"]);\n    longest(&shelf);', "E0382"),
    ("variance", "    let mut slot: &str = &local;\n    store(&mut slot, fixed);",
     "    let mut slot: &'static str = fixed;\n    store(&mut slot, &local);", "E0597"),
    ("nonnull_owner", "    assert_eq!(pointer, std::mem::size_of::<usize>());",
     "    assert_eq!(pointer, std::mem::size_of::<usize>());\n    std::thread::spawn(move || drop(queue));", "E0277"),
    ("segment_tree", "at = match self.nodes[at].children.get(part) {",
     "self.nodes[at].children.entry(part.to_owned()).or_insert_with(|| { self.nodes.push(Node::default()); 0 });\n            at = match self.nodes[at].children.get(part) {", "E0500"),
    ("merge_neighbors", "while let Some((&s, &e)) = done.range(start..=end).next() {\n        done.remove(&s);\n        end = end.max(e);",
     "while let Some((s, e)) = done.range(start..=end).next() {\n        done.remove(s);\n        end = end.max(*e);", "E0502"),
])
def test_rust_compiler_diagnostics(course, tmp_path, slug, old, new, code):
    # Make the edit described in the lesson. Check the code, since wording varies by release.
    lesson = course.statement(slug)
    [source] = re.findall(r"```rust\n(.*?)```", lesson, re.S)
    assert source.count(old) == 1 and code in lesson
    result = subprocess.run(["rustc", "--edition=2021", "--emit=metadata", "--error-format=json", "-"],
                            input=source.replace(old, new), text=True, cwd=tmp_path, capture_output=True)
    errors = [json.loads(line) for line in result.stderr.splitlines()]
    assert result.returncode != 0
    assert any(e["level"] == "error" and (e.get("code") or {}).get("code") == code for e in errors), result.stderr


@pytest.mark.skipif(not shutil.which("cargo"), reason="needs Cargo")
@pytest.mark.parametrize("course", ["rust"], indirect=True, scope="module")
def test_rust_library_project(course, tmp_path):
    # Follow the file split in the lesson, including the runnable documentation comment.
    lesson = course.statement("cargo_library")
    [source] = re.findall(r"```rust\n(.*?)```", lesson, re.S)
    [integration] = re.findall(r"\n```text\n(.*?)\n```\n", lesson, re.S)
    [docs] = re.findall(r"\n````text\n(.*?)\n````", lesson, re.S)
    library, main = source.split("fn main()")
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "Cargo.toml").write_text('[package]\nname = "label_check"\nversion = "0.1.0"\nedition = "2021"\n')
    (tmp_path / "src/lib.rs").write_text(library.replace("    pub fn label", docs + "\n    pub fn label"))
    (tmp_path / "src/main.rs").write_text("use label_check::label;\nfn main()" + main)
    (tmp_path / "tests/public.rs").write_text(integration)
    subprocess.run(["cargo", "test", "--offline"], cwd=tmp_path, check=True)
    assert subprocess.check_output(["cargo", "run", "--offline", "--quiet"], cwd=tmp_path, text=True) == "notes\n"


# Programs for newer toolchains (see test_cpp_versions) and one with a bug to find in a debugger.
EXPERIMENTS = ("cpp_debugger", "cpp_format", "cpp23_expected", "cpp23_tour", "cpp26_pack", "cpp26_reflection",
               "cpp26_contracts", "cpp26_library")


@pytest.mark.skipif(not shutil.which("g++"), reason="needs g++")
@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
def test_cpp_build_chapter_project(course, tmp_path):
    # The files and commands of the two build lessons give the results the lessons state.
    commands = {}
    for slug in ("cpp_headers", "cpp_cmake"):
        statement = course.statement(slug)
        for name, text in re.findall(r"`([\w.]+)`:\n\n```\w+\n(.*?)```", statement, re.S):
            (tmp_path / name).write_text(text)
        commands[slug] = re.findall(r"```sh\n(.*?)```", statement, re.S)

    def sh(script):
        run = subprocess.run(["sh", "-ec", script], cwd=tmp_path, capture_output=True, text=True)
        assert run.returncode == 0, run.stdout + run.stderr
        return run.stdout.rstrip()

    [by_hand] = commands["cpp_headers"]
    assert sh(by_hand) == "3"
    if not shutil.which("cmake"):
        pytest.skip("needs cmake")
    debug, release = commands["cpp_cmake"]
    assert "100% tests passed" in sh(debug)
    assert sh(release).endswith("\n3")


@pytest.mark.skipif(not shutil.which("g++") or not shutil.which("cmake"), reason="needs g++ and cmake")
@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
def test_cpp_server_project(course, tmp_path):
    # The labs' solutions and the files of the lessons are one project that builds and passes its integration test.
    for lab, name in {"resp_parser": "resp.hpp", "expiring_database": "database.hpp", "redis_client": "client.hpp",
                      "poll_server": "server.hpp", "test_database": "database_test.hpp"}.items():
        (tmp_path / name).write_text(course.references(lab)["cpp"].read_text())
    for slug in ("server_sockets", "server_assembly"):
        for name, text in re.findall(r"`([\w.]+)`:\n\n```\w+\n(.*?)```", course.statement(slug), re.S):
            (tmp_path / name).write_text(text)
    [commands, _] = re.findall(r"```sh\n(.*?)```", course.statement("server_assembly"), re.S)
    run = subprocess.run(["sh", "-ec", commands], cwd=tmp_path, capture_output=True, text=True)
    assert run.returncode == 0 and "100% tests passed" in run.stdout, run.stdout + run.stderr
    assert "warning" not in run.stdout + run.stderr
    # The tests written before the database accept it.
    (tmp_path / "both.cpp").write_text('#include "database.hpp"\n#include "database_test.hpp"\n#include <memory>\n'
        "int main() { return passes([] { return [db = std::make_shared<Database>()](const Request& r, long long now) "
        "{ return db->execute(r, now); }; }) ? 0 : 1; }")
    subprocess.run(["g++", "-std=c++20", "both.cpp", "-o", "both"], cwd=tmp_path, check=True)
    subprocess.run([tmp_path / "both"], check=True)


@pytest.mark.skipif(not shutil.which("g++") or not shutil.which("cmake"), reason="needs g++ and cmake")
@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
def test_cpp_tensor_project(course, tmp_path):
    # The labs' solutions and the files of the lesson build without warnings, the gradients are right, and the network learns.
    for lab, name in {"tensor_views": "tensor.hpp", "broadcast_ops": "ops.hpp", "fast_matmul": "matmul.hpp",
                      "autograd": "autograd.hpp", "einsum": "einsum.hpp"}.items():
        (tmp_path / name).write_text(course.references(lab)["cpp"].read_text())
    statement = course.statement("tensor_assembly")
    for name, text in re.findall(r"`([\w.]+)`:\n\n```\w+\n(.*?)```", statement, re.S):
        (tmp_path / name).write_text(text)
    out = ""
    for commands in re.findall(r"```sh\n(.*?)```", statement, re.S):
        run = subprocess.run(["sh", "-ec", commands], cwd=tmp_path, capture_output=True, text=True)
        out += run.stdout + run.stderr
        assert run.returncode == 0, out
    assert "100% tests passed" in out and "warning" not in out, out
    # The last digits depend on the math library.
    assert float(re.search(r"([\d.]+) percent of new points are right", out)[1]) > 95, out
    # einsum.hpp also compiles as a file next to the others.
    (tmp_path / "sums.cpp").write_text('#include "einsum.hpp"\n#include "matmul.hpp"\nint main() { const Tensor a({2, 3}, 2), b({3, 4}, 5); '
        'return einsum("ij,jk->ik", {a, b}).values() == matmul(a, b).values() ? 0 : 1; }')
    subprocess.run(["g++", "-std=c++20", "sums.cpp", "-o", "sums"], cwd=tmp_path, check=True)
    subprocess.run([tmp_path / "sums"], check=True)


@pytest.mark.skipif(not shutil.which("g++"), reason="needs g++")
@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
def test_cpp_lesson_programs(course, tmp_path):
    # Every complete lesson program compiles warning-free under the sanitizers and prints what the lesson says.
    checked = []
    for slug in course.slugs():
        if course.meta(slug)["kind"] != "lesson" or slug in EXPERIMENTS:
            continue
        statement = course.statement(slug)
        sources = [source for source in re.findall(r"```cpp\n(.*?)```", statement, re.S)
                   if "int main(" in source and '#include "' not in source]
        outputs = re.findall(r"prints `([^`]*)`", statement) if sources else []
        assert len(outputs) == len(sources), slug
        for source, printed in zip(sources, outputs):
            binary = tmp_path / slug
            subprocess.run(["g++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
                            "-x", "c++", "-", "-o", str(binary)], input=source, text=True, check=True)
            run = subprocess.run([binary], capture_output=True, text=True, check=True)
            assert run.stdout.rstrip() == printed.rstrip(), slug
            checked.append(slug)
    assert len(checked) == 138, checked


@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
def test_cpp_big_cases_defeat_quadratic_labs(course):
    # Bench and Submit are separate, so the functional cases themselves must reject linear scans per query.
    buckets = max(len(c["bounds"]) * len(c["samples"]) for c in _problem(course, "latency_buckets").functional_cases())
    ranges = max(len(c["bytes"]) * len(c["queries"]) for c in _problem(course, "range_totals").functional_cases())
    trie = max(len(c["words"]) * len(c["queries"]) for c in _problem(course, "prefix_counts").functional_cases())
    bus = max(len(c["ops"]) ** 2 // 4 for c in _problem(course, "event_bus").functional_cases())
    assert min(buckets, ranges, trie, bus) >= 10**10


@pytest.mark.parametrize("course", ["cpp", "rust"], indirect=True, scope="module")
def test_compiled_labs_fit_the_grader(course):
    # One harness process reads every functional case and must finish within 60 s on the slowest
    # grader (an ARM worker with sanitizers). Inputs of 1.7M+ JSON values timed out there, so every
    # cpp version failed validation and prod kept the old course; inputs up to 1.5M passed.
    for slug in course.slugs():
        if course.meta(slug).get("kind", "code") != "code":
            continue
        text = "".join(json.dumps(case) for case in _problem(course, slug).functional_cases())
        values = text.count(",") + text.count("[")
        assert values <= 1_200_000, f"{slug}: {values} JSON values in functional cases"


@pytest.mark.skipif(not shutil.which("c++"), reason="needs a C++ compiler")
@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
@pytest.mark.parametrize("slug,standard", [("ring_buffer", 17), ("bounded_stack", 17), ("price_levels", 17), ("fix_fields", 17), ("order_book", 17),
                                           ("cpp26_pack", 20), ("cpp_format", 20), ("cpp23_expected", 23), ("cpp23_tour", 23), ("cpp26_pack", 26),
                                           ("cpp26_reflection", 26), ("cpp26_contracts", 26), ("cpp26_library", 26)])
def test_cpp_versions(course, tmp_path, slug, standard):
    # The board runs C++20. Check the older solutions in their original modes
    # and the complete local experiments on toolchains implementing each feature.
    compiler = ["c++", f"-std=c++{standard}", "-pedantic-errors", "-x", "c++", "-"]
    option = {"cpp26_reflection": "-freflection", "cpp26_contracts": "-fcontracts"}.get(slug)
    if option:
        if subprocess.run([*compiler, option, "-fsyntax-only"], input="", capture_output=True, text=True).returncode:
            pytest.skip(f"compiler has no {option}")
        compiler.insert(1, option)
    needs = {("cpp_format", 20): ["__cpp_lib_format"], ("cpp23_expected", 23): ["__cpp_lib_expected"],
             ("cpp23_tour", 23): ["__cpp_lib_print", "__cpp_lib_ranges_to_container", "__cpp_lib_ranges_enumerate"],
             ("cpp26_pack", 26): ["__cpp_pack_indexing"],
             ("cpp26_reflection", 26): ["__cpp_impl_reflection", "__cpp_expansion_statements"],
             ("cpp26_contracts", 26): ["__cpp_contracts 202"],
             ("cpp26_library", 26): ["__cpp_lib_inplace_vector", "__cpp_lib_function_ref", "__cpp_lib_saturation_arithmetic"]}.get((slug, standard), [])
    if needs:
        probe = subprocess.run([*compiler, "-dM", "-E"], input="#include <version>\n",
                               capture_output=True, text=True)
        missing = [feature for feature in needs if feature not in probe.stdout]
        if probe.returncode or missing:
            pytest.skip(f"compiler does not advertise {missing} in C++{standard} mode")
    if standard < 20:
        source = course.references(slug)["cpp"].read_text()
        subprocess.run([*compiler, "-fsyntax-only"], input=source, text=True, check=True)
        return
    [source] = [text for text in re.findall(r"```cpp\n(.*?)```", course.statement(slug), re.S) if "int main(" in text]
    binary = tmp_path / "example"
    subprocess.run([*compiler, "-o", str(binary)], input=source, text=True, check=True)
    result = subprocess.run([str(binary)], capture_output=True, text=True, check=True)
    if slug == "cpp26_pack":
        assert result.stdout.strip() == ("pack indexing" if standard == 26 else "tuple fallback")
    if slug in ("cpp_format", "cpp23_tour", "cpp26_reflection", "cpp26_contracts", "cpp26_library"):
        [printed] = re.findall(r"prints `([^`]*)`", course.statement(slug))
        assert result.stdout.rstrip() == printed


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node for the reader")
def test_reader_coverage(course):
    static = Path(__file__).resolve().parents[1] / "gymhub/board/static"
    script = (static / "course-stories.js").read_text() + """
const id = process.argv[1];
const library = (await import("./refresher-" + id + ".js")).default;
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const tracks = JSON.parse(readFileSync(0, "utf8"));
const items = tracks.flatMap(t => t.exercises.map(slug => ({slug, track:t.name})));
const story = courseStory({id}, items);
for (const {name, exercises} of tracks) {
  assert.ok(story.chapters.get(name), name);
  const cards = library.sections.find(s => s.title === name).cards;
  for (const [index, slug] of exercises.entries()) {
    const card = cards[library.assignment(slug).topic];
    assert.ok(card?.rule && card.trace && card.pitfall && exercises.includes(card.lesson), slug);
    if (id === "rattle") {
      assert.equal(card.lesson, exercises[index - index % 2], slug);
    }
  }
}
"""
    subprocess.run(["node", "--input-type=module", "-e", script, course.id], cwd=static,
                   input=json.dumps(course.manifest["tracks"]), text=True, check=True)


def _problem(course, slug):
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"{course.id}_{slug}", course.root / "problems" / slug / "problem.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build()


@pytest.mark.parametrize("course", ["python"], indirect=True, scope="module")
def test_python_streaming_labs_reject_eager_solutions(course):
    import types
    eager = {
        "merge_logs": lambda streams, limit: sorted(e for s in streams for e in s)[:limit],
        "first_errors": lambda lines, k: [l.rstrip("\n") for l in list(lines) if " ERROR " in l][:k],
    }
    for slug, solve in eager.items():
        problem = _problem(course, slug)
        module = types.SimpleNamespace(solve=solve)
        failed = 0
        for case in problem.functional_cases():
            args = [case[k] for k in problem.params]
            try:
                failed += problem.call(module, args) != problem.reference(*args)
            except AssertionError:
                failed += 1
        assert failed, slug


@pytest.mark.parametrize("course", ["python"], indirect=True, scope="module")
def test_build_order_cycle_case_blocks_its_dependent(course):
    problem = _problem(course, "build_order")
    [case] = [c for c in problem.functional_cases() if "cycle" in c.get("_name", "")]
    assert problem.reference(case["targets"]) == ["cycle", ["//cyc:a", "//cyc:b", "//cyc:c", "//cyc:user"]]


@pytest.mark.parametrize("course", ["rust"], indirect=True, scope="module")
def test_rust_boundary_cases(course):
    clock = _problem(course, "clock_parts")
    assert any(c["seconds"] == -2**31 for c in clock.functional_cases())
    assert clock.reference(-2**31) == [20, 45, 52]
    prefix = _problem(course, "utf8_prefix")
    assert {"text": "café!", "limit": 4} in prefix.functional_cases()
    assert prefix.reference("café!", 4) == "caf"
    assert prefix.reference("東京", 4) == "東"


@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
def test_vwap_has_a_case_that_defeats_rescans(course):
    problem = _problem(course, "vwap_window")
    # A per-trade backward rescan costs (shares in window) per trade.
    work = max(len(c["trades"]) * min(c["window"], len(c["trades"]))
               for c in problem.functional_cases() if all(q == 1 for _, q in c["trades"]))
    assert work >= 10**10
    perf = problem.performance_case(0)
    assert all(q == 1 for _, q in perf["trades"]) and perf["window"] * 2 >= len(perf["trades"])


@pytest.mark.skipif(not shutil.which("c++"), reason="needs a C++ compiler")
@pytest.mark.parametrize("course", ["cpp"], indirect=True, scope="module")
def test_owned_slab_rejects_copyable_or_throwing_moves(course, tmp_path):
    import gymkit
    harness = course.root / "problems" / "owned_slab" / "cpp" / "harness.cpp"
    good = course.references("owned_slab")["cpp"].read_text()
    shallow = (good.replace("Slab(const Slab&) = delete;", "Slab(const Slab&) = default;")
                   .replace("Slab& operator=(const Slab&) = delete;", "Slab& operator=(const Slab&) = default;")
                   .replace(" noexcept", ""))
    assert shallow != good
    include = Path(gymkit.__file__).parent / "cpp"
    for source, ok in ((good, True), (shallow, False)):
        (tmp_path / "solution.cpp").write_text(source)
        (tmp_path / "harness.cpp").write_text(harness.read_text())
        result = subprocess.run(["c++", "-std=c++20", "-fsyntax-only", "-I", str(include), "-I", str(tmp_path),
                                 str(tmp_path / "harness.cpp")], capture_output=True, text=True)
        assert (result.returncode == 0) == ok, result.stderr[-2000:]
        if not ok:
            assert "must not be copy-constructible" in result.stderr


@pytest.mark.parametrize("course", ["python"], indirect=True, scope="module")
def test_python_lesson_programs(course, tmp_path):
    # Every lesson is one complete program that runs cleanly and prints what the lesson says.
    import doctest
    import sys
    from concurrent.futures import ThreadPoolExecutor

    def check(slug):
        text = course.statement(slug)
        [source] = re.findall(r"```python\n(.*?)```", text, re.S)
        script = tmp_path / slug / f"{slug}.py"
        script.parent.mkdir()
        script.write_text(source)
        run = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=60,
                             cwd=script.parent)
        assert run.returncode == 0 and not run.stderr, f"{slug}: {run.stderr[-500:]}"
        printed = re.search(r"The program prints `([^`]*)`", text)
        assert printed, slug
        assert run.stdout.strip() == printed[1], slug

    lessons = [slug for slug in course.slugs() if course.meta(slug)["kind"] == "lesson"]
    assert len(lessons) == 107
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(check, lessons))
    # The short prompt sessions in a lesson show what Python really prints.
    # One at a time: doctest replaces sys.stdout.
    for slug in lessons:
        session = "\n\n".join(re.findall(r"```pycon\n(.*?)```", course.statement(slug), re.S))
        problems = []
        example = doctest.DocTestParser().get_doctest(session, {"__name__": "__main__"}, slug, None, 0)
        doctest.DocTestRunner(optionflags=doctest.ELLIPSIS).run(example, out=problems.append)
        assert not problems, "".join(problems)


# One plausible wrong or slow solution per lab whose tests are easy to weaken by accident:
# (lab, [(text in the reference solution, replacement)]).
PYTHON_MUTANTS = [
    ("folder_usage", [("files += inner_files", "files += 1")]),
    ("folder_usage", [("isinstance(value, dict)", "not isinstance(value, int) and value")]),
    ("warehouse_steps", [("0 <= nr < len(plan) and 0 <= nc < len(plan[0])", "nr < len(plan) and nc < len(plan[0])")]),
    ("warehouse_steps", [("[(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]", "[(r + 1, c), (r, c + 1)]")]),
    ("product_codes", [("CODE.fullmatch(code)", "CODE.match(code)")]),
    ("product_codes", [("[0-9]{4}", r"\d{4}")]),
    ("png_size", [("len(data) < 24", "len(data) < 8")]),
    ("png_size", [('">II"', '">ii"')]),
    ("open_invoices", [("paid_on IS NULL", "paid_on = NULL")]),
    ("open_invoices", [("cents DESC, id", "cents DESC, id DESC")]),
    ("customer_totals", [("AND o.state = 'paid'", "WHERE o.state = 'paid'")]),
    ("customer_totals", [("COUNT(o.id)", "COUNT(*)")]),
    ("customer_totals", [("GROUP BY c.id", "GROUP BY c.name")]),
    ("skip_missing", [("if value is None", "if not value")]),
    ("skip_missing", [("[*args, *kwargs.values()]", "args")]),
    ("disk_quota", [("n < 0 or n > self.free", "n > self.free")]),
    ("disk_quota", [("n < 0 or n > self._used", "n < 0")]),
    ("bill_shipping", [("lines = prices + [shipping]", "prices.append(shipping)\n    lines = prices")]),
    ("bill_shipping", [("shipping=500", "shipping")]),
    ("error_messages", [(r'.rstrip("\n")', "")]),
    ("fix_usage_report", [("len(durations) // 2", "len(durations) // 3")]),
    ("repair_invoice", [("amount >= 10", "amount > 10")]),
    ("event_bus", [("list(handlers.values())", "handlers.values()")]),
    ("refactor_shipping", [("(grams + 999) // 1000", "grams // 1000 + 1")]),
    ("text_editor", [("        self._undone.clear()\n", "")]),
    ("load_settings", [("path.parent / rest.strip()", "Path(rest.strip())")]),
    ("test_discount", [("    assert discount(1001, True) == 950\n", "")]),
    ("search_query", [("comparable(a, b) and a < b", "a < b")]),
    ("diff_exports", [("a[1] != b[1]", "a[1] and a[1] != b[1]")]),
    ("review_pages", [("if token is None", "if not token")]),
    ("payment_reminders", [(".quantize(CENT, ROUND_HALF_UP)", ".quantize(CENT)")]),
    ("same_person", [("accounts_with.pop(address, [])", "accounts_with[address]")]),
    ("render_template", [("html.escape(text)", "html.escape(text, quote=False)")]),
    ("duplicate_files", [("files, lambda path: path.stat().st_size", "files, lambda path: 0")]),
    ("review_upload", [(".fullmatch(", ".match(")]),
    ("review_upload", [("except BaseException", "except ValueError")]),
    ("place_order", [("with conn:", "if True:")]),
    ("review_customer_search", [('.replace("_", "\\\\_")', "")]),
    ("stream_pages", [("token is None", "not token")]),
    ("price_search", [("        await asyncio.gather(*tasks.values(), return_exceptions=True)\n", "")]),
    ("repair_ticket_shop", [("        finally:", "        except ValueError:")]),
    ("count_visitors", [("(size + 7) // 8", "size // 8")]),
    ("expense_storage", [("type(value.get(name)) is kind", "isinstance(value.get(name), kind)")]),
    ("expense_cli", [("(ValueError, OSError)", "ValueError")]),
    ("download_log", [("type(e).__name__  ", "str(e)  ")]),
    ("import_log", [("INSERT OR IGNORE", "INSERT OR REPLACE")]),
    ("slow_pages", [("place * 100 >= total * 95", "place * 100 > total * 95")]),
    ("status_page", [("len(body)", "len(text)")]),
    ("ttl_cache", [("(args, frozenset(kwargs.items()))", "args + tuple(sorted(kwargs.items()))")]),
    ("transaction", [("self.undo.pop()", "self.undo.pop(mark)")]),
    ("load_config", [("type(value) is not tp", "not isinstance(value, tp)")]),
    ("load_config", [("ConfigError(sorted(errors))", "ConfigError(errors)")]),
    ("safe_write", [("        os.unlink(tmp)\n", "")]),
    ("tail_lines", [("newlines <= n", "newlines < n")]),
    ("stream_records", [("len(buf) - 1", "len(buf)")]),
    ("wal_replay", [("size == 0 or ", "")]),
    ("count_visits", [("max(last, excluded.last)", "excluded.last")]),
    ("last_good_deploy", [("LEFT JOIN", "JOIN")]),
    ("single_flight", [("asyncio.shield(task)", "task")]),
    ("micro_batcher", [("            self.timer.cancel()\n", "")]),
    ("compact_series", [('array("q", [0])', "[0]")]),
    ("build_keys", [("sorted(keys[d] for d in deps[name])", "sorted(deps[name])")]),
    ("run_build", [("heapq.heappop(ready)", "ready.pop()")]),
]


@pytest.mark.parametrize("course", ["python"], indirect=True, scope="module")
@pytest.mark.parametrize("slug,edits", PYTHON_MUTANTS, ids=[f"{s}-{i}" for i, (s, _) in enumerate(PYTHON_MUTANTS)])
def test_python_labs_reject_wrong_solutions(course, tmp_path, slug, edits):
    import sys
    source = course.references(slug)["python"].read_text()
    for old, new in edits:
        assert old in source
        source = source.replace(old, new)
    solution = tmp_path / "solution.py"
    solution.write_text(source)
    run = subprocess.run([sys.executable, "-m", "gymkit", str(course.root), "test", slug, "--lang", "python",
                          "--file", str(solution)], capture_output=True, text=True, timeout=120)
    assert run.returncode != 0 and "FAIL" in run.stdout + run.stderr, run.stdout[-500:]


# Threads and servers don't work in a browser page. These lessons have a second program for the learner's computer.
@pytest.mark.parametrize("course", ["python"], indirect=True, scope="module")
@pytest.mark.parametrize("slug", ["py_http_client", "py_concurrency", "py_locks", "py_pools", "py_http_server"])
def test_python_programs_for_the_computer(course, tmp_path, slug):
    import sys
    text = course.statement(slug)
    [(name, source, printed)] = re.findall(r"```text\n# (\w+\.py)\n(.*?)```\n\nIt prints `([^`]*)`", text, re.S)
    assert f"`python3 {name}`" in text
    (tmp_path / name).write_text(source)
    run = subprocess.run([sys.executable, name], capture_output=True, text=True, timeout=60, cwd=tmp_path)
    assert run.returncode == 0 and not run.stderr, run.stderr[-500:]
    assert run.stdout.strip() == printed
    [in_browser] = re.findall(r"```python\n(.*?)```", text, re.S)
    assert not re.search(r"^(?:import|from) (?:threading|http)|(?:Thread|Process)PoolExecutor", in_browser, re.M)


# The last lesson of each project lists its files. A learner copies them and runs their tests.
@pytest.mark.parametrize("course", ["python"], indirect=True, scope="module")
@pytest.mark.parametrize("slug,oldest", [("py_expense_app", (3, 10)), ("py_log_app", (3, 11)), ("py_build_app", (3, 11))])
def test_python_projects(course, tmp_path, slug, oldest):
    import os
    import sys
    if sys.version_info < oldest:
        pytest.skip(f"needs Python {oldest[0]}.{oldest[1]}")
    text = course.statement(slug)
    files = re.findall(r"```text\n# (\S+)\n(.*?)```", text, re.S)
    assert any(name.startswith("tests/") for name, _ in files)
    for name, source in files:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:xdist"], cwd=tmp_path,
                         env={**os.environ, "PYTHONPATH": str(tmp_path), "PYTEST_ADDOPTS": ""},
                         capture_output=True, text=True, timeout=120)
    [passed] = re.findall(r"`(\d+ passed)`", text)
    assert run.returncode == 0 and passed in run.stdout, (run.stdout + run.stderr)[-3000:]
