"""Make a deterministic Go module using the same inputs as the browser exercises."""

import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ASSETS = Path(__file__).resolve().parents[2] / "gymhub/board/static/go-lab"


def build():
    labs = json.loads((ASSETS / "labs.json").read_text())
    files = {"go.mod": "module gymhub.dev/ferry\n\ngo 1.22\n"}
    guide = [
        "# Go programming labs", "",
        "Use Go 1.22 or newer. Run these commands in the extracted ferry folder.",
        "Edit each lab's solution.go, then run the command listed below.",
        "The starter files compile and intentionally fail some tests. No third-party modules are needed.",
        "", "Run all worked answers with `go test ./answers/...`. Run your own with `go test ./labs/...`.",
    ]
    for index, (slug, lab) in enumerate(labs.items(), 1):
        guide += ["", f"## {index}. {lab['title']}", "", lab["task"], "", f"`go test ./labs/{slug}`"]
        tests = ['package ferry', '', 'import (', '\t"reflect"', '\t"testing"', ')', '']
        if lab.get("helper"):
            tests += [lab["helper"], ""]
        tests.append('func TestLab(t *testing.T) {')
        for i, case in enumerate(lab["tests"], 1):
            tests += [
                f'\tif got, want := {case["call"]}, {case["want"]}; !reflect.DeepEqual(got, want) {{',
                f'\t\tt.Errorf("case {i} got %#v, want %#v", got, want)',
                '\t}',
            ]
        tests += ['}', '']
        for folder, field in (("labs", "starter"), ("answers", "solution")):
            files[f"{folder}/{slug}/solution.go"] = "package ferry\n\n" + lab[field] + "\n"
            files[f"{folder}/{slug}/solution_test.go"] = "\n".join(tests)
    files["README.md"] = "\n".join(guide) + "\n"
    with io.BytesIO() as out:
        with ZipFile(out, "w") as kit:
            for name, source in files.items():
                kit.writestr(ZipInfo("ferry/" + name), source, compress_type=ZIP_DEFLATED)
        return out.getvalue()


if __name__ == "__main__":
    (ASSETS / "ferry.zip").write_bytes(build())
