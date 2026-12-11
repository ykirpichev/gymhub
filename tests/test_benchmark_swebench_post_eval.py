"""The post-evaluation observation helper, on invented inputs only.

PROGRAM runs here in a subprocess against invented fixture trees, rendered with test-only roots and
a test-only PYTHONPATH. No benchmark package, task source or candidate is ever imported or run."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from gymhub.envtasks.benchmarks import swebench_post_eval as post

CAPS = {"env": 1536, "testbed": 256, "tmp": 512}
OBSERVED = [k for k in post.KEYS if k not in ("schema", "scope", "sample", "status", "reason", "changed_files")]


def oid(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def other(data: bytes) -> str:
    return oid(data + b"#")


class Fixture:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.testbed = self.root / "testbed"
        self.site = self.root / "site"
        self.mounts = {"env": self.root / "env", "testbed": self.testbed, "tmp": self.root / "tmp"}
        for path in (self.testbed, self.site, self.mounts["env"], self.mounts["tmp"]):
            path.mkdir(parents=True, exist_ok=True)
        self.marker = self.root / "executed"

    def write(self, path: Path, data: bytes = b"x = 1\n") -> bytes:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return data

    def package(self, where: Path, name: str = "sympy") -> Path:
        """A package whose __init__ records execution, so find_spec's not importing it is checked."""
        package = where / name
        self.write(package / "__init__.py", f"open({str(self.marker)!r}, 'w').close()\n".encode())
        return package

    def run(self, entries, *, path_entry: Path | None = None, package: str = "sympy", mounts=None,
            extra_path_entries=()) -> bytes:
        program = post.render_program(testbed=str(self.testbed), package=package,
                                      mounts={k: str(v) for k, v in (mounts or self.mounts).items()})
        request = post.encode_request(entries)
        env = {"PATH": os.defpath, "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONPATH": os.pathsep.join(str(p) for p in (path_entry or self.testbed, *extra_path_entries))}
        proc = subprocess.run([sys.executable, "-s", "-c", program], input=request.payload, capture_output=True,
                              env=env, cwd=self.root, timeout=60)
        assert proc.returncode == 0
        assert len(proc.stdout) <= post.MAX_OUTPUT_BYTES
        return proc.stdout

    def observe(self, entries, **kwargs) -> tuple[dict, bytes]:
        raw = self.run(entries, **kwargs)
        result = post.parse_output(raw, post.encode_request(entries), CAPS)
        post.validate_published(result, CAPS)
        assert not self.marker.exists(), "find_spec must not execute the package"
        return result, raw


def at_caps(result: dict) -> dict:
    """The same observation with every mount exactly at its cap (consistent sizes, not just booleans)."""
    value = dict(result)
    for name in post.MOUNT_NAMES:
        value.update({f"tmpfs_{name}_size_bytes": CAPS[name] * post.MIB, f"tmpfs_{name}_used_bytes": 0,
                      f"tmpfs_{name}_size_matches_profile": True})
    return value


def assert_private(result: dict, raw: bytes, secrets) -> None:
    text = json.dumps(result) + raw.decode("ascii")
    for secret in secrets:
        assert secret not in text
    for key, value in result.items():
        assert value is None or type(value) in (bool, int) or value in (
            post.SCHEMA, post.SCOPE, post.SAMPLE, *post.STATUSES, *post.ORIGINS, *post.OUTSIDE_STATES,
            *post.PARTIAL_REASONS, *post.UNAVAILABLE_REASONS, *post.SKIPPED_REASONS), key


# --- request ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("count", [0, 1, 100])
def test_request_accepts_up_to_the_admission_cap(count):
    entries = [(f"sympy/m{i}.py", oid(b"%d" % i)) for i in range(count)]
    request = post.encode_request(entries)
    assert request.count == count
    assert request.payload.startswith(post.REQUEST_MAGIC + b" %d\n" % count)
    assert len(request.payload) <= post.MAX_REQUEST_BYTES


def test_request_refuses_101_paths_and_bounds_long_paths():
    with pytest.raises(post.PostEvalError):
        post.encode_request([(f"a/m{i}.py", oid(b"")) for i in range(101)])
    longest = [(f"{i:03d}" + "a" * 4092, oid(b"")) for i in range(100)]
    assert len(post.encode_request(longest).payload) <= post.MAX_REQUEST_BYTES
    with pytest.raises(post.PostEvalError):
        post.encode_request([("a" * 4096, oid(b""))])


