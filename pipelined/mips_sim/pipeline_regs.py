"""One class per pipeline register. A new instance is an empty bubble."""

from dataclasses import dataclass


@dataclass
class IF_ID:
    instr: int = 0
    pcplus4: int = 0


@dataclass
class ID_EX:
    regwrite: int = 0
    memtoreg: int = 0
    memwrite: int = 0
    alusrc: int = 0
    regdst: int = 0
    alucontrol: int = 0
    rd1: int = 0
    rd2: int = 0
    signimm: int = 0
    rs: int = 0
    rt: int = 0
    rd: int = 0
    instr: int = 0  # only used by the trace


@dataclass
class EX_MEM:
    regwrite: int = 0
    memtoreg: int = 0
    memwrite: int = 0
    aluout: int = 0
    writedata: int = 0
    writereg: int = 0
    instr: int = 0  # only used by the trace


@dataclass
class MEM_WB:
    regwrite: int = 0
    memtoreg: int = 0
    aluout: int = 0
    readdata: int = 0
    writereg: int = 0
    instr: int = 0  # only used by the trace
