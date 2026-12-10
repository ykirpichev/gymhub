"""Symlink-graph checks in gymhub/envtasks/snapshot.py: links are resolved through each other, members never
sit beneath a link, names are unique. Both normalize (incoming archives) and safe_members (stored
snapshots, which may not have come from normalize) apply them."""

import io
import tarfile

import pytest

from gymhub.envtasks import snapshot


def _tar(entries) -> bytes:
    """entries: (name, kind, payload) with kind file | dir | link."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name, kind, payload in entries:
            info = tarfile.TarInfo(name)
            if kind == "file":
                info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
            elif kind == "dir":
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
            else:
                info.type, info.linkname = tarfile.SYMTYPE, payload
                tar.addfile(info)
    return out.getvalue()


def _both(entries):
    """Run an archive through normalize, and the same archive (unnormalized names fixed up) through
    safe_members, which must not trust that normalize ran."""
    with pytest.raises(snapshot.BadSnapshot) as first:
        snapshot.normalize(_tar(entries))
    with pytest.raises(snapshot.BadSnapshot) as second:
        snapshot.safe_members(_tar(entries))
    return str(first.value), str(second.value)


LEGIT = [
    ("lib", "dir", None), ("lib/libc.so", "file", b"elf"), ("lib64", "link", "lib"),
    ("node_modules", "dir", None), ("node_modules/pkg", "dir", None), ("node_modules/pkg/cli.js", "file", b"js"),
    ("node_modules/.bin", "dir", None), ("node_modules/.bin/pkg", "link", "../pkg/cli.js"),
    ("chain1", "link", "chain2"), ("chain2", "link", "lib64/libc.so"),  # chain through another link
    ("dangling", "link", "not/there/yet"), ("self", "link", "."), ("deep", "dir", None),
    ("deep/up", "link", "../lib"), ("deep/via", "link", "up/../lib64"),  # ".." after a link that stays inside
]


def test_legitimate_links_chains_and_dangling_links_are_kept():
    snap = snapshot.normalize(_tar(LEGIT))
    names = {m.name: m for m in snapshot.safe_members(snap)}
    assert names["lib64"].linkname == "lib"
    assert names["node_modules/.bin/pkg"].linkname == "../pkg/cli.js"
    assert names["dangling"].issym() and names["chain1"].linkname == "chain2"
    # Deterministic: the same members in another order give the same bytes.
    assert snapshot.normalize(_tar(list(reversed(LEGIT)))) == snap


@pytest.mark.parametrize("entries", [
    # the red-team chain: a link that goes up one level, then ".." through it
    [("zz", "dir", None), ("zz/up", "link", ".."), ("f", "link", "zz/up/../tests/harness.py")],
    # a link inside a folder pointing at the root, then out
    [("d", "dir", None), ("d/root", "link", ".."), ("x", "link", "d/root/..")],
    # two links: neither escapes lexically on its own
    [("a", "dir", None), ("a/b", "dir", None), ("a/b/up2", "link", "../.."), ("p", "link", "a/b/up2/../etc")],
    # chain of links whose last hop climbs out
    [("one", "link", "two"), ("two", "link", "three"), ("three", "link", "..")],
])
def test_chains_that_escape_are_refused(entries):
    for message in _both(entries):
        assert "leaves the workspace" in message


def test_absolute_targets_are_refused_even_behind_another_link():
    normalized, stored = _both([("hop", "link", "abs"), ("abs", "link", "/etc")])
    assert "leaves the workspace" in normalized and "unsafe symlink 'abs'" in stored


@pytest.mark.parametrize("entries", [
    [("loop", "link", "loop")],
    [("a", "link", "b"), ("b", "link", "a")],
    [("x", "link", "x/y")],
])
def test_cycles_are_refused(entries):
    for message in _both(entries):
        assert "loops" in message


def _chain(links: int):
    """l0 -> l1 -> ... -> l{links-1} -> file: resolving l0 uses exactly `links` symlinks, l0 included."""
    entries = [(f"l{i}", "link", f"l{i + 1}") for i in range(links)]
    return entries + [(f"l{links}", "file", b"end")]


def test_a_chain_of_exactly_max_link_hops_symlinks_is_allowed():
    snapshot.safe_members(snapshot.normalize(_tar(_chain(snapshot.MAX_LINK_HOPS))))


def test_one_symlink_over_the_cap_is_refused():
    for message in _both(_chain(snapshot.MAX_LINK_HOPS + 1)):
        assert "loops or chains" in message


def test_step_budget_is_shared_across_links(monkeypatch):
    monkeypatch.setattr(snapshot, "MAX_LINK_STEPS", 10)
    with pytest.raises(snapshot.BadSnapshot, match="too many symlink steps"):
        snapshot.normalize(_tar(LEGIT))


def test_expansions_are_paid_for_before_they_are_queued(monkeypatch):
    # A self-referencing link whose target has many components: every hop would queue the whole target
    # again. The budget is charged before the split, so the walk stops long before the queue grows.
    monkeypatch.setattr(snapshot, "MAX_LINK_STEPS", 5_000)
    queued = []
    real_charge = snapshot._charge

    def spy(budget, path):
        queued.append(path.count("/") + 1)
        real_charge(budget, path)

    monkeypatch.setattr(snapshot, "_charge", spy)
    target = "x/" + "/".join(["."] * (snapshot.MAX_PATH_DEPTH - 2))  # the deepest target allowed
    width = target.count("/") + 1
    with pytest.raises(snapshot.BadSnapshot, match="too many symlink steps"):
        snapshot.normalize(_tar([("x", "link", target)]))
    # Every expansion was charged before it was queued, and the one that overdrew was never queued.
    assert all(n == width for n in queued)
    assert sum(queued[:-1]) <= 5_000 < sum(queued)
    assert len(queued) < snapshot.MAX_LINK_HOPS  # stopped by the budget, not by the hop cap


def test_names_and_targets_are_bounded():
    limit = snapshot.MAX_PATH_DEPTH
    deep = "/".join(["d"] * (limit + 1))  # one component over the limit
    long = "a" * (snapshot.MAX_PATH_BYTES + 1)
    for entries, message in (
        ([(deep, "file", b"x")], "folders deep"),
        ([(long, "file", b"x")], "bytes"),
        ([("l", "link", "/".join(["."] * (limit + 1)))], "folders deep"),
        ([("l", "link", long)], "bytes"),
    ):
        for entry in (snapshot.normalize, snapshot.safe_members):
            with pytest.raises(snapshot.BadSnapshot, match=message):
                entry(_tar(entries))
    # At the limits exactly, and common deep paths, stay valid.
    at_depth = "/".join(["d"] * limit)
    at_bytes = "b" * snapshot.MAX_PATH_BYTES
    ok = "/".join(["node_modules", "pkg"] * 20) + "/index.js"
    for name in (at_depth, at_bytes, ok):
        assert [m.name for m in snapshot.safe_members(snapshot.normalize(_tar([(name, "file", b"x")])))] == [name]


def test_a_link_resolving_too_deep_is_refused():
    # Each link target is short, but following them keeps descending: the resolved path is bounded too.
    entries = [("a", "link", "/".join(["d"] * 200) + "/b"), ("d", "dir", None)]
    entries += [("/".join(["d"] * 200), "dir", None)]
    entries += [("/".join(["d"] * 200) + "/b", "link", "/".join(["e"] * 100))]
    for message in _both(entries):
        assert "too deep or too long" in message


def _pax_tar(name: str, linkname: str = "") -> bytes:
    """One member whose name (and link target) travel in PAX `path` / `linkpath` records, which keep NUL."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT) as tar:
        info = tarfile.TarInfo("placeholder")
        info.pax_headers = {"path": name}
        if linkname:
            info.type, info.linkname = tarfile.SYMTYPE, "placeholder-target"
            info.pax_headers["linkpath"] = linkname
            tar.addfile(info)
        else:
            info.size = 1
            tar.addfile(info, io.BytesIO(b"x"))
    return out.getvalue()


