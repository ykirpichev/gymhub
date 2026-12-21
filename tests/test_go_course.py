"""Verify both execution paths for the browser-based Go course."""

import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
from zipfile import ZipFile

import pytest

from gymhub import courses, packages
from gymhub.runner.validate import validate


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "gymhub/board/static/go-lab"
TOOLS = ROOT / "examples/go-lab"


def test_go_course(tmp_path):
    [source] = courses.courses(only=["golang"])
    assert source in courses.hosted_gyms()
    course = packages.unpack(courses._pack(source), tmp_path)
    assert packages.validate_upload(course) == []
    assert [lang["id"] for lang in course.langs] == ["go"]
    assert len(course.manifest["tracks"]) == 6
    kinds = {slug: course.meta(slug)["kind"] for slug in course.slugs()}
    assert len(kinds) == 25 and "code" not in kinds.values()
    labs = json.loads((ASSETS / "labs.json").read_text())
    assert len(labs) == 8
    assert set(labs) == {slug for slug, kind in kinds.items() if kind == "checklist"}
    for slug, lab in labs.items():
        assert course.meta(slug)["title"] == "Go lab · " + lab["title"]
        assert lab["tests"]
    result = validate(course.root)
    assert result["ok"], result["checks"]


def test_go_download():
    build = runpy.run_path(str(TOOLS / "package.py"))["build"]
    with ZipFile(ASSETS / "ferry.zip") as kit, ZipFile(io.BytesIO(build())) as expected:
        assert kit.namelist() == expected.namelist()
        for path in expected.namelist():
            assert kit.read(path) == expected.read(path)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node to execute WebAssembly")
def test_go_browser_runtime():
    subprocess.run(["node", str(TOOLS / "test-wasm.cjs")], check=True, timeout=60)


@pytest.mark.skipif(not shutil.which("go"), reason="needs Go for the native lab kit")
def test_go_native_answers(tmp_path):
    with ZipFile(ASSETS / "ferry.zip") as kit:
        kit.extractall(tmp_path)
    subprocess.run(["go", "test", "./answers/..."], cwd=tmp_path / "ferry", check=True, timeout=120)
