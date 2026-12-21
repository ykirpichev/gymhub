import {course} from "./refresher-course.js";

export default course("Rust", [
  ["1 · Ownership and borrowing", [
    {exercises: "ownership last_use slice_types rust_syntax count_late calibrate", lesson: "ownership",
      title: "Borrow or own",
      rule: "Many readers or one writer. A borrow lasts until its last use.",
      trace: "&[T] reads, &mut [T] edits, &mut Vec<T> resizes, Vec<T> owns.",
      pitfall: "A live reference into a Vec blocks push, because push may reallocate."},
    {exercises: "compact_trace compact_series", lesson: "compact_trace",
      title: "Filter in place",
      rule: "Copy each kept element from the read index to the write index, then truncate.",
      trace: "points[w] = p; w += 1; ... points.truncate(w);",
      pitfall: "Compare late timestamps with the last accepted point, not the last written one."},
  ]],
  ["2 · Errors and parsing", [
    {exercises: "rust_result early_exit packet_error alerts parse_field line_trace line_protocol", lesson: "rust_result",
      title: "Parse to Result",
      rule: "Return an error enum with the data the caller needs. ? exits at the first failure.",
      trace: "v.strip_suffix('i').map(|n| n.parse::<i64>())",
      pitfall: "\"inf\" and \"NaN\" parse as f64; check is_finite()."},
  ]],
  ["3 · Collections and lifetimes", [
    {exercises: "rust_collections entry_api rollup", lesson: "rust_collections",
      title: "Borrowed map keys",
      rule: "Key maps with &str borrowed from the input; clone only for output. BTreeMap iterates in order.",
      trace: "*m.entry((name.as_str(), start)).or_insert(0) += 1;",
      pitfall: "-7 / 60 == 0. Use div_euclid for buckets."},
  ]],
  ["4 · Traits and streaming state", [
    {exercises: "rust_traits dispatch_match outside_band window_max", lesson: "rust_traits",
      title: "Monotonic deque",
      rule: "Expire from the front, pop smaller-or-equal values from the back, push. The front is the maximum.",
      trace: "while back.value <= v { pop_back }",
      pitfall: "Rescanning the window on every push is O(n × window)."},
  ]],
  ["5 · Concurrency", [
    {exercises: "scoped_workers thread_order send_sync", lesson: "scoped_workers",
      title: "Scoped threads",
      rule: "thread::scope joins before returning, so its threads may borrow locals. Give each thread its own output.",
      trace: "std::thread::scope(|s| { s.spawn(|| work(&data[..half])); });",
      pitfall: "Rc is not Send; a MutexGuard held across a blocking call serializes everything."},
  ]],
  ["6 · Project · Alert with hysteresis", [
    {exercises: "alert_design transitions stream_log alert_trace hysteresis", lesson: "alert_design",
      title: "Alert state machine",
      rule: "Drop late samples, compute the gap, then apply one transition per sample. Fire above, clear below.",
      trace: "Ok → Pending(n) → Firing → Ok",
      pitfall: "A gap resets a pending streak, never a firing alert."},
  ]],
]);
