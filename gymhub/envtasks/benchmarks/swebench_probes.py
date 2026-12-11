"""Host-side Linux cgroup v2 resource measurements for the SWE-bench CI experiment (B2).

docs/design/arena/swe-bench-execution.md, "Capacity measurements (host side)". These numbers are
telemetry for sizing a proposed profile on one Linux runner and one instance. They are not a
qualified runtime measurement. Nothing here feeds attempt classification. Every unsupported,
malformed or unavailable read gives an explicit `partial` or `unavailable` status with null values,
never zero.

    resolve_container_cgroup(pid, container_id)
        The container's cgroup directory from trusted host data. Docker reports State.Pid; the host
        `/proc/<pid>/cgroup` must be exactly one cgroup v2 line whose last path component names the
        full 64-hex container ID (`docker-<id>.scope` or `<id>`). Symlinks and `..` are refused.
    CgroupSampler(max_samples=MAX_SAMPLES)
        attach(container_id, pid) once while the container runs, keeping a directory descriptor.
        Then sample(point) at fixed points; the transport always samples before kill and before
        removal, because the container's scope disappears when it stops. result() returns fixed
        fields only.
    controller()
        The controller's own footprint: memory.peak of its own cgroup (the systemd service, Docker CLI
        children included) beside getrusage maxima normalized to bytes, with the platform's ru_maxrss
        unit stated. The two are never added.
    validate_result(), validate_controller()
        Strict checks of the fixed public shapes.

Every kernel file read is at most 4 KiB. Numbers must be decimal integers within explicit bounds.
Duplicate keys are refused. Kernel-known extra keys are allowed; the required keys are checked.
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import resource
import sys

MAX_FILE = 4096
MAX_LINES = 128
MAX_VALUE = 2**63 - 1
MAX_PID = 4_194_304
# Fixed per-attempt sample cap. Worst case: 1 after start, 5 after staging steps, 12 after counted
# execs (eval included), 1 before kill and 1 before removal: 20. The cap leaves room and is checked by
# a test against the transport's constants.
MAX_SAMPLES = 32
INSPECT_SEC = 5.0
CONTAINER_ID = re.compile(r"[0-9a-f]{64}\Z")
KEY = re.compile(rb"[a-z][a-z0-9_.]{0,63}\Z")
POINT = re.compile(r"[a-z][a-z0-9_]{0,31}\Z")
FINAL_POINTS = ("before_kill", "before_close")
MEMORY_EVENTS_REQUIRED = ("max", "oom", "oom_kill")
MEMORY_STAT_REQUIRED = ("anon", "file", "shmem")
CPU_STAT_REQUIRED = ("usage_usec",)
RESULT_KEYS = ("status", "reason", "samples", "failed_samples", "skipped_samples", "captured_before_stop",
               "memory_peak_bytes", "pids_peak", "pids_peak_source", "shmem_max_sampled_bytes",
               "anon_max_sampled_bytes", "memory_max_events", "oom_events", "oom_kill_events",
               "cpu_usage_usec", "cpu_nr_throttled", "cpu_throttled_usec")
REASONS = ("not_attached", "no_pid", "proc_unreadable", "not_cgroup_v2", "not_container_scope",
           "path_unsafe", "cgroup_missing", "sample_failed", "sample_cap", "no_final_sample", "result_invalid",
           "deadline")  # deadline: the attempt's absolute deadline had passed, so no kernel read was made
PARTIAL_REASONS = ("sample_cap", "deadline", "sample_failed", "no_final_sample")


class ProbeError(ValueError):
    """A kernel or engine value that is missing, malformed or outside its bounds."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _read(path_or_name, dir_fd=None) -> bytes:
    """At most MAX_FILE bytes from a kernel file, never following a symlink."""
    try:
        fd = os.open(path_or_name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=dir_fd)
    except FileNotFoundError:
        raise ProbeError("absent") from None  # no such file: distinct from a symlink (ELOOP) or EACCES
    except OSError:
        raise ProbeError("unreadable") from None
    try:
        data = b""
        while len(data) <= MAX_FILE:
            chunk = os.read(fd, MAX_FILE + 1 - len(data))
            if not chunk:
                break
            data += chunk
    except OSError:
        raise ProbeError("unreadable") from None
    finally:
        os.close(fd)
    if len(data) > MAX_FILE:
        raise ProbeError("oversized")
    return data


