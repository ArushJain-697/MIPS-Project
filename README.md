# MIPS Processor Simulator

Two MIPS simulators in Python that we wrote: single-cycle (root folder) and 5-stage pipelined (`pipelined/`).

## Single-cycle

Runs one whole instruction at a time. It decodes raw 32-bit machine code, keeps byte-addressable memory, and updates the PC, registers and memory every cycle.

1. Paste your 32-bit instruction binary (from MARS) into `Instructions.txt` and the data binary into `Data.txt`.
2. Run it:

   ```bash
   python processor.py
   ```

3. It stops on a halt loop or `syscall 10`. Check `Register.txt` for registers and `memory_data.txt` for memory. Both are updated after every cycle, which helps with debugging.

We wrote three MIPS programs for it:

- **Binary search** for a value in a sorted array.
- **Median and average** of a list of integers.
- **Partition**, the step from QuickSort.

```mermaid
flowchart LR
    PC([Program Counter]) --> F([Fetch]) --> D([Decode]) --> E([Execute]) --> M([Memory]) --> W([Write Back])
    F -.-> I[(Instruction memory)]
    E -.-> A([ALU + sign extend])
    M --> Data[(Data memory)]
    W --> R[(Registers)]
```

## Pipelined

Up to five instructions run at once, one per stage. Needs Python 3.8+.

```bash
cd pipelined
python3 tb.py                  # ends with "Simulation succeeded" (7 written to address 84)
python3 tb.py --trace          # show all five stages every cycle
python3 run.py mem/forward.dat # run a small program and print registers
python3 -m unittest -v         # tests
```

Programs are text files with one hex instruction per line. Examples are in `pipelined/mem/`.

Supported: `add`, `sub`, `and`, `or`, `slt`, `addi`, `lw`, `sw`, `beq`, `j`.

```mermaid
flowchart LR
F([Fetch]) --> D([Decode]) --> E([Execute]) --> M([Memory]) --> W([Write Back])
M -. forward .-> E
W -. forward .-> E
M -. forward .-> D
D -. branch / jump .-> F
H([Hazard Unit]) -. stall .-> F
H -. stall .-> D
H -. bubble .-> E
```

- Results are forwarded from Memory and Write Back to Execute.
- If an instruction needs the value from the `lw` just before it, we stall one cycle.
- `beq` and `j` are decided in Decode. A branch waits until its registers are ready, and a taken branch or jump flushes one instruction.

In the original Verilog, a stalled branch that looks taken can get lost. We give the stall priority over the flush. Tests compare the results with a simple one-instruction-at-a-time interpreter.

## Files

```
processor.py, fetch.py, Decode.py, execute.py, ALUandSignExtend.py   single-cycle datapath
memory_builder.py, access_data_memory.py, writeData.py               memory
Instructions.txt, Data.txt, Register.txt, memory_code.txt, memory_data.txt
pipelined/mips_sim/     cpu.py, hazard_unit.py, pipeline_regs.py, units.py
pipelined/              tb.py, run.py, mem/, tests/
```

*It's exactly like a real MIPS processor, except it runs at the blazing fast speed of a Python while loop.*
