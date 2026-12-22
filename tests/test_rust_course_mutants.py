"""The Rust course's systems labs reject the mistakes their lessons warn about."""

import json
import shutil

import pytest

from gymhub import courses, packages
from gymkit import rust

pytestmark = pytest.mark.skipif(not shutil.which("rustc"), reason="needs a Rust compiler")

# (exercise, reference code, plausible mistake)
MUTANTS = {
    "lru: get keeps the old order": ("lru_bytes", "self.unlink(i);\n        self.link_newest(i);\n        Some", "Some"),
    "lru: get scans every entry": ("lru_bytes", "*self.slots.get(key)?", "self.nodes.iter().position(|n| n.key == key)?"),
    "router: never leaves a literal branch": (
        "route_match", "if let Some(route) = self.walk(next, tail, values) {\n                return Some(route);\n            }\n        }\n        if let (Some(next)",
        "return self.walk(next, tail, values);\n        }\n        if let (Some(next)"),
    "router: keeps captures of a dead end": ("route_match", "values.pop();", ""),
    "allocator: ignores the left neighbor": ("first_fit", "if prev + prev_len == offset", "if false"),
    "allocator: alignment overflows": ("first_fit", "start.checked_add(align - 1)?", "start.wrapping_add(align - 1)"),
    "queue: close wakes one consumer": ("job_queue", "self.not_empty.notify_all()", "self.not_empty.notify_one()"),
    "queue: close loses accepted jobs": ("job_queue", "let item = state.items.pop_front();",
                                         "let item = if state.closed { None } else { state.items.pop_front() };"),
    "queue: no backpressure": ("job_queue", "s.items.len() == self.capacity", "false"),
    "parallel map: fixed chunks": (
        "parallel_map", "let i = next.fetch_add(1, Ordering::Relaxed);",
        "thread_local!(static AT: std::cell::Cell<(usize, usize)> = std::cell::Cell::new((0, 0)));\n"
        "            let size = items.len() / workers + 1;\n"
        "            let i = AT.with(|a| { let (mut at, end) = a.get(); if at == end { if end > 0 { return items.len(); } "
        "at = next.fetch_add(size, Ordering::Relaxed); a.set((at, at + size)); } let e = a.get().1; a.set((at + 1, e)); at });"),
    "parallel map: one thread": ("parallel_map", "0..workers.min(items.len())", "0..1"),
    "parallel map: runs on after an error": ("parallel_map", "failed.store(true", "failed.store(false"),
    "parallel map: error by completion time": ("parallel_map", "all.sort_unstable_by_key(|(i, _)| *i);",
                                               "all.sort_by_key(|(i, r)| (r.is_ok(), std::cmp::Reverse(*i)));"),
    "single flight: a panic strands the waiters": ("single_flight", "slots.remove(self.key);", ""),
    "single flight: every caller loads": ("single_flight", "slots = self.changed.wait(slots).unwrap()", "break"),
    "executor: clears the flag after the poll": ("run_tasks", "state.1[id] = false;\n        id", "id"),
    "executor: queues a task twice": ("run_tasks", "if !state.1[id]", "if true"),
    "join: a new future is not polled": ("join_limit", "match task.as_mut().poll(cx) {\n                Poll::Ready(value) => this.outputs[i] = Some(value),\n                Poll::Pending => this.active.push((i, task)),\n            }",
                                         "this.active.push((i, task));"),
    "join: no limit": ("join_limit", "this.active.len() < this.limit", "true"),
    "join: one at a time": ("join_limit", "this.active.len() < this.limit", "this.active.is_empty()"),
    "inline vec: leaks what is left": ("inline_vec", "while self.pop().is_some() {}", ""),
    "inline vec: keeps the removed element": ("inline_vec", "std::ptr::copy(at.add(1), at, self.len - i);", ""),
    "http: accepts two lengths": ("request_head", "lengths > 1 ||", ""),
    "http: accepts a bare line feed": ("request_head", "b'\\r' | b'\\n' | 0", "b'\\r' | 0"),
    "http: limit off by one": ("request_head", "const LIMIT: usize = 8192;", "const LIMIT: usize = 8193;"),
    "stations: a string per row": ("station_stats", "let (name, t) = row(line).ok_or(i + 1)?;",
                                   "let (name, t) = row(line).ok_or(i + 1)?; std::hint::black_box(name.to_vec());"),
    "stations: loses the sign": ("station_stats", "if negative { -n } else { n }", "if negative && n >= 10 { -n } else { n }"),
    "replay: trusts the bytes": ("replay_log", "if crc32(body) != crc", "if false"),
    "replay: deletion becomes an empty value": ("replay_log", "None => { map.remove(record.key); }",
                                                "None => { map.insert(record.key.to_owned(), vec![]); }"),
    "store: leaves a partial record": ("kv_store", "self.disk.set_len(self.end)?;", ""),
    "store: leaves a torn tail": ("kv_store", "disk.set_len(at as u64)?;", ""),
    "store: updates the index before the write": (
        "kv_store", "self.append(&encode(key, Some(value))?)?;\n        self.index.insert(key.to_owned(), (at, value.len()));",
        "self.index.insert(key.to_owned(), (at, value.len()));\n        self.append(&encode(key, Some(value))?)?;"),
    "compaction: always drops tombstones": ("compact_segments", "|| !self.full", ""),
    "compaction: the oldest version wins": ("compact_segments", "self.heap.push((Reverse(key), i, value));",
                                            "self.heap.push((Reverse(key), usize::MAX - i, value));"),
    "compaction: returns every version": ("compact_segments", "|(k, _, _)| k.0 == key", "|_| false"),
}


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["rust"])
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("rust"))


@pytest.mark.parametrize("name", MUTANTS)
def test_rejects(course, tmp_path, name):
    from tests.test_language_courses import _problem

    slug, old, new = MUTANTS[name]
    source = course.references(slug)["rust"].read_text()
    assert source.count(old) == 1
    solution = tmp_path / "solution.rs"
    solution.write_text(source.replace(old, new))
    problem = _problem(course, slug)
    cases = problem.functional_cases()
    exe = rust.build(course.root / "problems" / slug, solution, "test")
    try:
        results = rust.run(exe, [[case[p] for p in problem.params] for case in cases], timeout=60)
    except rust.RunError:
        return  # the process crashed or ran out of time
    expected = [json.loads(json.dumps(problem.reference(*(case[p] for p in problem.params)))) for case in cases]
    assert any(r.get("result") != want for r, want in zip(results, expected, strict=True))
