"""5-stage pipeline: F, D, E, M, W.

Results are forwarded from Memory and Writeback to Execute. An instruction that
uses the result of the lw right before it is stalled for one cycle.
"""

from .hazard_unit import forward_execute, load_use_stall
from .pipeline_regs import EX_MEM, ID_EX, IF_ID, MEM_WB
from .units import DMem, IMem, RegFile, alu, aludec, maindec, signext


class PipelinedMIPS:
    def __init__(self, memfile):
        self.imem = IMem(memfile)
        self.rf = RegFile()
        self.dmem = DMem()
        self.pc = 0
        self.ifid = IF_ID()
        self.idex = ID_EX()
        self.exmem = EX_MEM()
        self.memwb = MEM_WB()

    def step(self):
        """Advance one clock cycle."""
        d, e, m, w = self.ifid, self.idex, self.exmem, self.memwb

        # Writeback goes first, so Decode can read the value in the same cycle
        result = w.readdata if w.memtoreg else w.aluout
        if w.regwrite:
            self.rf.write(w.writereg, result)

        # Fetch
        instr = self.imem.read(self.pc)

        # Decode
        rs = (d.instr >> 21) & 0x1F
        rt = (d.instr >> 16) & 0x1F
        rd = (d.instr >> 11) & 0x1F
        ctrl = maindec(d.instr >> 26)
        alucontrol = aludec(d.instr & 0x3F, ctrl.aluop)
        decoded = ID_EX(ctrl.regwrite, ctrl.memtoreg, ctrl.memwrite, ctrl.alusrc, ctrl.regdst, alucontrol,
                        self.rf.read(rs), self.rf.read(rt),
                        signext(d.instr), rs, rt, rd)

        stall = load_use_stall(rs, rt, e.rt, e.memtoreg)

        # Execute
        srca, writedata = [
            {0b00: value, 0b01: result, 0b10: m.aluout}[forward_execute(
                reg, m.writereg, m.regwrite, w.writereg, w.regwrite)]
            for reg, value in ((e.rs, e.rd1), (e.rt, e.rd2))
        ]
        srcb = e.signimm if e.alusrc else writedata
        aluout = alu(srca, srcb, e.alucontrol)
        writereg = e.rd if e.regdst else e.rt

        # Memory
        readdata = self.dmem.read(m.aluout)

        # Clock edge: store to memory, then everything moves one stage forward
        if m.memwrite:
            self.dmem.write(m.aluout, m.writedata)
        self.memwb = MEM_WB(m.regwrite, m.memtoreg, m.aluout, readdata,
                            m.writereg)
        self.exmem = EX_MEM(e.regwrite, e.memtoreg, e.memwrite, aluout,
                            writedata, writereg)
        if stall:
            self.idex = ID_EX()  # bubble; Fetch and Decode hold
        else:
            self.idex = decoded
            self.ifid = IF_ID(instr)
            self.pc += 4

    def run(self, cycles=None):
        # Room for one stall per instruction, plus 4 cycles to drain
        for _ in range(cycles or 2 * self.imem.loaded + 4):
            self.step()