@pytest.mark.parametrize("entry", [
    ("/abs.py", "0" * 40), ("../up.py", "0" * 40), ("a//b.py", "0" * 40), ("a/./b.py", "0" * 40),
    (".git/config", "0" * 40), ("a/.GIT/x", "0" * 40), ("tab\tname", "0" * 40), ("new\nline", "0" * 40),
    (" lead.py", "0" * 40), ("", "0" * 40), ("a.py", "0" * 39), ("a.py", "A" * 40), ("a.py", "g" * 40),
    ["a.py", "0" * 40], ("a.py",), (b"a.py", "0" * 40), ("a.py", None)])
def test_request_refuses_malformed_entries(entry):
    with pytest.raises(post.PostEvalError):
        post.encode_request([entry])


def test_request_refuses_duplicate_paths():
    with pytest.raises(post.PostEvalError):
        post.encode_request([("a.py", oid(b"1")), ("a.py", oid(b"2"))])


# --- the program on invented fixtures ----------------------------------------------------------------------

def test_starter_request_with_no_paths(tmp_path):
    fx = Fixture(tmp_path)
    fx.package(fx.testbed)
    result, raw = fx.observe([])
    assert result["status"] == "complete" and result["reason"] is None
    assert result["changed_files"] == 0 and result["origin"] == "testbed" and result["spec_found"] is True
    assert [result[k] for k in post.TESTBED_COUNTS] == [0, 0, 0, 0]
    assert result["outside_copy"] == "not_applicable" and all(result[k] is None for k in post.OUTSIDE_COUNTS)
    for name in post.MOUNT_NAMES:
        assert type(result[f"tmpfs_{name}_size_bytes"]) is int
        assert 0 <= result[f"tmpfs_{name}_used_bytes"] <= result[f"tmpfs_{name}_size_bytes"]


def test_testbed_files_match_mismatch_missing_and_refused(tmp_path):
    fx = Fixture(tmp_path)
    pkg = fx.package(fx.testbed)
    good = fx.write(pkg / "good.py", b"print('fixture')\n" * 100)
    bad = fx.write(pkg / "bad.py", b"old\n")
    empty = fx.write(fx.testbed / "doc" / "empty.txt", b"")
    (pkg / "dir.py").mkdir()
    os.mkfifo(pkg / "fifo.py")
    fx.write(fx.root / "outside.py", b"same\n")
    (pkg / "link.py").symlink_to(fx.root / "outside.py")
    fx.write(fx.root / "real" / "inner.py", b"same\n")
    (pkg / "linkdir").symlink_to(fx.root / "real")
    fx.write(pkg / "notdir.py", b"file\n")
    entries = [("sympy/good.py", oid(good)), ("sympy/bad.py", oid(b"new\n")), ("doc/empty.txt", oid(empty)),
               ("sympy/gone.py", oid(b"")), ("sympy/dir.py", oid(b"")), ("sympy/fifo.py", oid(b"")),
               ("sympy/link.py", oid(b"same\n")), ("sympy/linkdir/inner.py", oid(b"same\n")),
               ("sympy/notdir.py/x.py", oid(b"")), ("nowhere/x.py", oid(b""))]
    result, raw = fx.observe(entries)
    assert bad == b"old\n"
    assert (result["testbed_matches"], result["testbed_mismatches"], result["testbed_missing"],
            result["testbed_refused"]) == (2, 1, 2, 5)
    assert result["status"] == "complete" and not post.compatible(result, CAPS)
    assert_private(result, raw, [p for p, _ in entries] + [o for _, o in entries] + [str(fx.root), "fixture"])


def test_all_matching_testbed_files_are_compatible(tmp_path):
    fx = Fixture(tmp_path)
    pkg = fx.package(fx.testbed)
    entries = [(f"sympy/m{i}.py", oid(fx.write(pkg / f"m{i}.py", b"v = %d\n" % i))) for i in range(100)]
    result, raw = fx.observe(entries)
    assert result["changed_files"] == 100 and result["testbed_matches"] == 100
    assert result["status"] == "complete" and result["origin"] == "testbed"
    # The fixture mounts are not the profile's tmpfs sizes, so the count-derived verdict stays False.
    assert not post.compatible(result, CAPS)
    claimed = dict(result, **{f"tmpfs_{m}_size_matches_profile": True for m in post.MOUNT_NAMES})
    with pytest.raises(post.PostEvalError):
        post.compatible(claimed, CAPS)
    assert post.compatible(at_caps(result), CAPS)
    assert_private(result, raw, [p for p, _ in entries] + [o for _, o in entries])


def test_file_over_the_source_cap_is_refused(tmp_path, monkeypatch):
    fx = Fixture(tmp_path)
    pkg = fx.package(fx.testbed)
    data = fx.write(pkg / "big.py", b"a" * 2048)
    monkeypatch.setattr(post, "MAX_FILE_BYTES", 1024)
    result, _ = fx.observe([("sympy/big.py", oid(data))])
    assert result["testbed_refused"] == 1 and result["testbed_matches"] == 0