def _integer(raw: bytes) -> int:
    if not raw or not raw.isdigit() or len(raw) > 19 or (len(raw) > 1 and raw[:1] == b"0"):
        raise ProbeError("malformed")
    value = int(raw)
    if value > MAX_VALUE:
        raise ProbeError("malformed")
    return value


def parse_single(data: bytes) -> int:
    """One decimal integer followed by one newline (memory.peak, pids.current, pids.peak)."""
    if type(data) is not bytes or not data.endswith(b"\n") or data.count(b"\n") != 1:
        raise ProbeError("malformed")
    return _integer(data[:-1])


def parse_keyed(data: bytes, required=()) -> dict:
    """`key value` lines (memory.events, memory.stat, cpu.stat). Extra well-formed keys are allowed,
    duplicates and missing required keys are refused."""
    if type(data) is not bytes or not data.endswith(b"\n"):
        raise ProbeError("malformed")
    lines = data[:-1].split(b"\n")
    if len(lines) > MAX_LINES:
        raise ProbeError("malformed")
    values = {}
    for line in lines:
        parts = line.split(b" ")
        if len(parts) != 2 or not KEY.match(parts[0]):
            raise ProbeError("malformed")
        key = parts[0].decode("ascii")
        if key in values:
            raise ProbeError("duplicate")
        values[key] = _integer(parts[1])
    if any(key not in values for key in required):
        raise ProbeError("missing")
    return values


def _cgroup_path(data: bytes) -> tuple[str, ...]:
    """The single cgroup v2 path in /proc/<pid>/cgroup, as safe components."""
    try:
        text = data.decode("ascii")
    except UnicodeError:
        raise ProbeError("not_cgroup_v2") from None
    lines = [line for line in text.split("\n") if line]
    if len(lines) != 1 or not text.endswith("\n") or not lines[0].startswith("0::/"):
        raise ProbeError("not_cgroup_v2")
    path = lines[0][4:]
    parts = tuple(path.split("/")) if path else ()
    if not parts or any(part in ("", ".", "..") or not part.isprintable() or "\\" in part for part in parts):
        raise ProbeError("path_unsafe")
    return parts


def _open_dir(root: Path, parts: tuple[str, ...]) -> int:
    """A directory descriptor for root/parts, walking one component at a time with O_NOFOLLOW."""
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(root, flags)
    except OSError:
        raise ProbeError("cgroup_missing") from None
    try:
        for part in parts:
            try:
                child = os.open(part, flags, dir_fd=fd)
            except OSError:
                raise ProbeError("cgroup_missing") from None
            os.close(fd)
            fd = child
    except BaseException:
        os.close(fd)
        raise
    return fd


def resolve_container_cgroup(pid, container_id, *, proc_root=Path("/proc"),
                             cgroup_root=Path("/sys/fs/cgroup")) -> int:
    """A directory descriptor for the container's own cgroup, from host /proc. Raises ProbeError."""
    if type(pid) is not int or not 1 <= pid <= MAX_PID:
        raise ProbeError("no_pid")
    if type(container_id) is not str or not CONTAINER_ID.match(container_id):
        raise ProbeError("not_container_scope")
    try:
        data = _read(Path(proc_root) / str(pid) / "cgroup")
    except ProbeError:
        raise ProbeError("proc_unreadable") from None
    parts = _cgroup_path(data)
    if parts[-1] not in (f"docker-{container_id}.scope", container_id):
        raise ProbeError("not_container_scope")
    return _open_dir(Path(cgroup_root), parts)


