"""Check the memory course against its downloadable RTL and the Course 3 regression."""
import json
import shutil
import subprocess
import sys
from zipfile import ZipFile

import pytest

from examples.cache import package
from gymhub import courses, packages
from gymhub.board import build_study
from gymhub.runner.validate import validate
from gymkit.gym import load_gym


@pytest.fixture(scope="module")
def course(tmp_path_factory):
    [source] = courses.courses(only=["memory-systems"])
    assert source in courses.hosted_gyms()
    return packages.unpack(courses._pack(source), tmp_path_factory.mktemp("memory"))


def test_exercises(course):
    result = validate(course.root)
    assert result["ok"] and not result["warnings"], result["checks"]
    assert len(result["enrich"]) == 24
    assert len(course.slugs()) == 94
    lessons = [s for s in course.slugs() if course.meta(s)["kind"] == "lesson"]
    assert lessons == list(build_study.MEMORY_LESSONS)
    assert all("Show the reasoning" in course.statement(s) for s in lessons)
    gym = load_gym(course.root)
    timing = gym.load("timing").reference
    traffic = gym.load("traffic").reference
    for gap in (0,1,3):
        assert timing(4,"CHDC",[gap]*16) == [23+16*gap,48,16]
        assert timing(26,"CHHH",[gap]*4) == [31+4*gap,16,0]
    assert traffic([[4,99],[0,-1],[64,-1],[4,-1]]) == [[0,0,99],3,[0]]


def test_memory_study(tmp_path):
    [src] = courses.courses(only=["memory-systems"])
    (tmp_path/"memory-systems.tar.gz").write_bytes(courses._pack(src))
    page = build_study.build_memory(tmp_path, package.OUT.parent)
    chapters = json.loads(page.split('id="pages" type="application/json">')[1].split("</script>")[0])
    assert list(chapters) == list(build_study.MEMORY_LESSONS)
    assert len({unit for _, _, unit in chapters.values()}) == 10
    assert all(body.count('<details class="cpu-check">') == 1 for _, body, _ in chapters.values())
    assert list(chapters)[:5] == ["first_miss", "byte_addresses", "sensor_loop", "word_lab", "first_cache"]
    assert "cache-walk" in chapters["first_miss"][1]
    assert "rv-core" in chapters["sensor_loop"][1]
    assert "cache-trace" in chapters["stored_sum"][1]
    assert "cache-bus" in chapters["controller"][1] and "cache-map" in chapters["address_map"][1]
    assert "data:application/zip;base64," in page and "### Solution" not in page


def run(folder, *options):
    return subprocess.run([sys.executable, "lab.py", *options], cwd=folder, capture_output=True,
                          text=True, timeout=150)


def test_kit(tmp_path):
    package.build(tmp_path/"cache.zip")
    with ZipFile(package.OUT) as kit, ZipFile(tmp_path/"cache.zip") as rebuilt:
        assert kit.namelist() == rebuilt.namelist()
        for name in kit.namelist():
            assert kit.read(name) == rebuilt.read(name)
        kit.extractall(tmp_path)
    assert "TODO 1" in (tmp_path/"cache.sv").read_text()
    model = run(tmp_path, "--model", "--case", "conflict", "--trace")
    assert model.returncode == 0, model.stderr
    assert "hold=19 reads=12 writes=4" in model.stdout
    assert "CPU R    4  00000063" in model.stdout
    assert "MODEL 90 runs" in run(tmp_path, "--model").stdout


@pytest.mark.skipif(not (shutil.which("verilator") or shutil.which("verilator-cli")), reason="requires Verilator")
def test_downloaded_controller(tmp_path):
    with ZipFile(package.OUT) as kit:
        kit.extractall(tmp_path)
    starter = run(tmp_path, "--stage", "0")
    assert starter.returncode == 0 and "PASS 1 runs" in starter.stdout, starter.stderr
    reference = run(tmp_path, "--reference")
    assert reference.returncode == 0 and "PASS 90 runs" in reference.stdout, reference.stderr
    assert "cycles=31 retired=15 hold=5" in reference.stdout
    assert "cycles=28 retired=15 hold=5" in reference.stdout
    assert "hold=67 reads=12 writes=4" in reference.stdout
    # Simulate an incorrect tag choice. The first wrong write, before the corrupt read, must be flagged.
    solution = (tmp_path/"solution/cache.sv").read_text()
    (tmp_path/"cache.sv").write_text(solution.replace("tag[row], row, beat", "key, row, beat"))
    bad = run(tmp_path, "--case", "conflict")
    assert bad.returncode != 0 and "('BUS', 1, 0, 3)" in bad.stderr and "('BUS', 1, 64, 3)" in bad.stderr