def test_outside_package_maps_admitted_sympy_paths_once(tmp_path):
    fx = Fixture(tmp_path)
    fx.package(fx.testbed)
    outside = fx.package(fx.site)
    a = fx.write(fx.testbed / "sympy" / "a.py", b"a = 1\n")
    fx.write(outside / "a.py", a)
    fx.write(outside / "sympy" / "a.py", b"doubled name must not be read\n")
    fx.write(fx.testbed / "sympy" / "core" / "b.py", b"b = 2\n")
    fx.write(outside / "core" / "b.py", b"b = 1\n")
    readme = fx.write(fx.testbed / "README.rst", b"readme\n")
    entries = [("sympy/a.py", oid(a)), ("sympy/core/b.py", oid(b"b = 2\n")), ("sympy/c.py", oid(b"")),
               ("README.rst", oid(readme))]
    result, raw = fx.observe(entries, path_entry=fx.site)
    assert result["origin"] == "outside_testbed" and result["outside_copy"] == "mapped"
    assert [result[k] for k in post.TESTBED_COUNTS] == [3, 0, 1, 0]
    assert [result[k] for k in post.OUTSIDE_COUNTS] == [1, 1, 1, 0, 1]
    assert result["status"] == "partial" and result["reason"] == "outside_unmapped"
    assert not post.compatible(result, CAPS)
    assert_private(result, raw, [p for p, _ in entries] + [o for _, o in entries] + [str(fx.site)])


def test_outside_package_all_matching(tmp_path):
    fx = Fixture(tmp_path)
    fx.package(fx.testbed)
    outside = fx.package(fx.site)
    a = fx.write(fx.testbed / "sympy" / "a.py", b"a = 1\n")
    fx.write(outside / "a.py", a)
    result, _ = fx.observe([("sympy/a.py", oid(a))], path_entry=fx.site)
    assert result["status"] == "complete" and result["outside_matches"] == 1 and result["outside_unmapped"] == 0
    sized = at_caps(result)
    assert post.compatible(sized, CAPS)
    assert not post.compatible(dict(sized, outside_matches=0, outside_mismatches=1), CAPS)


def test_outside_package_behind_a_symlink_is_refused_not_followed(tmp_path):
    fx = Fixture(tmp_path)
    real = fx.root / "real-site"
    fx.package(real)
    a = fx.write(real / "sympy" / "a.py", b"a = 1\n")
    fx.write(fx.testbed / "sympy" / "a.py", a)
    (fx.root / "linked-site").symlink_to(real)
    result, _ = fx.observe([("sympy/a.py", oid(a))], path_entry=fx.root / "linked-site")
    assert result["origin"] == "outside_testbed"
    assert result["outside_refused"] == 1 and result["outside_matches"] == 0


def test_testbed_prefix_is_compared_by_components(tmp_path):
    fx = Fixture(tmp_path)
    lookalike = fx.root / "testbed2"
    fx.package(lookalike)
    result, _ = fx.observe([], path_entry=lookalike)
    assert result["origin"] == "outside_testbed"


@pytest.mark.parametrize("layout", ["namespace", "module", "nested", "absent"])
def test_unsupported_layouts_are_reported_not_guessed(tmp_path, layout):
    fx = Fixture(tmp_path)
    data = fx.write(fx.testbed / "sympy" / "a.py", b"a = 1\n")
    entry = fx.testbed
    package = "sympy"
    if layout == "namespace":
        # A namespace portion does not shadow a later regular package. Full CI installs real SymPy
        # through torch, so use an invented name for the namespace-only classification fixture.
        package = "gymhub_post_eval_namespace_fixture"
        (fx.testbed / package).mkdir()
    elif layout == "module":
        entry = fx.site
        fx.write(fx.site / "sympy.py", f"open({str(fx.marker)!r}, 'w').close()\n".encode())
    elif layout == "nested":
        entry = fx.testbed / "lib"
        fx.package(entry)
    elif layout == "absent":
        package = "gymhub_post_eval_absent_fixture"
    result, raw = fx.observe([("sympy/a.py", oid(data))], path_entry=entry, package=package)
    expected = {"namespace": ("unsupported", True, "origin_unsupported"),
                "module": ("unsupported", True, "origin_unsupported"),
                "nested": ("testbed_other", True, "origin_unsupported"),
                "absent": ("none", False, "spec_not_found")}[layout]
    assert (result["origin"], result["spec_found"], result["reason"]) == expected
    assert result["status"] == "partial" and result["outside_copy"] == "unmappable"
    assert all(result[k] is None for k in post.OUTSIDE_COUNTS)
    # The /testbed counts stay accurate even when resolution is unsupported.
    assert result["testbed_matches"] == 1
    assert not post.compatible(result, CAPS)