def read_sample(dir_fd: int) -> dict:
    """One sample of the container's cgroup. memory.peak is required; pids.peak is optional."""
    sample = {"memory_peak": parse_single(_read("memory.peak", dir_fd)),
              "pids_current": parse_single(_read("pids.current", dir_fd))}
    try:
        raw = _read("pids.peak", dir_fd)
    except ProbeError as exc:
        if exc.reason != "absent":
            raise  # symlinked, unreadable or oversized: a failed sample, never a fallback
        sample["pids_peak"] = None  # only a kernel without pids.peak; never replaced by pids.current here
    else:
        sample["pids_peak"] = parse_single(raw)  # malformed or out of range fails the sample
    events = parse_keyed(_read("memory.events", dir_fd), MEMORY_EVENTS_REQUIRED)
    stat = parse_keyed(_read("memory.stat", dir_fd), MEMORY_STAT_REQUIRED)
    cpu = parse_keyed(_read("cpu.stat", dir_fd), CPU_STAT_REQUIRED)
    sample.update(memory_max_events=events["max"], oom=events["oom"], oom_kill=events["oom_kill"],
                  shmem=stat["shmem"], anon=stat["anon"], usage_usec=cpu["usage_usec"],
                  nr_throttled=cpu.get("nr_throttled"), throttled_usec=cpu.get("throttled_usec"))
    bounds = {"memory_peak": MAX_BYTES, "pids_current": MAX_PID, "pids_peak": MAX_PID,
              "memory_max_events": MAX_EVENTS, "oom": MAX_EVENTS, "oom_kill": MAX_EVENTS, "shmem": MAX_BYTES,
              "anon": MAX_BYTES, "usage_usec": MAX_USEC, "nr_throttled": MAX_EVENTS, "throttled_usec": MAX_USEC}
    if any(sample[key] is not None and sample[key] > high for key, high in bounds.items()):
        raise ProbeError("malformed")
    return sample


class CgroupSampler:
    """Fixed-count host samples of one container's cgroup. Never raises out of attach/sample/release."""

    def __init__(self, *, max_samples: int = MAX_SAMPLES, proc_root=Path("/proc"),
                 cgroup_root=Path("/sys/fs/cgroup")):
        if type(max_samples) is not int or not 1 <= max_samples <= MAX_SAMPLES:
            raise ValueError("sample cap outside its bound")
        self.max_samples, self.proc_root, self.cgroup_root = max_samples, proc_root, cgroup_root
        self._fd: int | None = None
        self.reason: str | None = "not_attached"
        self.samples: list[dict] = []
        self.failed = 0
        self.skipped = 0
        self.attempted = 0
        self.capped = False
        self.final = False

    def attach(self, container_id, pid) -> None:
        if self._fd is not None or self.reason != "not_attached":
            return
        try:
            self._fd = resolve_container_cgroup(pid, container_id, proc_root=self.proc_root,
                                                cgroup_root=self.cgroup_root)
            self.reason = None
        except ProbeError as exc:
            self.reason = exc.reason if exc.reason in REASONS else "cgroup_missing"
        except Exception:
            self.reason = "cgroup_missing"

    def sample(self, point: str) -> None:
        if type(point) is not str or not POINT.match(point) or self._fd is None:
            return
        if self.attempted >= self.max_samples:
            self.capped = True
            return
        self.attempted += 1
        try:
            self.samples.append(read_sample(self._fd))
        except Exception:
            self.failed += 1
            return
        if point in FINAL_POINTS:
            self.final = True

    def skip(self, point: str | None = None) -> None:
        """Record a sample (or the attach) not taken because the attempt's deadline passed. No I/O."""
        if self._fd is None:
            if self.reason == "not_attached":
                self.reason = "deadline"
            return
        if self.attempted >= self.max_samples:
            self.capped = True
            return
        self.attempted += 1
        self.skipped += 1

    def release(self) -> None:
        fd, self._fd = self._fd, None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    def result(self) -> dict:
        """Fixed keys. `memory_peak_bytes` is the kernel's memory.peak at the last good sample;
        `pids_peak` is the kernel's pids.peak only if every sample had it, otherwise the largest sampled
        pids.current, labelled `sampled_current`. shmem and anon are sampled maxima, not peaks."""
        good = self.samples
        empty = dict.fromkeys(RESULT_KEYS)
        empty.update(samples=len(good), failed_samples=self.failed, skipped_samples=self.skipped,
                     captured_before_stop=self.final)
        if self.reason is not None or not good:
            empty.update(status="unavailable",
                         reason=self.reason or ("sample_failed" if self.failed else "deadline" if self.skipped
                                                else "no_final_sample"))
            return empty

        def largest(key):
            values = [s[key] for s in good if s[key] is not None]
            return max(values) if len(values) == len(good) else None
        kernel_pids = all(s["pids_peak"] is not None for s in good)
        result = dict(empty)
        result.update(memory_peak_bytes=max(s["memory_peak"] for s in good),
                      pids_peak=largest("pids_peak") if kernel_pids else largest("pids_current"),
                      pids_peak_source="kernel" if kernel_pids else "sampled_current",
                      shmem_max_sampled_bytes=largest("shmem"), anon_max_sampled_bytes=largest("anon"),
                      memory_max_events=good[-1]["memory_max_events"], oom_events=good[-1]["oom"],
                      oom_kill_events=good[-1]["oom_kill"], cpu_usage_usec=good[-1]["usage_usec"],
                      cpu_nr_throttled=good[-1]["nr_throttled"], cpu_throttled_usec=good[-1]["throttled_usec"])
        if self.capped:
            result.update(status="partial", reason="sample_cap")
        elif self.skipped:
            result.update(status="partial", reason="deadline")
        elif self.failed:
            result.update(status="partial", reason="sample_failed")
        elif not self.final:
            result.update(status="partial", reason="no_final_sample")
        else:
            result.update(status="complete", reason=None)
        return result