def test_milestone_starter(tmp_path):
    with ZipFile(package.OUT) as kit:
        kit.extractall(tmp_path)
    model = tmp_path/"model.py"
    assert "TODO 8a" in (tmp_path/"my_cpu.sv").read_text()
    assert "TODO 1 " in model.read_text() and "TODO 10 " in model.read_text()
    first = subprocess.run([sys.executable,"project.py","1"],cwd=tmp_path,capture_output=True,text=True)
    assert first.returncode and "Complete 1" in first.stderr
    # Run the learner entry point with only the first six milestones implemented.
    source = (tmp_path/"solution/model.py").read_text()
    model.write_text(source.split("def adversary")[0])
    result = subprocess.run([sys.executable,"project.py","6"],cwd=tmp_path,capture_output=True,text=True)
    assert result.returncode == 0 and "PASS milestone 6" in result.stdout, result.stderr


@pytest.mark.skipif(not (shutil.which("verilator") or shutil.which("verilator-cli")), reason="requires Verilator")
def test_capstone(tmp_path):
    with ZipFile(package.OUT) as kit:
        kit.extractall(tmp_path)
    (tmp_path/"cache.sv").write_bytes((tmp_path/"solution/cache.sv").read_bytes())
    (tmp_path/"model.py").write_bytes((tmp_path/"solution/model.py").read_bytes())
    broken = run(tmp_path, "--own-cpu","--case","sum","--gap","1")
    assert broken.returncode != 0
    (tmp_path/"my_cpu.sv").write_bytes((tmp_path/"cpu.sv").read_bytes())
    end = subprocess.run([sys.executable,"project.py","10"],cwd=tmp_path,capture_output=True,text=True,timeout=150)
    assert end.returncode == 0, end.stderr
    assert "PASS 90 runs" in end.stdout and "PASS milestone 10" in end.stdout
    assert "[0, 0, 99] mutant [0, 0, 0]" in end.stdout
    rows = (tmp_path/"measurements.csv").read_text().splitlines()
    assert len(rows)==13
    assert "tile,four-LRU,35,1400,49000,48,17" in rows



@pytest.mark.parametrize("stage,mutation,why", [
    (1, "write=m.Ram.write; m.Ram.write=lambda self,a,v: write(self,a,v) if v else None", "Zero is a value"),
    (4, "m.Cache.victim=lambda c,i: max((w for w,l in enumerate(c.rows[i]) if l is None), "
        "default=c.order[i][0] if c.order[i] else 0)", "empty way"),
    (4, "touch=m.Cache.touch; m.Cache.touch=lambda c,i,w,h: touch(c,i,w,h and len(c.rows[i])!=4)", "four-way"),
    (5, "store=m.Cache.store; m.Cache.store=lambda c,l,j,v: store(c,l,j,v) if v else None", "store of zero"),
    (5, "drain=m.Cache.drain; m.Cache.drain=lambda c,i,l: (drain(c,i,l),l.update(dirty=True))", "clear dirty"),
    (10, "m.choose=lambda scores:min(scores)", "cycles × period"),
    (10, "m.choose=lambda scores:min(scores,key=lambda k:scores[k][0]*scores[k][1])", "ties by traffic"),
])
def test_milestone_rejects_wrong_solution(tmp_path, stage, mutation, why):
    with ZipFile(package.OUT) as kit:
        kit.extractall(tmp_path)
    code = f"from solution import model as m; import project; {mutation}; project.exercise(m,{stage})"
    result = subprocess.run([sys.executable,"-c",code],cwd=tmp_path,capture_output=True,text=True)
    assert result.returncode != 0 and why in result.stderr, result.stderr


def test_compare_export(tmp_path):
    with ZipFile(package.OUT) as kit:
        kit.extractall(tmp_path)
    csv = tmp_path/"sum-cycles.csv"
    csv.write_text("""cycle,request,phase,hold,ram_address,ram_accepted,transferred_word,completed,retired,hits,misses,reads,writes
1,R0,Miss,1,,0,,0,0,0,1,0,0
2,R0,Fill,1,0,0,,0,0,0,1,0,0
3,R0,Fill,1,0,1,-2,0,0,0,1,1,0
""")
    code = """from pathlib import Path
from lab import compare_csv
compare_csv(Path("sum-cycles.csv"), "sum", [
    (1,1,0,0,0,1,0,0,0,0,0,0,0),
    (2,1,0,0,0,1,0,1,0,0,0,0,0),
    (3,1,0,0,0,1,0,1,1,0,0,4294967294,0)])
"""
    cmd = [sys.executable, "-c", code]
    ok = subprocess.run(cmd, cwd=tmp_path, capture_output=True, text=True)
    assert ok.returncode == 0 and "CSV matches 3 CPU cycles" in ok.stdout, ok.stderr
    csv.write_text(csv.read_text().replace(",-2,",",7,"))
    bad = subprocess.run(cmd, cwd=tmp_path, capture_output=True, text=True)
    assert bad.returncode and "cycle 3 (RTL clock 3) transferred_word" in bad.stderr
