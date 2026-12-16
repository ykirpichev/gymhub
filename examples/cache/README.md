# Memory Systems · A RISC-V memory system in ten chapters

Extract this archive once. Use a terminal in this directory and keep your edits here. Python 3.10+ needs no other modules for Chapters 1–6. Begin with `python3 project.py 1`. The starter reports a TODO until you implement the corresponding method. Every checkpoint reruns the preceding work. Add evidence to report.md as you go.

## Cumulative project

| Chapter | File to edit | Target |
| --- | --- | --- |
| 1 | model.py | Read and write four bytes in little-endian order. |
| 2 | model.py | Implement split and join, then check every aligned address. |
| 3 | model.py | Find and fill a line. |
| 4 | model.py | Track way order under LRU and FIFO. |
| 5 | model.py | Store a word and preserve a dirty victim. |
| 6 | model.py | Add an event for every edge. Run `python3 project.py 6`. |
| 7 | cache.sv | Implement the three hardware stages below, then run `python3 project.py 7`. |
| 8 | my_cpu.sv | Implement hold, retirement masking and the pipeline enable. Run `python3 project.py 8`. |
| 9 | model.py | Supply a trace to adversary that exposes a lost write. Run `python3 project.py 9`. |
| 10 | model.py | Rank designs in choose. Run `python3 project.py 10` to write measurements.csv. |

Use `python3 project.py N --reference` with a chapter number to run the included solution without changing your code. Keep cpu.sv intact as the supplied baseline. From Chapter 8, the cumulative runner uses my_cpu.sv and verifies the Python event log and the RTL separately against the same independent oracle. The mutation runs on a separate Python instance. The final sweep measures data service cycles in your Python model under assumed clock periods. Only the four-line direct design is implemented in RTL.

## Tools from Chapter 7

Use Verilator 5, make and a C++ compiler. On macOS with Homebrew and the command line tools installed use `brew install verilator`. On Debian or Ubuntu use `sudo apt install verilator build-essential` and check `verilator --version` for version 5. Run `python3 lab.py --stage 0` before editing cache.sv. The lab.py stage numbers below are finer checks within the hardware chapters. Use `--own-cpu` to exercise my_cpu.sv and `--compare-model` to also verify model.py. Save any existing measurements.csv before rerunning the sweep.

## Contract

Edit cache.sv. Keep the arrays and ports because tb.sv inspects final state. Aligned byte addresses 0 through 1020, whole 32-bit words, private data RAM, separate instruction ROM. A request is mem_read XOR mem_write. The CPU holds it and addr/store_data stable through the rising edge with mem_ready high. Present load_data on that edge. Each bus_valid AND bus_ready edge accepts one word. Reads return bus_rdata on that same edge. Hold the entire offer stable through pauses. A gap counts rejected cycles before **each** beat. The testbench ends at retirement of jal x0,0. Dirty lines remain resident. Reset starts a new test with independent RAM.

## Hardware stages

0. Verify boot. The unedited starter can execute instructions without data traffic. A later timeout is expected until you implement misses.
1. Fill TODO 1 slots. Decode hit, present aligned reads, invalidate a clean victim on a miss, and capture four accepted words. After beat 3 publish the tag and valid bit, then replay in LOOKUP. Run `python3 lab.py --stage 1`.
2. Implement write allocate by replaying the held store. Change only the selected word and set dirty. Run `python3 lab.py --stage 2`.
3. At miss detection choose DRAIN for valid dirty victims. Send four words under the old tag, clear ownership after the last transfer and restart at beat zero in FILL. Run `python3 lab.py --stage 3 --trace`.
4. Test backpressure and the branch behind a miss with `python3 lab.py --stage 4`. Counter changes require acceptance. A timeout often means valid depends on ready.
5. Run `python3 lab.py`. Compare `--case sum --trace` and `--case scheduled --trace`. Add a case to programs() in lab.py and break your implementation deliberately to show it catches the bug. Restore the fix.

## Integrate your own Course 3 CPU

Compare cpu.sv with your core. Add input mem_ready. Define hold = (mem_read || mem_write) && !mem_ready. After reset give hold priority over every pipeline update including writeback, bubbles and redirects. Suppress retire and reg_write on hold. Keep request outputs driven by the MEM register. Never pause the cache clock. Apply the changes to my_cpu.sv only after saving a copy. Tests assume the five-stage timing of the supplied core.

## Read an edge trace

Run `python3 lab.py --case conflict --gap 1 --edges`. Each line is sampled just before a rising edge with an active CPU request. Find the 18 rows with CPU address 64. CPU ready is high only on the last row. The RAM port accepts the first write on row 3, the last write on row 9 and the last read on row 17. Ignore bus address and direction whenever valid is low. Replay appears as LOOKUP.

## Match the simulator to your RTL

In Chapter 8 choose **Load lesson setup** and **Save CSV**. Put the export in this directory and run `python3 lab.py --own-cpu --case sum --gap 1 --compare-csv sum-cycles.csv`. Use a 64 B direct-mapped cache and the same gap in both runs. The checker first runs the independent architectural checks, then reports the first differing signal or counter.

| Workload | --case | Clocks in the export |
| --- | --- | --- |
| Sensor loop | sum | All CPU clocks |
| Scheduled loop | scheduled | All CPU clocks |
| Sequential words | stream | Only clocks with a data request |
| Dirty collision | conflict | Only clocks with a data request |

The two data traces number their first request as clock 1 and omit retirements. For all four, `completed` pulses on the CPU handshake. Hits, misses, reads, writes and retired are running counts. RAM words are signed in the export. The comparison checks the phase on active requests and ignores pipeline labels on idle clocks.

## Debug by first difference

The ISA model in rv32.py produces retired instructions and ordered data accesses. lab.py separately predicts traffic and final RAM and line contents. Port events interleave WAIT with accepted BUS and CPU transfers. A BUS event and the following WAIT share one held cycle. --trace prints accepted transfers only after successful comparison. First wrong BUS address suggests a tag or offset error. Correct traffic with wrong RET suggests a bypass or freeze error. Extra BUS writes suggest a dirty bit lifetime error. Keep the model unchanged when debugging. Submit cache.sv, a test, a cycle table and an explanation of who owns each dirty word.