MAX_BYTES = 64 * 1024**3        # far above any profile's memory; a larger value is a malformed read
MAX_EVENTS = 2**32
MAX_USEC = 10**13               # about 115 days of CPU time
STATUSES = ("complete", "partial", "unavailable")
PIDS_SOURCES = ("kernel", "sampled_current")
_BOUNDS = {"memory_peak_bytes": MAX_BYTES, "shmem_max_sampled_bytes": MAX_BYTES, "anon_max_sampled_bytes": MAX_BYTES,
           "pids_peak": MAX_PID, "memory_max_events": MAX_EVENTS, "oom_events": MAX_EVENTS,
           "oom_kill_events": MAX_EVENTS, "cpu_usage_usec": MAX_USEC, "cpu_nr_throttled": MAX_EVENTS,
           "cpu_throttled_usec": MAX_USEC}
_OPTIONAL = ("cpu_nr_throttled", "cpu_throttled_usec")  # cpu.stat lacks them without the cpu controller


def _bounded(value, high) -> bool:
    return type(value) is int and 0 <= value <= high


def validate_result(value) -> None:
    """Strict check of one CgroupSampler.result(): fixed keys, enums, bounds, and nulls exactly where
    the status says data is missing. Raises ProbeError("schema")."""
    if type(value) is not dict or tuple(sorted(value)) != tuple(sorted(RESULT_KEYS)):
        raise ProbeError("schema")
    status, reason = value["status"], value["reason"]
    samples, failed, final = value["samples"], value["failed_samples"], value["captured_before_stop"]
    skipped = value["skipped_samples"]
    if (status not in STATUSES or not (reason is None or reason in REASONS) or type(final) is not bool
            or not all(_bounded(count, MAX_SAMPLES) for count in (samples, failed, skipped))
            or samples + failed + skipped > MAX_SAMPLES):
        raise ProbeError("schema")
    numbers = {key: value[key] for key in _BOUNDS}
    if any(number is not None and not _bounded(number, _BOUNDS[key]) for key, number in numbers.items()):
        raise ProbeError("schema")
    if status == "unavailable":
        if (reason is None or samples != 0 or final or any(number is not None for number in numbers.values())
                or value["pids_peak_source"] is not None):
            raise ProbeError("schema")
        return
    required = [key for key in _BOUNDS if key not in _OPTIONAL]
    if (samples < 1 or any(numbers[key] is None for key in required)
            or value["pids_peak_source"] not in PIDS_SOURCES):
        raise ProbeError("schema")
    if status == "complete" and (reason is not None or failed != 0 or skipped != 0 or not final):
        raise ProbeError("schema")
    if status == "partial" and reason not in PARTIAL_REASONS:
        raise ProbeError("schema")