def test_missing_mount_is_null_not_zero(tmp_path):
    fx = Fixture(tmp_path)
    fx.package(fx.testbed)
    mounts = dict(fx.mounts, tmp=fx.root / "no-such-mount")
    result, _ = fx.observe([], mounts=mounts)
    assert result["tmpfs_tmp_size_bytes"] is None and result["tmpfs_tmp_used_bytes"] is None
    assert result["tmpfs_tmp_size_matches_profile"] is None
    assert type(result["tmpfs_env_size_bytes"]) is int
    assert result["status"] == "partial" and result["reason"] == "tmpfs_unavailable"


def test_program_rejects_a_bad_request_without_detail(tmp_path):
    fx = Fixture(tmp_path)
    request = post.encode_request([("a.py", oid(b""))])
    program = post.render_program(testbed=str(fx.testbed), mounts={k: str(v) for k, v in fx.mounts.items()})
    for payload in (b"", b"junk\n", request.payload.replace(b" 1\n", b" 2\n"), request.payload[:-1],
                    b"x" * (post.MAX_REQUEST_BYTES + 2)):
        proc = subprocess.run([sys.executable, "-s", "-c", program], input=payload, capture_output=True,
                              env={"PATH": os.defpath, "PYTHONNOUSERSITE": "1"}, cwd=fx.root, timeout=60)
        assert proc.stdout == f"{post.OUTPUT_MAGIC} ERROR request\n".encode()
        result = post.parse_output(proc.stdout, request, CAPS)
        assert result["status"] == "unavailable" and result["reason"] == "request_rejected"


# --- the strict parser --------------------------------------------------------------------------------------

def line(state="found", origin="testbed", n=1, testbed=(1, 0, 0, 0), outside=None, mounts=None) -> bytes:
    if outside is None:
        outside = ["not_applicable"] + ["-"] * 5
    if mounts is None:
        mounts = []
        for name in post.MOUNT_NAMES:
            mounts += [CAPS[name] * 256, CAPS[name] * 256 - 10, 4096]
    fields = [post.OUTPUT_MAGIC, state, origin, n, *testbed, *outside, *mounts]
    return (" ".join(str(f) for f in fields) + "\n").encode()


REQ1 = post.encode_request([("sympy/a.py", oid(b"a"))])


def test_parser_accepts_the_fixed_line():
    result = post.parse_output(line(), REQ1, CAPS)
    assert result["status"] == "complete" and post.compatible(result, CAPS)
    assert result["tmpfs_testbed_size_bytes"] == 256 * 1024 * 1024
    assert result["tmpfs_testbed_used_bytes"] == 10 * 4096
    assert result["sample"] == "post_eval" and result["scope"] == "ci_controlled_post_eval_compatibility"


@pytest.mark.parametrize("raw", [
    b"", None, "text", b"x" * (post.MAX_OUTPUT_BYTES + 1),
    line()[:-1], line() + line(), b"noise\n" + line(), line().replace(b" ", b"  ", 1), line().replace(b"\n", b"\r\n"),
    line().replace(b"\n", b" \n"), line().replace(b"\n", b" 7\n"), line()[:-3] + b"\n",
    line().replace(post.OUTPUT_MAGIC.encode(), b"GYMHUB-POST-EVAL/2"),
    "{}\n".encode(), json.dumps({"status": "complete"}).encode() + b"\n",
    f"{post.OUTPUT_MAGIC} ERROR /testbed/sympy/a.py\n".encode(),
    line(state="True"), line(origin="/testbed"), line(origin="elsewhere"),
    line(n=2), line(n="01"), line(n="-1"), line(n="True"), line(testbed=(2, 0, 0, 0)), line(testbed=(0, 0, 0, 0)),
    line(testbed=(1, 0, 0, "x")), line(testbed=(1.0, 0, 0, 0)), line(testbed=("1e0", 0, 0, 0)),
    line(state="not_found"), line(origin="none"), line(state="error"),
    line(outside=["mapped", 1, 0, 0, 0, 0]),
    line(origin="outside_testbed"), line(origin="outside_testbed", outside=["mapped", 1, 0, 0, 0, 1]),
    line(origin="outside_testbed", outside=["mapped", 1, 0, 0, 0, "-"]),
    line(origin="unsupported", outside=["not_applicable"] + ["-"] * 5),
    line(origin="unsupported", outside=["unmappable", 0, 0, 0, 0, 0]),
    line(mounts=[1, 2, 4096] * 3), line(mounts=["-", 0, 4096] + [100, 0, 4096] * 2),
    line(mounts=[100, 0, 3000] * 3), line(mounts=[100, 0, 256] * 3), line(mounts=[100, 0, 2 * 1024 * 1024] * 3),
    line(mounts=[1 << 40, 0, 4096] * 3), line(mounts=[-1, 0, 4096] * 3),
    line(mounts=[10 ** 20, 0, 4096] * 3),
])
def test_parser_refuses_anything_outside_the_fixed_line(raw):
    result = post.parse_output(raw, REQ1, CAPS)
    assert result["status"] == "unavailable"
    assert result["reason"] in ("no_output", "oversized", "malformed")
    assert result["changed_files"] == 1
    assert all(result[k] is None for k in OBSERVED)
    assert not post.compatible(result, CAPS)