@pytest.mark.parametrize("name,linkname", [
    ("a\x00b", ""),
    ("ok", "target\x00/../../etc"),
    ("dir/\x00/../x", ""),  # normpath alone would turn this into a harmless-looking "dir/x"
])
def test_nul_in_names_or_targets_is_refused(name, linkname):
    raw = _pax_tar(name, linkname)
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:  # the NUL really reaches the reader
        (member,) = tar.getmembers()
        assert "\x00" in member.name + member.linkname
    for entry in (snapshot.normalize, snapshot.safe_members):
        with pytest.raises(snapshot.BadSnapshot, match="NUL"):
            entry(raw)


@pytest.mark.parametrize("entries", [
    # the red-team write: a member stored beneath a link that points outside
    [("zz", "dir", None), ("zz/up", "link", ".."), ("t", "link", "zz/up/../tests"), ("t/harness.py", "file", b"x")],
    # beneath a link that stays inside: still refused (extraction would write through it)
    [("lib", "dir", None), ("lib64", "link", "lib"), ("lib64/evil.so", "file", b"x")],
    [("lib64", "link", "lib"), ("lib64/sub", "dir", None)],
])
def test_members_beneath_a_symlink_are_refused(entries):
    for message in _both(entries):
        assert "beneath a symlink" in message


