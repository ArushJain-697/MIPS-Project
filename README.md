#  MIPS Processor Simulator: Single-Cycle and Pipelined

**Software-based MIPS datapath simulators in Python.**

MIPS (Microprocessor without Interlocked Pipelined Stages) is a family of Reduced Instruction Set Computer (RISC) architectures designed with an emphasis on simplicity, high performance, and efficient pipelining. 

This project simulates a MIPS processor in pure Python. Its centrepiece is a **5-stage pipelined processor**, where up to five instructions are in flight at once, one each in Fetch, Decode, Execute, Memory Access and Writeback.

The **single-cycle** simulator, in the root folder, finishes one whole instruction before starting the next. It decodes raw 32-bit machine code, keeps memory byte-addressable, and updates the Program Counter (PC), registers and memory cycle by cycle.

The [pipelined simulator](pipelined/) handles these cases:

- **Forwarding:** results go straight from the Memory and Writeback stages back to Execute, without waiting for the register file.
- **Load-use stalls:** when an instruction needs the value of the `lw` just before it, the pipeline holds for one cycle.
- **Early branches:** `beq` and `j` are resolved in Decode, so a taken branch or jump costs one flushed instruction. A branch also stalls or takes forwarded values when its registers aren't ready.
- **Cycle-by-cycle trace:** `python3 tb.py --trace` shows what is in all five stages on every clock, with stalls, taken branches and jumps marked.
- **Tests:** results are checked against a simple one-instruction-at-a-time interpreter.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Assembly](https://img.shields.io/badge/Assembly-000000?style=for-the-badge&logo=assembly&logoColor=white)

---

##  Project Structure

Here is how the files are organized. The single-cycle simulator sits in the root folder and the pipelined one in `pipelined/`:

```mermaid
flowchart LR

%% =========================
%% COLOR SYSTEM
%% =========================
classDef root fill:#6c5ce7,stroke:#ffffff,stroke-width:2px,color:#ffffff

classDef coreParent fill:#0b5ed7,stroke:#ffffff,stroke-width:2px,color:#ffffff
classDef coreChild fill:#4dabf7,stroke:#ffffff,stroke-width:2px,color:#ffffff

classDef memParent fill:#087f5b,stroke:#ffffff,stroke-width:2px,color:#ffffff
classDef memChild fill:#38d9a9,stroke:#ffffff,stroke-width:2px,color:#ffffff

classDef ioParent fill:#c92a2a,stroke:#ffffff,stroke-width:2px,color:#ffffff
classDef ioChild fill:#ff8787,stroke:#ffffff,stroke-width:2px,color:#ffffff


%% =========================
%% ROOT
%% =========================
Root([MIPS Simulator]):::root


%% =========================
%% CORE DATAPATH
%% =========================
Core([Core Datapath]):::coreParent
Root --> Core

Core --> P([processor.py]):::coreChild
Core --> F([fetch.py]):::coreChild
Core --> D([Decode.py]):::coreChild
Core --> E([execute.py]):::coreChild
Core --> ALU([ALUandSignExtend.py]):::coreChild


%% =========================
%% MEMORY MANAGEMENT
%% =========================
MemMgr([Memory Management]):::memParent
Root --> MemMgr

MemMgr --> MB([memory_builder.py]):::memChild
MemMgr --> AM([access_data_memory.py]):::memChild
MemMgr --> WD([writeData.py]):::memChild


%% =========================
%% IO FILES
%% =========================
IO([I/O Files]):::ioParent
Root --> IO

IO --> IN([Instructions.txt]):::ioChild
IO --> DAT([Data.txt]):::ioChild
IO --> REG([Register.txt]):::ioChild
IO --> MC([memory_code.txt]):::ioChild
IO --> MD([memory_data.txt]):::ioChild


%% =========================
%% PIPELINED
%% =========================
Pipe([pipelined/]):::coreParent
Root --> Pipe

Pipe --> CPU([mips_sim/cpu.py]):::coreChild
Pipe --> HZ([mips_sim/hazard_unit.py]):::coreChild
Pipe --> PR([mips_sim/pipeline_regs.py]):::coreChild
Pipe --> UN([mips_sim/units.py]):::coreChild
Pipe --> TB([tb.py and run.py]):::coreChild
Pipe --> PM([mem/ and tests/]):::coreChild
```

---

##  System Architecture & Datapath

### Single-Cycle

The simulator is built with a highly modular design. The following flowchart maps out the data flow from memory initialization through the processor's main execution loop.

```mermaid
flowchart TB

%% =================================
%% COLOR SYSTEM
%% =================================
classDef stage fill:#3b82f6,stroke:#ffffff,stroke-width:2px,color:#ffffff
classDef compute fill:#8b5cf6,stroke:#ffffff,stroke-width:2px,color:#ffffff
classDef control fill:#10b981,stroke:#ffffff,stroke-width:2px,color:#ffffff
classDef memory fill:#f97317,stroke:#ffffff,stroke-width:2px,color:#ffffff

%% dull helper operation boxes
classDef signal fill:#f8fafc,stroke:#e5e7eb,stroke-width:1px,color:#9ca3af

%% =================================
%% MAIN FLOW (ROUNDED RECTANGLES)
%% =================================
PC([Program Counter]):::control

Fetch([Fetch Stage]):::stage
Decode([Decode Stage]):::stage
Execute([Execute Stage]):::stage
MemAccess([Memory Access]):::stage
WriteBack([Write Back]):::stage
ReadWrite([Read / Write]):::stage

ALU([ALU + Sign Extend]):::compute


%% =================================
%% MEMORY (CYLINDERS)
%% =================================
INST[(Instruction Memory)]:::memory
DATA[(Data Memory)]:::memory
REG[(Register File Output)]:::memory


%% =================================
%% OPERATION BOXES (DULL COLORS)
%% =================================
ReadInstr([Reads Instruction]):::signal
MathLogic([Math & Logic]):::signal



%% =================================
%% PIPELINE FLOW
%% =================================
PC --> Fetch
Fetch --> Decode
Decode --> Execute
Execute --> MemAccess
MemAccess --> WriteBack


%% =================================
%% INTERACTIONS
%% =================================
Fetch -.-> ReadInstr -.-> INST
Execute -.-> MathLogic -.-> ALU
MemAccess --> ReadWrite --> DATA
WriteBack --> REG
```

### Pipelined

Five instructions can be in flight at once, one in each stage. A hazard unit decides when to forward a value and when to stall.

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

- **Data hazards:** results are forwarded from Memory and Write Back to Execute.
- **Load-use hazards:** an instruction that needs the result of the `lw` right before it stalls for one cycle.
- **Branches:** `beq` is decided in Decode. It stalls until its registers are ready, and a taken branch flushes one instruction.
- **Jumps:** `j` is also decided in Decode, with the same flush.

Supported instructions: `add`, `sub`, `and`, `or`, `slt`, `addi`, `lw`, `sw`, `beq`, `j`.

In the original Verilog, a stalled branch that looks taken can be lost. This version gives the stall priority over the flush.

##  Supported Algorithmic Workloads
The workloads below were written for the single-cycle simulator.
As part of this project, we implemented three core algorithmic programs in MIPS assembly language:

### Binary Search:
Utilizes a divide-and-conquer approach to efficiently locate the exact index of a target integer (k) within a sorted sequence of n integers, significantly reducing time complexity compared to linear methods.

### Median and Average Calculator:
Analyzes a sequence of integers to compute both the arithmetic mean and the statistical middle of the dataset, handling the necessary logic required for accurate whole-number results.

### Partition Function:
Implements a standard array partitioning algorithm, a core component of QuickSort. It selects a pivot element and rearranges the given sequence so that all values smaller than the pivot precede it, returning the pivot's correct sorted index.

##  How to Run the Simulator

Steps 1 to 3 are for the single-cycle simulator.

### Memory Initialization State

Before the cycles begin, the simulator automatically handles the memory translation from 32-bit MARS output to 8-bit byte-addressable RAM.

```mermaid
stateDiagram-v2

%% ===== STATES (ALL COLORED BLOCKS) =====
state "32-bit Input Received from MARS" as Input
state "processor.py boots" as Boot
state "MemoryBuilder" as Builder
state "Splits strings into 8-bit chunks" as Split
state "ByteAddressableRAM" as RAM
state "Execution begins" as Exec
state "ReadyState" as Ready

%% ===== FLOW =====
[*] --> Input
Input --> Boot
Boot --> Builder
Builder --> Split
Split --> RAM
RAM --> Exec
Exec --> Ready
Ready --> [*]

%% ===== ALTERNATING COLOR PALETTE =====
%% Blue (dark)
style Input fill:#2563eb,stroke:#ffffff,stroke-width:2px,color:#ffffff

%% Teal (light)
style Boot fill:#99f6e4,stroke:#ffffff,stroke-width:2px,color:#042f2e

%% Purple (dark)
style Builder fill:#7c3aed,stroke:#ffffff,stroke-width:2px,color:#ffffff

%% Orange (light)
style Split fill:#fdba74,stroke:#ffffff,stroke-width:2px,color:#7c2d12

%% Blue (dark)
style RAM fill:#1d4ed8,stroke:#ffffff,stroke-width:2px,color:#ffffff

%% Green (light)
style Exec fill:#86efac,stroke:#ffffff,stroke-width:2px,color:#064e3b

%% Indigo (dark)
style Ready fill:#4338ca,stroke:#ffffff,stroke-width:2px,color:#ffffff
```

### 1. Load Your Binaries

To execute a new MIPS program, use the copy-paste method to load your machine code into the simulator:

Copy the 32-bit instruction binary from your program and paste it into Instructions.txt.

Copy the 32-bit data binary and paste it into Data.txt

### 2. Execute the Datapath

Open your terminal, navigate to the project directory, and initialize the main processor loop:

```bash
python processor.py
```

### 3. Verify Execution State

Upon encountering a halt loop or a syscall 10, the simulator will safely exit and dump the final processor state:

Check Register.txt for final register values

**At the end of every single clock cycle, the processor's active register state is instantly synced and saved to `Register.txt` and, 

data is instantly synced and saved to `memory_data.txt` for accurate cycle-by-cycle debugging.**

Check memory_data.txt for any variables or arrays written back to RAM via sw instructions.


### Running the Pipelined Simulator

Needs Python 3.8 or newer.

```bash
cd pipelined
python3 tb.py
```

A successful run ends with `Simulation succeeded`, meaning the test program wrote `7` to address `84`.

```bash
python3 tb.py --trace          # show all five stages every cycle
python3 run.py mem/forward.dat # run a small program and print registers
python3 -m unittest -v         # run the tests
```

Programs are text files with one hex instruction per line. Examples are in `pipelined/mem/`.



<div align="center">
  <p><i>It’s exactly like a real MIPS processor, except it runs at the blazing fast speed of a Python while loop.</i></p>
</div>



