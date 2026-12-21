"""Cross-check the built-in debugging fixtures against the real libraries."""

import contextlib
import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest


def run_module(tmp_path, script):
    if not shutil.which("node"):
        pytest.skip("The board's exercise generators require Node")
    static = Path(__file__).parents[1] / "gymhub/board/static"
    (tmp_path / "package.json").write_text('{"type":"module"}')
    for file in static.glob("*.js"):
        shutil.copyfile(file, tmp_path / file.name)
    return json.loads(subprocess.check_output(
        ["node", "--input-type=module", "-e", script], cwd=tmp_path, text=True))


def test_debugging_examples(tmp_path):
    pytest.importorskip("numpy")
    pytest.importorskip("torch")
    examples = run_module(tmp_path, """
        import {cases,sourceFor} from "./tensor-cases.js";
        console.log(JSON.stringify(cases.map(item=>item.tests.map(([,values],i)=>
          values.map((answer,j)=>[sourceFor(item,i,j-1),answer])))));
    """)
    assert len(examples) == 6
    for case in examples:
        for index, fixture in enumerate(case):
            for source, answer in fixture:
                # Only the checked-in templates are executed here.
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    exec(source, {})
                assert float(out.getvalue()) == answer, source
            original, fixed, *distractors = [answer for _, answer in fixture]
            assert (original != fixed) == (index in (0, 3))
            if index == 0:
                assert fixed not in distractors


def test_companions_match_real_libraries(tmp_path):
    import runpy

    pytest.importorskip("numpy")
    pytest.importorskip("torch")
    examples = run_module(tmp_path, """
        import {generate} from "./study-practice.js";
        import {companion} from "./study-translate.js";
        const results = [];
        for (const topic of ["shapes","strides","indexing","broadcast","einsum","attention",
                             "autograd","accumulation","batching"]) {
          for (let level=1;level<=3;level++) for (let i=0;i<10;i++) {
            const drill = generate(topic,level,i*234567);
            results.push(companion(topic,level,drill));
          }
        }
        for (const [topic,family] of [["broadcast","weights"],["autograd","detach"]]) {
          for (let i=0;i<10;i++) results.push(companion(topic,1,generate(topic,1,i*234567,family)));
        }
        console.log(JSON.stringify(results));
    """)
    run = runpy.run_path(str(Path(__file__).parents[1] / "gymhub/board/static/scratch.py"))["run"]
    for example in examples:
        failed, output = run(example["code"])
        expected = example["answer"]
        if expected == "incompatible":
            assert failed and "size" in output, (example, output)
        else:
            assert not failed, (example, output)
            actual = run.__globals__["_last_value"]
            if isinstance(expected, list):
                actual = list(actual)
            assert actual == expected, (example, output)


def test_broadcast_templates_and_delayed_families(tmp_path):
    """Run only reviewed, local fixtures in an isolated interpreter, never candidate code."""
    import sys

    pytest.importorskip("numpy")
    fixtures = run_module(tmp_path, """
        import {generate,lossExercise} from "./study-practice.js";
        import {tasks} from "./retention.js";
        import assert from "node:assert/strict";
        globalThis.fetch=()=>{throw Error("offline");};
        const base={family:"weights",version:2,n:6};
        for (const bad of [null,undefined,{}, {...base,n:-1},{...base,n:10.5},
              {...base,version:3},{...base,answer:2},{...base,code:"x"},
              ...Object.values(tasks).map(t=>({...base,family:t.family}))]) {
          assert.equal(lossExercise(bad).provenance,"curated");
          assert.deepEqual(lossExercise(bad),lossExercise(null));
        }
        const examples=Array.from({length:8},(_,i)=>lossExercise({...base,n:i+3}));
        for (let i=0;i<80;i++) {
          const sample=generate("broadcast",1,i*54321,"weights-v2");
          assert.deepEqual(sample,examples[sample.inputs.n-3]);
          assert.ok(!Object.values(tasks).some(x=>x.family===sample.family));
        }
        console.log(JSON.stringify({examples,tasks}));
    """)
    subprocess.run([sys.executable, "-I", "-c", """
import json, sys
import numpy as np
fixtures=json.load(sys.stdin)
for ex in fixtures["examples"]:
    space={}
    exec(ex["code"], space)
    n=ex["inputs"]["n"]
    assert space["weighted"].size == ex["answer"] == n*n
    for losses in (space["losses"],np.arange(n)[::-1],np.arange(n)*-3+2):
        weights=space["weights"]
        expected=np.array([x*y[0] for x,y in zip(losses,weights,strict=True)])
        assert np.array_equal(losses*weights[:,0],expected)
        for bad in (losses,losses*weights,(losses*weights).sum(axis=0),(losses*weights).sum(axis=1)):
            assert not np.array_equal(bad,expected)
for day, ex in fixtures["tasks"].items():
    env={"np":np}
    exec(ex["code"],env)
    if day=="7":
        assert env["out"][1,2]==ex["answer"]
        assert (env["readings"]+env["offset"][:,None])[1,2]==25
    else:
        assert env["out"][1,0,0,0]==ex["answer"]
        for rows in (2,5):
            fixed=np.where(env["keep"][:,None,None,:],np.full((2,3,rows,4),9),0)
            assert fixed[1,0,0,0]==0 and fixed[0,-1,-1,0]==9
"""], input=json.dumps(fixtures), text=True, cwd=tmp_path, check=True, timeout=20)


