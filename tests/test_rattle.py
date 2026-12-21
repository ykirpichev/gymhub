"""Rattle labs keep the contract and require a checked executable."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from gymhub import courses, gymmd, packages, routing
from gymhub.runner.validate import validate
from gymkit import rattle
from gymkit.cpp import CompileError
from gymkit.gym import load_gym


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["rattle"])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("rattle"))


def test_course(course, tmp_path):
    assert packages.validate_upload(course) == []
    assert packages.requirements(course) == routing.requirements("rattle", None, "rattle") == {
        "tools": ["rattle"], "gpu": False, "arch": "amd64", "os": "linux", "avx2": True,
    }
    assert len(course.manifest["tracks"]) == 4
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
        elif kind != "lesson":
            assert course.answer_key(slug)["explanation"]
    assert len(labs) == 6 and "admit_batch" in labs


def test_fixed_contract(course):
    src = course.references("space_left")["rattle"].read_text()
    solution = "// note\n" + src.replace("used ≤", "used  ≤").replace("    capacity - used", "    prove! { used ≤ capacity };\n    capacity - used")
    code = rattle._program(solution, src, [[12, 5]])
    assert code.startswith(solution) and "solve(12, 5)" in code
    for changed in [src.replace("≤", "<"), src.replace("result", "0"),
                    src.replace("#[total]", ""), src.replace("capacity: u8", "capacity: u32"),
                    src + "fn main() {}", src + "/*"]:
        with pytest.raises(CompileError, match="solution.rt"):
            rattle._program(changed, src, [[12, 5]])
    with pytest.raises(CompileError, match="unsigned bytes"):
        rattle._program(src, src, [[-1, 5]])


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


@pytest.mark.skipif(not rattle.available(), reason="needs native Rattle proof image")
def test_starters_and_references(course):
    result = validate(course.root)
    assert result["ok"] and not result["warnings"], result["checks"]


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
    monkeypatch.setattr(modal_rattle, "run", lambda *args: ("verified", True, 0, {"ok": True}))
    final = modalhost._run(job, None, course.root, None, print)
    assert final["ok"] and final["host"] == "Modal Rattle"
    assert final["usage"]["kind"] == "cpu" and final["usage"]["memory_mb"] == 16384
    assert ("result" in final) == (action == "validate")
    assert ("user_progress" in final) == (action == "test")
