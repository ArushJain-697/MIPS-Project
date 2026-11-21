"""5-stage pipeline: F, D, E, M, W.

Results are forwarded from Memory and Writeback to Execute. An instruction that
uses the result of the lw right before it is stalled for one cycle. beq is
decided in Decode: it takes values forwarded from Memory, and stalls while one
is still in Execute or being loaded. j is also decided in Decode.
"""

from .disasm import disasm
from .hazard_unit import (branch_stall, forward_decode, forward_execute,
                          load_use_stall)
from .pipeline_regs import EX_MEM, ID_EX, IF_ID, MEM_WB
from .units import DMem, IMem, RegFile, alu, aludec, maindec, signext, sl2, u32


class PipelinedMIPS:
    def __init__(self, memfile):
        self.imem = IMem(memfile)
        self.rf = RegFile()
        self.dmem = DMem()
        self.pc = 0
        self.cycle = 0
        self.trace = ""  # one line describing the latest cycle
        self.ifid = IF_ID()
        self.idex = ID_EX()
        self.exmem = EX_MEM()
        self.memwb = MEM_WB()

    def step(self):
        """Advance one clock cycle.

        Returns (address, data) if this cycle stored to memory, else None.
        """
        d, e, m, w = self.ifid, self.idex, self.exmem, self.memwb

        # Writeback goes first, so Decode can read the value in the same cycle
        result = w.readdata if w.memtoreg else w.aluout
        if w.regwrite:
            self.rf.write(w.writereg, result)

        # Fetch
        instr = self.imem.read(self.pc)
        pcplus4 = u32(self.pc + 4)

        # Decode
        rs = (d.instr >> 21) & 0x1F
        rt = (d.instr >> 16) & 0x1F
        rd = (d.instr >> 11) & 0x1F
        ctrl = maindec(d.instr >> 26)
        alucontrol = aludec(d.instr & 0x3F, ctrl.aluop)
        decoded = ID_EX(ctrl.regwrite, ctrl.memtoreg, ctrl.memwrite, ctrl.alusrc, ctrl.regdst, alucontrol,
                        self.rf.read(rs), self.rf.read(rt),
                        signext(d.instr), rs, rt, rd, d.instr)

        # Branch: compare and compute the target here, in Decode
        a, b = [
            m.aluout if forward_decode(reg, m.writereg, m.regwrite)
            else self.rf.read(reg)
            for reg in (rs, rt)
        ]
        taken = ctrl.branch and a == b
        target = u32(d.pcplus4 + sl2(signext(d.instr)))
        if ctrl.jump:
            target = (d.pcplus4 & 0xF0000000) | ((d.instr & 0x3FFFFFF) << 2)
        redirect = taken or ctrl.jump

        writereg = e.rd if e.regdst else e.rt  # needed by the hazard check
        stall = (load_use_stall(rs, rt, e.rt, e.memtoreg)
                 or branch_stall(rs, rt, ctrl.branch, writereg, e.regwrite,
                                 m.writereg, m.memtoreg))

        # Execute
        srca, writedata = [
            {0b00: value, 0b01: result, 0b10: m.aluout}[forward_execute(
                reg, m.writereg, m.regwrite, w.writereg, w.regwrite)]
            for reg, value in ((e.rs, e.rd1), (e.rt, e.rd2))
        ]
        srcb = e.signimm if e.alusrc else writedata
        aluout = alu(srca, srcb, e.alucontrol)

        # Memory
        readdata = self.dmem.read(m.aluout)

        stages = zip("FDEMW", (instr, d.instr, e.instr, m.instr, w.instr))
        flags = [name for name, on in (("STALL", stall), ("TAKEN", taken and not stall),
                                       ("JUMP", ctrl.jump)) if on]
        self.trace = (f"{self.cycle:>3} pc={self.pc:08x} "
                      + "".join(f"| {s} {disasm(i):<18}" for s, i in stages)
                      + "| " + " ".join(flags))
        self.cycle += 1

        # Clock edge: store to memory, then everything moves one stage forward
        if m.memwrite:
            self.dmem.write(m.aluout, m.writedata)
        self.memwb = MEM_WB(m.regwrite, m.memtoreg, m.aluout, readdata,
                            m.writereg, m.instr)
        self.exmem = EX_MEM(e.regwrite, e.memtoreg, e.memwrite, aluout,
                            writedata, writereg, e.instr)
        self.idex = ID_EX() if stall else decoded  # bubble on a stall
        # On a stall, Fetch and Decode hold, even if the branch looks taken: its
        # registers are not ready yet, so it is checked again next cycle
        if not stall:
            # a beq/j that goes elsewhere flushes the instruction behind it
            self.ifid = IF_ID() if redirect else IF_ID(instr, pcplus4)
            self.pc = target if redirect else pcplus4

        return (m.aluout, m.writedata) if m.memwrite else None

    def run(self, cycles=None):
        # Room for one stall per instruction, plus 4 cycles to drain
        for _ in range(cycles or 2 * self.imem.loaded + 4):
            self.step()