def test_offline_pilot_comparison(tmp_path):
    import runpy

    summarize = runpy.run_path(str(Path(__file__).parents[1] / "examples/compare_recall.py"))["summarize"]
    rows = run_module(tmp_path, """
        import {pilotSnapshot} from "./retention.js";
        const day=86400000;
        const start=day;
        const good={day:7,bits:[true,true,true,true],prior:start,at:8*day};
        console.log(JSON.stringify([["same",[good]],["same",[{...good,help:true}]],
          ["spaced",[{...good,seen:true},{day:30,skip:true}]]].map(([arm,checks])=>
          pilotSnapshot({start,arm,checks,practice:120,baseline:true},40*day))));
    """)
    result = summarize(rows)
    assert result["same"]["day_7"]["passes_per_export"] == 0.5
    assert result["same"]["day_7"]["independent_attempts"] == 1
    assert result["same"]["day_30"]["outcomes"] == {"missed": 2}
    assert result["spaced"]["day_7"]["pass_fraction_of_independent_attempts"] is None
    assert result["spaced"]["day_30"]["outcomes"] == {"skip": 1}


def test_idioms_notebook_matches_course():
    import re

    from gymhub import packages

    course = packages.load("pytorch-numpy")
    track, = [t for t in course.manifest["tracks"] if "idioms_lesson" in t["exercises"]]
    path = Path(__file__).parents[1] / "gymhub/board/static/numpy-pytorch-idioms.ipynb"
    cells = json.loads(path.read_text())["cells"]
    code = ["".join(cell["source"]) for cell in cells if cell["cell_type"] == "code"]
    markdown = "\n".join("".join(cell["source"]) for cell in cells if cell["cell_type"] == "markdown")
    examples = []
    for slug in track["exercises"]:
        if course.meta(slug)["kind"] == "lesson":
            examples.extend(re.findall(r"```python\n(.*?)\n```", course.statement(slug), re.S))
        else:
            assert f"https://gymhub.dev/gyms/pytorch-numpy/{slug})" in markdown
    for slug in ("torch_pick", "torch_scatter", "token_project", "token_update", "token_resume", "token_benchmark"):
        assert f"https://gymhub.dev/gyms/pytorch-numpy/{slug})" in markdown
    for slug in ("token_project", "token_benchmark"):
        blocks = re.findall(r"```python\n(.*?)\n```", course.statement(slug), re.S)
        assert blocks and all(block in code for block in blocks)
    # The project adds the three lesson blocks and one full-batch comparison.
    assert len(code) == len(examples) + 5
    for cell, example in zip(code[1:], examples):
        assert cell.startswith(example + "\n")
    pytest.importorskip("numpy")
    pytest.importorskip("torch")
    namespace = {}
    for i, cell in enumerate(code):
        exec(compile(cell, f"idioms notebook cell {i}", "exec"), namespace)