def own_cgroup_memory_peak(*, proc_root=Path("/proc"), cgroup_root=Path("/sys/fs/cgroup")) -> dict:
    """The calling process's own cgroup memory.peak (the systemd service, CLI children included)."""
    try:
        parts = _cgroup_path(_read(Path(proc_root) / "self" / "cgroup"))
        fd = _open_dir(Path(cgroup_root), parts)
        try:
            peak = parse_single(_read("memory.peak", fd))
        finally:
            os.close(fd)
    except ProbeError:
        return {"status": "unavailable", "memory_peak_bytes": None}
    return {"status": "kernel", "memory_peak_bytes": peak}


def max_rss(*, platform: str | None = None, usage=resource.getrusage) -> dict:
    """getrusage ru_maxrss for this process and its largest single reaped child, in bytes.

    Linux reports KiB and macOS reports bytes. The children value is the maximum of any one reaped
    child, not a sum and not the service peak; own_cgroup_memory_peak() is the service total."""
    platform = sys.platform if platform is None else platform
    if platform.startswith("linux"):
        unit, scale = "kibibytes", 1024
    elif platform == "darwin":
        unit, scale = "bytes", 1
    else:
        return {"reported_unit": "unknown", "self_bytes": None, "largest_child_bytes": None}
    try:
        own, children = usage(resource.RUSAGE_SELF).ru_maxrss, usage(resource.RUSAGE_CHILDREN).ru_maxrss
    except Exception:
        own = children = None
    if not (_bounded(own, MAX_BYTES // scale) and _bounded(children, MAX_BYTES // scale)):
        return {"reported_unit": unit, "self_bytes": None, "largest_child_bytes": None}
    return {"reported_unit": unit, "self_bytes": own * scale, "largest_child_bytes": children * scale}


CONTROLLER_KEYS = ("platform", "service_memory_peak_bytes", "service_peak_source", "rss_reported_unit",
                   "rss_self_bytes", "rss_largest_child_bytes")
PLATFORM_UNITS = {"linux": "kibibytes", "darwin": "bytes", "other": "unknown"}


def controller(*, platform: str | None = None, proc_root=Path("/proc"), cgroup_root=Path("/sys/fs/cgroup"),
               usage=resource.getrusage) -> dict:
    """The controller's own footprint: its service cgroup's kernel memory.peak (the systemd service with
    every Docker CLI child) and getrusage maxima. The two are reported side by side, never added."""
    platform = sys.platform if platform is None else platform
    name = "linux" if platform.startswith("linux") else "darwin" if platform == "darwin" else "other"
    service = (own_cgroup_memory_peak(proc_root=proc_root, cgroup_root=cgroup_root) if name == "linux"
               else {"status": "unavailable", "memory_peak_bytes": None})
    peak = service["memory_peak_bytes"]
    if peak is not None and not _bounded(peak, MAX_BYTES):
        service, peak = {"status": "unavailable"}, None
    rss = max_rss(platform=platform, usage=usage)
    return {"platform": name, "service_memory_peak_bytes": peak, "service_peak_source": service["status"],
            "rss_reported_unit": rss["reported_unit"], "rss_self_bytes": rss["self_bytes"],
            "rss_largest_child_bytes": rss["largest_child_bytes"]}


def validate_controller(value) -> None:
    if type(value) is not dict or tuple(sorted(value)) != tuple(sorted(CONTROLLER_KEYS)):
        raise ProbeError("schema")
    if value["platform"] not in PLATFORM_UNITS or value["rss_reported_unit"] != PLATFORM_UNITS[value["platform"]]:
        raise ProbeError("schema")
    source, peak = value["service_peak_source"], value["service_memory_peak_bytes"]
    if not ((source == "kernel" and _bounded(peak, MAX_BYTES)) or (source == "unavailable" and peak is None)):
        raise ProbeError("schema")
    rss = (value["rss_self_bytes"], value["rss_largest_child_bytes"])
    if not (all(_bounded(x, MAX_BYTES) for x in rss) or all(x is None for x in rss)):
        raise ProbeError("schema")
    if value["platform"] == "other" and rss != (None, None):
        raise ProbeError("schema")
