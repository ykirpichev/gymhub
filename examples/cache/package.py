"""Build the offline kit directly from the Course 3 core and ISA model."""
from pathlib import Path
import re
import zipfile

HERE = Path(__file__).resolve().parent
RV = HERE.parent / "rv32"
OUT = HERE.parents[1] / "gymhub/board/static/cache-lab.zip"


def replace_once(src, old, new):
    assert src.count(old) == 1, old
    return src.replace(old, new)


def cpu():
    src = (RV/"solution/cpu.sv").read_text()
    src = replace_once(src, "// Separate combinational read ports. Data writes occur at the rising edge in MEM.",
                       "// Hold MEM requests and freeze pipeline state until cache completion.")
    src = replace_once(src, "input logic [31:0] load_data,", "input logic [31:0] load_data,\n    input logic mem_ready,")
    src = replace_once(src, "assign retire = w.f.valid && !reset;",
                       "wire hold = (mem_read || mem_write) && !mem_ready;\n    assign retire = w.f.valid && !reset && !hold;")
    src = replace_once(src, "end else begin\n            if (reg_write)", "end else if (!hold) begin\n            if (reg_write)")
    return re.sub(r"^ *// (?:END )?LAB.*\n", "", src, flags=re.M)


def model():
    src = (RV/"lab.py").read_text().split("def check(")[0]
    src = replace_once(src, "data, loads=None", "data, loads=None, events=None")
    return replace_once(src, "        elif op in (\"beq\",\"bne\"):",
                        '            if events is not None:\n                events.append((int(op == "sw"), addr, ram[addr//4]))\n        elif op in ("beq","bne"):')


def build(out=OUT):
    files = {k: (HERE/k).read_text() for k in ("solution/cache.sv","tb.sv","README.md","lab.py","project.py","solution/model.py","report.md")}
    files["cache.sv"] = re.sub(r"^( *)// LAB (.*?)\n.*?^ *// END LAB", r"\1// TODO \2",
                              files["solution/cache.sv"], flags=re.S | re.M)
    files.update({"cpu.sv":cpu(), "rv32.py":model()})
    files["model.py"] = re.sub(r"^( *)# BEGIN (.*?)\n.*?^ *# END",
                               r'\1# TODO \2\n\1raise NotImplementedError("\2")',
                               files["solution/model.py"], flags=re.S | re.M)
    trainee = replace_once(cpu(), "wire hold = (mem_read || mem_write) && !mem_ready;",
                           "wire hold = 0; // TODO 8a Hold while a data request waits.")
    trainee = replace_once(trainee, "w.f.valid && !reset && !hold;", "w.f.valid && !reset; // TODO 8b Mask retirement.")
    files["my_cpu.sv"] = replace_once(trainee, "end else if (!hold) begin", "end else begin // TODO 8c Freeze all pipeline registers.")
    with zipfile.ZipFile(out, "w") as z:
        for name, content in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name), content.encode(), compress_type=zipfile.ZIP_DEFLATED)


if __name__ == "__main__":
    build()