def test_parser_maps_program_errors_to_fixed_reasons():
    for token, reason in (("request", "request_rejected"), ("internal", "program_error")):
        result = post.parse_output(f"{post.OUTPUT_MAGIC} ERROR {token}\n".encode(), REQ1, CAPS)
        assert (result["status"], result["reason"]) == ("unavailable", reason)


def test_parser_needs_request_and_reviewed_caps():
    with pytest.raises(post.PostEvalError):
        post.parse_output(line(), None, CAPS)
    for caps in ({"env": 1536, "testbed": 256}, {**CAPS, "tmp": True}, {**CAPS, "tmp": 0}, {**CAPS, "x": 1}):
        with pytest.raises(post.PostEvalError):
            post.parse_output(line(), REQ1, caps)


def test_caps_come_from_the_transport_profile_values():
    class Profile:
        env_tmpfs_mib, testbed_tmpfs_mib, tmp_tmpfs_mib = 1536, 256, 512
    assert post.caps_from_profile(Profile()) == CAPS


def test_spec_states_parse_with_null_semantics():
    error = post.parse_output(line(state="error", origin="error", outside=["unmappable"] + ["-"] * 5), REQ1, CAPS)
    assert error["spec_found"] is None and error["origin"] is None and error["reason"] == "spec_error"
    absent = post.parse_output(line(state="not_found", origin="none", outside=["unmappable"] + ["-"] * 5), REQ1, CAPS)
    assert absent["spec_found"] is False and absent["origin"] == "none" and absent["reason"] == "spec_not_found"
    assert absent["testbed_matches"] == 1 and absent["outside_matches"] is None


# --- tmpfs samples --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("frsize", [4096, 16384, 65536])
def test_tmpfs_size_matches_cap_with_page_rounding(frsize):
    mounts = []
    for name in post.MOUNT_NAMES:
        blocks = CAPS[name] * 1024 * 1024 // frsize
        mounts += [blocks, blocks - 3, frsize]
    result = post.parse_output(line(mounts=mounts), REQ1, CAPS)
    for name in post.MOUNT_NAMES:
        assert result[f"tmpfs_{name}_size_bytes"] == CAPS[name] * 1024 * 1024
        assert result[f"tmpfs_{name}_used_bytes"] == 3 * frsize
        assert result[f"tmpfs_{name}_size_matches_profile"] is True


def test_tmpfs_rounding_and_mismatch():
    # tmpfs rounds size= up to whole pages; whole-MiB caps are already page multiples for 4-64 KiB pages,
    # so the reported size must equal the cap exactly: one page more or less is a mismatch.
    one = {"env": 1, "testbed": 1, "tmp": 1}
    exact = post.parse_output(line(mounts=[16, 16, 65536] * 3), REQ1, one)
    assert exact["tmpfs_env_size_matches_profile"] is True and exact["tmpfs_env_used_bytes"] == 0
    over = post.parse_output(line(mounts=[17, 17, 65536] * 3), REQ1, one)
    assert over["tmpfs_env_size_matches_profile"] is False
    smaller = post.parse_output(line(mounts=[1536 * 256 - 1, 0, 4096, 256 * 256, 0, 4096, 512 * 256, 0, 4096]),
                                REQ1, CAPS)
    assert smaller["tmpfs_env_size_matches_profile"] is False and smaller["tmpfs_testbed_size_matches_profile"] is True
    assert smaller["tmpfs_env_used_bytes"] == smaller["tmpfs_env_size_bytes"]
    assert smaller["status"] == "complete" and not post.compatible(smaller, CAPS)


def test_unsampled_mounts_are_null_and_partial():
    result = post.parse_output(line(mounts=["-"] * 9), REQ1, CAPS)
    assert result["status"] == "partial" and result["reason"] == "tmpfs_unavailable"
    assert all(result[f"tmpfs_{m}_{f}"] is None for m in post.MOUNT_NAMES
               for f in ("size_bytes", "used_bytes", "size_matches_profile"))
    assert not any("peak" in key or "high_water" in key for key in post.KEYS)


