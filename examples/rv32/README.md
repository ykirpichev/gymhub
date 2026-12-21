# A five-stage RISC-V CPU

Build a 32-bit in-order processor in SystemVerilog. Start in `cpu.sv` and search for `TODO LAB`. Keep `solution/cpu.sv` for comparison after each milestone. The two files define the same module, so compile only one at a time.

## Run the lab

Unzip the kit and open a terminal inside `rv32-lab`. The architectural model needs Python 3.10 or newer with the standard library. For RTL simulation use Verilator 5 on PATH, make and a C++ toolchain on Linux, WSL or macOS. See [Verilator installation](https://verilator.org/guide/latest/install.html). No board or GPU is needed.

```sh
python3 lab.py --model --case sum
verilator --version
python3 lab.py --stage 0
python3 lab.py --stage 1
```

Stage 0 passes on the starter. Stage 1 should report a retirement mismatch until you implement the ALU. Each invocation builds in a temporary directory. Use `--case forward --trace` to isolate one failure. Use `--reference` to run the supplied complete core. Each `--stage N` includes earlier stages.

## Contract

Reset clears all registers and valid bits and sets the byte PC to zero. IF reads a separate 4 KiB instruction ROM and MEM reads a 1 KiB data RAM combinationally. A store commits at the MEM rising edge. Only aligned 32-bit accesses within these memories are supported, including speculative fetches. Instruction words and data words are each one hex word per line. There are no traps, interrupts, compressed instructions, caches or wait states.

Use legal encodings of ADD SUB AND XOR SLT ADDI LW SW BEQ BNE JAL JALR from the [RV32I specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html). Discard writes to x0, including link writes. A load to x0 still reads memory. The harness stops when `jal x0,0` first reaches WB. It is a real jump, not a hardware halt instruction. Finish programs with this word, leave room for two speculative fetches and stay within the 5000-cycle budget.

## Build in increments

1. **ALU** · Decode {funct7,funct3} when opcode is 0x33. Use both operands in EX. Check that signed SLT returns a 32-bit zero or one. With inputs −9 and 5, SUB produces 0xfffffff2. Run `python3 lab.py --stage 1`.
2. **Dependencies** · Complete bypass for each EX source. Forward the youngest matching valid producer. Ignore x0. A load in MEM has only its address in m.result. Inspect `--case forward --trace`. Two writes to x1 precede an ADD that must give 6. Run stage 2.
3. **Memory** · Select LW and SW using opcode and funct3. Reassemble S bits. Separate the store value from the address. Replace the load result in WB. When an EX load feeds either live ID source, hold D and PC, inject invalid X and allow M and W to advance. Run stage 3. Expect two stalls in memory and zero in aliases.
4. **Control** · Decode both branches and jumps. Form signed displacements in bytes. Use the EX instruction’s saved PC. Clear target bit 0 for JALR, with the forwarded old source. Write link PC+4. On a redirect, clear both younger valid bits and preserve older instructions. Run stage 4. The kill test must have zero stores.
5. **Verification** · Run `python3 lab.py` for all 19 programs. Inspect the eight reproducible mixes. Add your own directed test inside `programs()` before the random loop. For example, store and reload −1 at byte 1020 and consume the result in a signed comparison. Intentionally break forwarding priority and save the shortest failure before restoring it.

## Read the evidence

`RET cycle pc word rd value` uses decimal cycle and rd, hexadecimal PC, word and value. A zero rd and zero value mark no architectural register change. Compare events in retirement order. `STORE address value` and `LOAD address` are hexadecimal port events. The checker compares these streams separately, since memory actions precede WB. `STALL` marks the cycle of detection and `REDIRECT` marks the EX decision. The checker enforces the exact cycle and stall counts for sum, scheduled, memory and aliases.

```sh
python3 lab.py --case sum --trace
python3 lab.py --case scheduled --trace
```

Both runs must retire 15 instructions and store 8 at byte 12. Explain why 26 cycles become 23. Submit the completed core, the new test, failing and repaired traces, a cycle table and a short discussion of the longest combinational path. Tests cover selected programs. Passing them supplies evidence within the contract and leaves room for further verification.
