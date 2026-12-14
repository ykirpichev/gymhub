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