def test_members_beneath_a_file_are_refused():
    for message in _both([("a", "file", b"x"), ("a/b", "file", b"y")]):
        assert "beneath a file" in message


@pytest.mark.parametrize("entries", [
    [("a", "file", b"one"), ("a", "file", b"two")],
    [("a", "dir", None), ("a", "link", "b")],  # a directory replaced by a link later in the archive
    [("a", "link", "b"), ("a", "file", b"x")],
    [("./a", "file", b"x"), ("a", "file", b"y")],  # the same name once normalized
])
def test_duplicate_names_are_refused(entries):
    with pytest.raises(snapshot.BadSnapshot, match="two members"):
        snapshot.normalize(_tar(entries))


def test_duplicates_after_strip_are_refused():
    with pytest.raises(snapshot.BadSnapshot, match="two members"):
        snapshot.normalize(_tar([("app", "dir", None), ("app/a", "file", b"1"), ("a", "file", b"2")]), strip="app")


def test_safe_members_checks_raw_archives_too():
    # Stored snapshots are checked again before extraction, without trusting that normalize made them.
    with pytest.raises(snapshot.BadSnapshot, match="two members"):
        snapshot.safe_members(_tar([("a", "file", b"1"), ("a", "file", b"2")]))
    for bad in ("./a", "a/../b", "a//b", "a/"):
        with pytest.raises(snapshot.BadSnapshot, match="unsafe member"):
            snapshot.safe_members(_tar([(bad, "file", b"x")]))
    with pytest.raises(snapshot.BadSnapshot, match="unsafe symlink"):
        snapshot.safe_members(_tar([("l", "link", "")]))


def test_excluded_folders_cannot_be_used_as_a_hidden_hop():
    # __pycache__ is dropped by normalize; a chain through it is then resolved as a plain folder and still
    # cannot climb out.
    entries = [("__pycache__", "link", ".."), ("x", "link", "__pycache__/../..")]
    with pytest.raises(snapshot.BadSnapshot, match="leaves the workspace"):
        snapshot.normalize(_tar(entries))


@pytest.mark.parametrize("entry", [snapshot.normalize, snapshot.safe_members])
def test_resolved_path_limit_counts_utf8_bytes(monkeypatch, entry):
    monkeypatch.setattr(snapshot, "MAX_PATH_BYTES", 8)
    # Name and target separately fit, but the resolved path has nine UTF-8 bytes.
    with pytest.raises(snapshot.BadSnapshot, match="too deep or too long"):
        entry(_tar([("éé/l", "link", "éé")]))
    entry(_tar([("éé/l", "link", "éa")]))  # exactly eight bytes
    entry(_tar([("éé/l", "link", "../éé")]))  # popping updates the byte count