# --- the closed result ---------------------------------------------------------------------------------------

def test_factories():
    assert post.skipped("not_requested")["changed_files"] is None
    request = post.encode_request([])
    for reason in post.SKIPPED_REASONS:
        value = post.skipped(reason, request)
        assert value["status"] == "skipped" and value["changed_files"] == 0
        assert all(value[k] is None for k in OBSERVED) and not post.compatible(value, CAPS)
    for reason in post.UNAVAILABLE_REASONS:
        value = post.unavailable(reason, REQ1)
        assert value["status"] == "unavailable" and all(value[k] is None for k in OBSERVED)
    for bad in (lambda: post.skipped("other"), lambda: post.unavailable("deadline", REQ1),
                lambda: post.unavailable("no_output", None), lambda: post.skipped("deadline", "request")):
        with pytest.raises(post.PostEvalError):
            bad()


def good() -> dict:
    return post.parse_output(line(), REQ1, CAPS)


@pytest.mark.parametrize("change", [
    {"testbed_matches": True}, {"changed_files": True}, {"testbed_matches": 1.0}, {"testbed_matches": 2},
    {"testbed_matches": 0}, {"testbed_matches": -1, "testbed_mismatches": 2},
    {"status": "partial"}, {"reason": "spec_error"}, {"status": "partial", "reason": "outside_unmapped"},
    {"spec_found": 1}, {"spec_found": None}, {"origin": "error"}, {"origin": "/testbed/sympy"},
    {"outside_copy": "mapped"}, {"outside_matches": 0}, {"scope": "live"}, {"sample": "peak"},
    {"schema": "gymhub-swebench-post-eval@2"}, {"tmpfs_env_size_matches_profile": 1},
    {"tmpfs_env_used_bytes": None}, {"tmpfs_env_used_bytes": (1536 << 20) + 1},
    {"tmpfs_env_size_bytes": None}, {"tmpfs_env_size_bytes": -1}, {"status": "skipped", "reason": "deadline"},
    {"status": "unavailable", "reason": "malformed"}, {"changed_files": 101},
])
def test_validate_result_is_closed(change):
    value = good()
    post.validate_result(value)
    value.update(change)
    with pytest.raises(post.PostEvalError):
        post.validate_result(value)


def test_validate_result_rejects_extra_and_missing_keys():
    for value in (dict(good(), path="sympy/a.py"), {k: v for k, v in good().items() if k != "origin"}, [], None):
        with pytest.raises(post.PostEvalError):
            post.validate_result(value)


def test_compatible_is_derived_from_counts_only():
    value = good()
    assert post.compatible(value, CAPS)
    # Counts that disagree with themselves never validate, so no supplied verdict can be trusted.
    with pytest.raises(post.PostEvalError):
        post.compatible(dict(value, testbed_matches=1, testbed_mismatches=1), CAPS)
    assert not post.compatible(post.parse_output(line(testbed=(0, 1, 0, 0)), REQ1, CAPS), CAPS)
    assert not post.compatible(post.parse_output(line(testbed=(0, 0, 0, 1)), REQ1, CAPS), CAPS)


# --- the module itself ------------------------------------------------------------------------------------

