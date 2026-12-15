"""Build the downloadable project from the annotated solution. Run from the repo."""
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
ZIP = ROOT.parents[1] / "gymhub/board/static/rv32-lab.zip"


def starter():
    solution = (ROOT / "solution/cpu.sv").read_text()
    return re.sub(r"(?m)^([ ]*)// (LAB \d: .*)\n(?:.*\n)*?^ *// END LAB$",
                  r"\1// TODO \2", solution)


if __name__ == "__main__":
    (ROOT / "cpu.sv").write_text(starter())
    with ZipFile(ZIP, "w") as out:
        for name in ("README.md", "cpu.sv", "tb.sv", "lab.py", "solution/cpu.sv"):
            out.writestr(ZipInfo("rv32-lab/" + name), (ROOT / name).read_bytes(),
                         compress_type=ZIP_DEFLATED)
