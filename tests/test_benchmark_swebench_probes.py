"""Host cgroup v2 probes on a synthetic /proc and /sys/fs/cgroup (no Docker, no Linux needed)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from gymhub.envtasks.benchmarks import swebench_probes as probes
from gymhub.envtasks.benchmarks import swebench_transport as tr

CID = "c" * 64
PID = 4242
SCOPE = ("system.slice", f"docker-{CID}.scope")
FILES = {
    "memory.peak": b"104857600\n",
    "pids.current": b"7\n",
    "pids.peak": b"19\n",
    "memory.events": b"low 0\nhigh 0\nmax 2\noom 0\noom_kill 0\noom_group_kill 0\n",
    "memory.stat": b"anon 50000\nfile 9000\nkernel 100\nshmem 4096\nfile_mapped 10\n",
    "cpu.stat": b"usage_usec 123456\nuser_usec 100000\nsystem_usec 23456\nnr_periods 9\n"
                b"nr_throttled 3\nthrottled_usec 777\ncore_sched.force_idle_usec 0\n",
}


def fake_host(tmp_path, *, parts=SCOPE, cgroup_line=None, files=None, drop=()):
    proc, root = tmp_path / "proc", tmp_path / "cgroup"
    (proc / str(PID)).mkdir(parents=True)
    line = cgroup_line if cgroup_line is not None else ("0::/" + "/".join(parts) + "\n").encode()
    (proc / str(PID) / "cgroup").write_bytes(line)
    scope = root.joinpath(*parts)
    scope.mkdir(parents=True)
    for name, data in {**FILES, **(files or {})}.items():
        if name not in drop:
            (scope / name).write_bytes(data)
    return proc, root, scope


def sampler(tmp_path, **kw):
    proc, root, scope = fake_host(tmp_path, **kw)
    return probes.CgroupSampler(proc_root=proc, cgroup_root=root), scope


def test_sample_cap_covers_every_transport_sample_point():
    worst = 1 + len(tr.STAGE_OPS) + tr.MAX_EXECS + 1 + 1  # start, stages, execs, before_kill, before_close
    assert worst <= probes.MAX_SAMPLES == 32


@pytest.mark.parametrize("data,ok", [
    (b"0\n", True), (b"9223372036854775807\n", True), (b"9223372036854775808\n", False),
    (b"max\n", False), (b"-1\n", False), (b"01\n", False), (b"12", False), (b"1\n2\n", False),
    (b" 1\n", False), (b"", False), (b"\xd9\xa1\n", False),
])
def test_single_value_is_a_bounded_decimal(data, ok):
    if ok:
        assert probes.parse_single(data) == int(data)
    else:
        with pytest.raises(probes.ProbeError):
            probes.parse_single(data)


def test_keyed_allows_kernel_extras_but_refuses_duplicates_and_missing():
    assert probes.parse_keyed(FILES["memory.stat"], probes.MEMORY_STAT_REQUIRED)["kernel"] == 100
    with pytest.raises(probes.ProbeError, match="duplicate"):
        probes.parse_keyed(b"anon 1\nfile 2\nshmem 3\nanon 4\n", probes.MEMORY_STAT_REQUIRED)
    with pytest.raises(probes.ProbeError, match="missing"):
        probes.parse_keyed(b"anon 1\nfile 2\n", probes.MEMORY_STAT_REQUIRED)
    for bad in (b"anon 1\nfile  2\nshmem 3\n", b"Anon 1\nfile 2\nshmem 3\n", b"anon 1 2\nfile 2\nshmem 3\n",
                b"anon 1\nfile 2\nshmem 3", b"anon 1\n\nfile 2\nshmem 3\n", b"anon x\nfile 2\nshmem 3\n"):
        with pytest.raises(probes.ProbeError):
            probes.parse_keyed(bad, probes.MEMORY_STAT_REQUIRED)
    too_many = b"".join(b"k%d 1\n" % i for i in range(probes.MAX_LINES + 1))
    with pytest.raises(probes.ProbeError):
        probes.parse_keyed(too_many)


def test_complete_sample_uses_kernel_peaks(tmp_path):
    s, _ = sampler(tmp_path)
    s.attach(CID, PID)
    s.sample("start")
    s.sample("before_close")
    s.release()
    result = s.result()
    probes.validate_result(result)
    assert result["status"] == "complete" and result["reason"] is None
    assert result["memory_peak_bytes"] == 104857600
    assert (result["pids_peak"], result["pids_peak_source"]) == (19, "kernel")
    assert result["shmem_max_sampled_bytes"] == 4096 and result["anon_max_sampled_bytes"] == 50000
    assert (result["memory_max_events"], result["oom_kill_events"]) == (2, 0)
    assert (result["cpu_usage_usec"], result["cpu_nr_throttled"], result["cpu_throttled_usec"]) == (123456, 3, 777)
    assert result["captured_before_stop"] is True and result["samples"] == 2


def test_missing_pids_peak_is_labelled_sampled_current(tmp_path):
    s, scope = sampler(tmp_path, drop=("pids.peak",))
    s.attach(CID, PID)
    s.sample("start")
    (scope / "pids.current").write_bytes(b"11\n")
    s.sample("before_kill")
    result = s.result()
    probes.validate_result(result)
    assert result["status"] == "complete"
    assert (result["pids_peak"], result["pids_peak_source"]) == (11, "sampled_current")


def test_memory_peak_is_required(tmp_path):
    s, _ = sampler(tmp_path, drop=("memory.peak",))
    s.attach(CID, PID)
    s.sample("before_close")
    result = s.result()
    probes.validate_result(result)
    assert result["status"] == "unavailable" and result["memory_peak_bytes"] is None
    assert result["failed_samples"] == 1 and result["samples"] == 0


def test_cgroupfs_driver_path_is_accepted(tmp_path):
    s, _ = sampler(tmp_path, parts=("docker", CID))
    s.attach(CID, PID)
    s.sample("before_close")
    assert s.result()["status"] == "complete"


@pytest.mark.parametrize("line,reason", [
    (f"0::/system.slice/docker-{CID}.scope/../evil\n".encode(), "path_unsafe"),
    (b"0::/system.slice/./x\n", "path_unsafe"),
    (b"0::/system.slice//x\n", "path_unsafe"),
    (f"0::/system.slice/docker-{CID[:12]}.scope\n".encode(), "not_container_scope"),
    (f"0::/system.slice/docker-{'d' * 64}.scope\n".encode(), "not_container_scope"),
    (f"0::/x/docker-{CID}.scope.extra\n".encode(), "not_container_scope"),
    (f"12:memory:/docker/{CID}\n0::/docker/{CID}\n".encode(), "not_cgroup_v2"),
    (f"1:name=systemd:/docker/{CID}\n".encode(), "not_cgroup_v2"),
    (b"0::/\n", "path_unsafe"),
    (b"0::/" + b"a" * 5000 + b"\n", "proc_unreadable"),
    (b"0::/\xff\n", "not_cgroup_v2"),
])
def test_unsafe_or_foreign_cgroup_is_refused(tmp_path, line, reason):
    s, _ = sampler(tmp_path, cgroup_line=line)
    s.attach(CID, PID)
    s.sample("before_close")
    result = s.result()
    probes.validate_result(result)
    assert (result["status"], result["reason"]) == ("unavailable", reason)
    assert all(result[key] is None for key in ("memory_peak_bytes", "pids_peak", "cpu_usage_usec"))


def test_symlinked_cgroup_directory_is_refused(tmp_path):
    proc, root, scope = fake_host(tmp_path, parts=("real", f"docker-{CID}.scope"))
    (root / "system.slice").symlink_to(root / "real")
    (proc / str(PID) / "cgroup").write_bytes(f"0::/system.slice/docker-{CID}.scope\n".encode())
    s = probes.CgroupSampler(proc_root=proc, cgroup_root=root)
    s.attach(CID, PID)
    assert s.result()["reason"] == "cgroup_missing"


def test_symlinked_kernel_file_is_a_failed_sample(tmp_path):
    s, scope = sampler(tmp_path)
    (scope / "memory.peak").unlink()
    (scope / "memory.peak").symlink_to(tmp_path / "proc" / str(PID) / "cgroup")
    s.attach(CID, PID)
    s.sample("before_close")
    assert s.result()["status"] == "unavailable" and s.failed == 1


@pytest.mark.parametrize("pid,cid", [(0, CID), (-1, CID), (True, CID), ("4242", CID), (None, CID),
                                     (probes.MAX_PID + 1, CID), (PID, CID[:12]), (PID, CID.upper())])
def test_bad_pid_or_container_id_is_refused(tmp_path, pid, cid):
    s, _ = sampler(tmp_path)
    s.attach(cid, pid)
    assert s.result()["status"] == "unavailable"


def test_oversized_and_out_of_range_files_fail_the_sample(tmp_path):
    s, scope = sampler(tmp_path, files={"memory.stat": b"anon 1\nfile 2\nshmem 3\n" + b"x" * 5000})
    s.attach(CID, PID)
    s.sample("start")
    (scope / "memory.stat").write_bytes(FILES["memory.stat"])
    (scope / "memory.peak").write_bytes(b"%d\n" % (probes.MAX_BYTES + 1))
    s.sample("stage_env")
    (scope / "memory.peak").write_bytes(FILES["memory.peak"])
    s.sample("before_close")
    result = s.result()
    probes.validate_result(result)
    assert (result["status"], result["reason"], result["failed_samples"], result["samples"]) == (
        "partial", "sample_failed", 2, 1)


def test_scope_gone_before_final_sample_is_partial(tmp_path):
    s, scope = sampler(tmp_path)
    s.attach(CID, PID)
    s.sample("start")
    for child in scope.iterdir():
        child.unlink()
    s.sample("before_close")
    result = s.result()
    assert (result["status"], result["captured_before_stop"]) == ("partial", False)
    s2, _ = sampler(tmp_path / "again")
    s2.attach(CID, PID)
    s2.sample("start")
    assert s2.result()["reason"] == "no_final_sample"


def test_sample_cap_is_enforced(tmp_path):
    s, _ = sampler(tmp_path)
    s.attach(CID, PID)
    for _ in range(probes.MAX_SAMPLES + 3):
        s.sample("diff")
    s.sample("before_close")
    result = s.result()
    probes.validate_result(result)
    assert (result["samples"], result["status"], result["reason"]) == (probes.MAX_SAMPLES, "partial", "sample_cap")


def test_unattached_sampler_is_unavailable_and_never_zero():
    result = probes.CgroupSampler().result()
    probes.validate_result(result)
    assert result["status"] == "unavailable" and result["reason"] == "not_attached"
    assert all(result[key] is None for key in probes._BOUNDS)


def _complete(tmp_path):
    s, _ = sampler(tmp_path)
    s.attach(CID, PID)
    s.sample("before_close")
    return s.result()


@pytest.mark.parametrize("change", [
    lambda r: r.pop("oom_events"),
    lambda r: r.update(extra=1),
    lambda r: r.update(status="done"),
    lambda r: r.update(memory_peak_bytes=-1),
    lambda r: r.update(memory_peak_bytes=probes.MAX_BYTES + 1),
    lambda r: r.update(memory_peak_bytes=1.5),
    lambda r: r.update(memory_peak_bytes=True),
    lambda r: r.update(memory_peak_bytes=None),
    lambda r: r.update(pids_peak_source="guess"),
    lambda r: r.update(captured_before_stop=False),
    lambda r: r.update(failed_samples=1),
    lambda r: r.update(reason="sample_cap"),
    lambda r: r.update(samples=probes.MAX_SAMPLES + 1),
    lambda r: r.update(status="unavailable", reason="not_attached"),  # numbers present
    lambda r: r.update(status="partial", reason=None),
])
def test_result_validator_is_strict(tmp_path, change):
    result = _complete(tmp_path)
    probes.validate_result(result)
    change(result)
    with pytest.raises(probes.ProbeError):
        probes.validate_result(result)


def _usage(self_rss, child_rss):
    def usage(who):
        return SimpleNamespace(ru_maxrss=self_rss if who == probes.resource.RUSAGE_SELF else child_rss)
    return usage


def test_rss_units_are_platform_specific():
    linux = probes.max_rss(platform="linux", usage=_usage(1000, 3000))
    assert linux == {"reported_unit": "kibibytes", "self_bytes": 1024000, "largest_child_bytes": 3072000}
    mac = probes.max_rss(platform="darwin", usage=_usage(1000, 3000))
    assert mac == {"reported_unit": "bytes", "self_bytes": 1000, "largest_child_bytes": 3000}
    assert probes.max_rss(platform="win32", usage=_usage(1, 1))["self_bytes"] is None
    assert probes.max_rss(platform="linux", usage=_usage(-1, 1))["self_bytes"] is None


def test_controller_reports_service_peak_beside_rss(tmp_path):
    proc, root = tmp_path / "proc", tmp_path / "cgroup"
    (proc / "self").mkdir(parents=True)
    (proc / "self" / "cgroup").write_bytes(b"0::/system.slice/gymhub-swe-execute-1-1.service\n")
    service = root / "system.slice" / "gymhub-swe-execute-1-1.service"
    service.mkdir(parents=True)
    (service / "memory.peak").write_bytes(b"300000000\n")
    value = probes.controller(platform="linux", proc_root=proc, cgroup_root=root, usage=_usage(100000, 200000))
    probes.validate_controller(value)
    assert value == {"platform": "linux", "service_memory_peak_bytes": 300000000, "service_peak_source": "kernel",
                     "rss_reported_unit": "kibibytes", "rss_self_bytes": 102400000,
                     "rss_largest_child_bytes": 204800000}
    (service / "memory.peak").write_bytes(b"max\n")
    missing = probes.controller(platform="linux", proc_root=proc, cgroup_root=root, usage=_usage(1, 1))
    probes.validate_controller(missing)
    assert (missing["service_peak_source"], missing["service_memory_peak_bytes"]) == ("unavailable", None)
    mac = probes.controller(platform="darwin", usage=_usage(5, 6))
    probes.validate_controller(mac)
    assert mac["service_peak_source"] == "unavailable" and mac["rss_reported_unit"] == "bytes"


@pytest.mark.parametrize("change", [
    lambda v: v.update(rss_reported_unit="bytes"),            # Linux reports KiB
    lambda v: v.update(service_peak_source="kernel", service_memory_peak_bytes=None),
    lambda v: v.update(service_memory_peak_bytes=0),           # a number without a kernel source
    lambda v: v.update(rss_self_bytes=None),                   # half missing
    lambda v: v.update(platform="windows"),
    lambda v: v.pop("rss_self_bytes"),
])
def test_controller_validator_is_strict(change):
    value = {"platform": "linux", "service_memory_peak_bytes": None, "service_peak_source": "unavailable",
             "rss_reported_unit": "kibibytes", "rss_self_bytes": 1024, "rss_largest_child_bytes": 2048}
    probes.validate_controller(value)
    change(value)
    with pytest.raises(probes.ProbeError):
        probes.validate_controller(value)


@pytest.mark.parametrize("bad", ["malformed", "out_of_range", "oversized", "symlink", "directory"])
def test_a_present_but_bad_pids_peak_fails_the_sample_instead_of_falling_back(tmp_path, bad):
    s, scope = sampler(tmp_path)
    target = scope / "pids.peak"
    if bad == "malformed":
        target.write_bytes(b"malformed\n")
    elif bad == "out_of_range":
        target.write_bytes(b"%d\n" % (probes.MAX_PID + 1))
    elif bad == "oversized":
        target.write_bytes(b"1" * (probes.MAX_FILE + 1))
    elif bad == "symlink":
        target.unlink()
        target.symlink_to(scope / "pids.current")  # even a link to a valid file
    else:
        target.unlink()
        target.mkdir()
    s.attach(CID, PID)
    s.sample("before_close")
    result = s.result()
    probes.validate_result(result)
    assert (result["status"], result["reason"], result["failed_samples"]) == ("unavailable", "sample_failed", 1)
    assert result["pids_peak"] is None and result["pids_peak_source"] is None
    # with one good sample beside it, the run is partial, never complete
    target.unlink() if not target.is_dir() else target.rmdir()
    target.write_bytes(b"19\n")
    s.sample("before_kill")
    result = s.result()
    assert (result["status"], result["reason"]) == ("partial", "sample_failed")


def test_only_a_genuinely_absent_pids_peak_falls_back(tmp_path):
    s, _ = sampler(tmp_path, drop=("pids.peak",))
    s.attach(CID, PID)
    s.sample("before_close")
    result = s.result()
    assert (result["status"], result["failed_samples"], result["pids_peak_source"]) == ("complete", 0, "sampled_current")


def test_a_skipped_sample_does_no_io_and_is_never_complete(tmp_path, monkeypatch):
    s, _ = sampler(tmp_path)
    s.attach(CID, PID)
    s.sample("start")
    reads = []
    monkeypatch.setattr(probes, "read_sample", lambda fd: reads.append(fd))
    s.skip("before_close")
    assert reads == []
    result = s.result()
    probes.validate_result(result)
    assert (result["status"], result["reason"], result["skipped_samples"]) == ("partial", "deadline", 1)
    assert result["captured_before_stop"] is False
    unattached = probes.CgroupSampler(proc_root=tmp_path / "none", cgroup_root=tmp_path / "none")
    unattached.skip()
    unattached.skip("start")
    result = unattached.result()
    probes.validate_result(result)
    assert (result["status"], result["reason"], result["skipped_samples"]) == ("unavailable", "deadline", 0)


@pytest.mark.parametrize("change", [
    lambda r: r.update(skipped_samples=1),                            # complete with a skipped sample
    lambda r: r.update(skipped_samples=probes.MAX_SAMPLES),           # over the cap in total
    lambda r: r.update(skipped_samples=None),
    lambda r: r.pop("skipped_samples"),
])
def test_skipped_counts_are_validated(tmp_path, change):
    result = _complete(tmp_path)
    change(result)
    with pytest.raises(probes.ProbeError):
        probes.validate_result(result)


def test_dotted_kernel_keys_are_allowed_but_duplicates_are_refused():
    assert probes.parse_keyed(FILES["cpu.stat"], probes.CPU_STAT_REQUIRED)["core_sched.force_idle_usec"] == 0
    with pytest.raises(probes.ProbeError, match="duplicate"):
        probes.parse_keyed(FILES["cpu.stat"] + b"core_sched.force_idle_usec 1\n", probes.CPU_STAT_REQUIRED)


@pytest.mark.parametrize("change", [{"samples": 1}, {"captured_before_stop": True}])
def test_unavailable_cannot_claim_successful_samples(change):
    value = probes.CgroupSampler().result()
    value.update(change)
    with pytest.raises(probes.ProbeError, match="schema"):
        probes.validate_result(value)