def test_module_imports_no_benchmark_package_and_program_imports_no_package():
    tree = ast.parse(Path(post.__file__).read_text())
    imported = {(node.module, node.level) for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    imported |= {(alias.name, 0) for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    assert imported == {("__future__", 0), ("dataclasses", 0), ("re", 0), (None, 1)}
    program = ast.parse(post.PROGRAM)
    modules = {alias.name for node in ast.walk(program) if isinstance(node, ast.Import) for alias in node.names}
    assert modules == {"hashlib", "importlib.util", "os", "stat", "sys"}
    assert not any(isinstance(node, ast.ImportFrom) for node in ast.walk(program))
    assert "find_spec(CONFIG[\"package\"])" in post.PROGRAM and "'package': 'sympy'" in post.PROGRAM
    assert post.argv() == ["/opt/miniconda3/envs/testbed/bin/python", "-c", post.PROGRAM]
    assert "'testbed': '/testbed'" in post.PROGRAM


def test_constants():
    assert post.MAX_PATHS == 100 and post.MAX_FILE_BYTES == 16 * 1024 * 1024
    assert post.MAX_REQUEST_BYTES == 512 * 1024 and post.MAX_OUTPUT_BYTES == 4096 and post.MAX_PATH_BYTES == 4095
    assert post.PROPOSED_EXEC_WALL_SEC == 30 and post.PROPOSED_OUTPUT_KEEP_BYTES == 4096
    assert post.MOUNTS == {"env": "/opt/miniconda3/envs/testbed", "testbed": "/testbed", "tmp": "/tmp"}


@pytest.mark.parametrize("kwargs", [{"testbed": "testbed"}, {"testbed": "/a/../b"}, {"testbed": "/a/"},
                                    {"testbed": "/"}, {"package": "sym.py"}, {"mounts": {"env": "/e"}},
                                    {"mounts": {"env": "/e", "testbed": "/t", "tmp": "tmp"}}])
def test_render_program_refuses_bad_configuration(kwargs):
    with pytest.raises(post.PostEvalError):
        post.render_program(**kwargs)


# --- review regressions: trusted caps, bounded iteration, the request boundary ------------------------------

def forged(size, used=0, matches=True) -> dict:
    value = post._empty("complete", None, 0)
    value.update(spec_found=True, origin="testbed", outside_copy="not_applicable",
                 testbed_matches=0, testbed_mismatches=0, testbed_missing=0, testbed_refused=0)
    for name in post.MOUNT_NAMES:
        value.update({f"tmpfs_{name}_size_bytes": size(name) if callable(size) else size,
                      f"tmpfs_{name}_used_bytes": used, f"tmpfs_{name}_size_matches_profile": matches})
    return value


@pytest.mark.parametrize("size", [0, 4096, lambda n: CAPS[n] * post.MIB - 4096, lambda n: CAPS[n] * post.MIB + 4096,
                                  lambda n: 2 * CAPS[n] * post.MIB, 1 << 50])
def test_size_claims_are_recomputed_against_trusted_caps(size):
    value = forged(size)
    post.validate_result(value)  # structurally a bool is just a bool
    for check in (lambda: post.validate_published(value, CAPS), lambda: post.compatible(value, CAPS),
                  lambda: post.validate_result(value, CAPS)):
        with pytest.raises(post.PostEvalError):
            check()


def test_mismatch_claims_must_also_be_correct():
    exact = lambda n: CAPS[n] * post.MIB
    assert post.compatible(forged(exact), CAPS)
    with pytest.raises(post.PostEvalError):  # a correct size wrongly claimed not to match
        post.validate_published(forged(exact, matches=False), CAPS)
    wrong = forged(lambda n: CAPS[n] * post.MIB - 4096, matches=False)
    post.validate_published(wrong, CAPS)
    assert not post.compatible(wrong, CAPS)
    other_caps = dict(CAPS, tmp=1024)
    with pytest.raises(post.PostEvalError):
        post.compatible(forged(exact), other_caps)


def test_publication_requires_caps():
    value = forged(lambda n: CAPS[n] * post.MIB)
    for caps in (None, {}, {**CAPS, "env": True}, {**CAPS, "env": 1536.0}):
        with pytest.raises(post.PostEvalError):
            post.validate_published(value, caps)
        with pytest.raises(post.PostEvalError):
            post.compatible(value, caps)
    with pytest.raises(TypeError):
        post.compatible(value)


def test_encode_request_consumes_at_most_101_entries():
    consumed = []

    def entries():
        for i in range(10_000):
            if i > 100:
                raise AssertionError("consumed past 101")
            consumed.append(i)
            yield (f"a/m{i}.py", oid(b"%d" % i))

    with pytest.raises(post.PostEvalError, match="too many paths"):
        post.encode_request(entries())
    assert len(consumed) == 101
    assert post.encode_request(iter([("a.py", oid(b""))])).count == 1


@pytest.mark.parametrize("path", ["\ud800.py", "a/\udcff", "\udc80"])
def test_encode_request_refuses_unencodable_paths_with_constant_error(path):
    with pytest.raises(post.PostEvalError) as info:
        post.encode_request([(path, oid(b""))])
    assert str(info.value) == "post-eval request path is unsupported"


def test_request_construction_is_validated():
    good = post.encode_request([("a.py", oid(b"a")), ("b/c.py", oid(b"c"))])
    assert post.validate_request(good) is good
    assert post.Request(payload=good.payload, count=2) == good
    body = good.payload.split(b"\n", 1)[1]
    bad = [
        (good.payload, 1), (good.payload, 3), (good.payload, True), (good.payload, 2.0), (good.payload, -1),
        (bytearray(good.payload), 2), (good.payload.decode(), 2), (good.payload[:-1], 2),
        (good.payload + b"\n", 2), (b"", 0), (post.REQUEST_MAGIC + b" 0", 0),
        (post.REQUEST_MAGIC + b" 00\n", 0), (post.REQUEST_MAGIC + b" 101\n", 101),
        (b"OTHER 2\n" + body, 2), (post.REQUEST_MAGIC + b" 2\n" + body.replace(b"\t", b" ", 1), 2),
        (post.REQUEST_MAGIC + b" 1\n" + b"G" * 40 + b"\ta.py\n", 1),
        (post.REQUEST_MAGIC + b" 1\n" + b"0" * 40 + b"\t../a.py\n", 1),
        (post.REQUEST_MAGIC + b" 1\n" + b"0" * 40 + b"\t\xff.py\n", 1),
        (post.REQUEST_MAGIC + b" 1\n" + b"0" * 40 + b"\t" + b"a" * 4096 + b"\n", 1),
        (post.REQUEST_MAGIC + b" 2\n" + (b"0" * 40 + b"\ta.py\n") * 2, 2),
        (post.REQUEST_MAGIC + b" 1\n" + b"0" * 40 + b"\ta.py\n" + b"x" * post.MAX_REQUEST_BYTES, 1),
    ]
    for payload, count in bad:
        with pytest.raises(post.PostEvalError):
            post.Request(payload=payload, count=count)
    # A frozen instance mutated behind the constructor's back is caught by every consumer.
    tampered = post.encode_request([])
    object.__setattr__(tampered, "count", 5)
    for consume in (lambda: post.validate_request(tampered), lambda: post.parse_output(line(), tampered, CAPS),
                    lambda: post.skipped("deadline", tampered), lambda: post.unavailable("engine", tampered)):
        with pytest.raises(post.PostEvalError):
            consume()
    for request in (None, "x", good.payload):
        with pytest.raises(post.PostEvalError):
            post.validate_request(request)


@pytest.mark.parametrize("make", [lambda: post.skipped("deadline", REQ1), lambda: post.skipped("not_requested"),
                                  lambda: post.unavailable("engine", REQ1)])
def test_published_results_always_need_valid_caps(make):
    value = make()
    post.validate_published(value, CAPS)
    assert not post.compatible(value, CAPS)
    for caps in (None, {}, {**CAPS, "tmp": 0}, {**CAPS, "tmp": True}, {**CAPS, "x": 1}, [CAPS], "caps"):
        with pytest.raises(post.PostEvalError):
            post.validate_published(value, caps)
        with pytest.raises(post.PostEvalError):
            post.compatible(value, caps)


@pytest.mark.parametrize("bad", ["-1", "True", "1.5"])
def test_a_partly_invalid_statvfs_is_reported_wholly_unobserved(tmp_path, bad):
    fx = Fixture(tmp_path)
    fx.package(fx.testbed)
    program = post.render_program(testbed=str(fx.testbed), mounts={k: str(v) for k, v in fx.mounts.items()})
    # Test-only shim: the program's statvfs sees an invented result with one bad field for /tmp.
    shim = (f"import os\nreal = os.statvfs\nTMP = {str(fx.mounts['tmp'])!r}\n"
            "class Info:\n    def __init__(self, i):\n"
            "        self.f_blocks, self.f_bfree, self.f_frsize = i.f_blocks, " + bad + ", i.f_frsize\n"
            "os.statvfs = lambda p: Info(real(p)) if p == TMP else real(p)\n")
    proc = subprocess.run([sys.executable, "-s", "-c", shim + program], input=post.encode_request([]).payload,
                          capture_output=True, env={"PATH": os.defpath, "PYTHONNOUSERSITE": "1",
                                                    "PYTHONPATH": str(fx.testbed)}, cwd=fx.root, timeout=60)
    tokens = proc.stdout.decode().split()
    assert tokens[-3:] == ["-", "-", "-"] and tokens[-6:-3] != ["-", "-", "-"]
    result = post.parse_output(proc.stdout, post.encode_request([]), CAPS)
    assert (result["status"], result["reason"]) == ("partial", "tmpfs_unavailable")
    assert result["tmpfs_tmp_size_bytes"] is None and type(result["tmpfs_env_size_bytes"]) is int



def test_regular_package_after_namespace_portion_is_observed_as_outside_copy(tmp_path):
    fx = Fixture(tmp_path)
    data = fx.write(fx.testbed / "sympy" / "a.py", b"invented namespace portion\n")
    installed = fx.package(fx.site)
    fx.write(installed / "a.py", data)
    # Reproduce the full CI layout without depending on an installed real package: an earlier
    # namespace portion is followed by a regular package. Python correctly chooses the latter.
    result, _ = fx.observe([("sympy/a.py", oid(data))], extra_path_entries=(fx.site,))
    assert result["origin"] == "outside_testbed" and result["status"] == "complete"
    assert result["outside_copy"] == "mapped" and result["outside_matches"] == 1
    assert result["testbed_matches"] == 1 and not fx.marker.exists()
