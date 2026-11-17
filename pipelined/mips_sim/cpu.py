"""5-stage pipeline: F, D, E, M, W.

No hazard handling yet, so a program needs nops between dependent instructions.
"""

from .pipeline_regs import EX_MEM, ID_EX, IF_ID, MEM_WB
from .units import DMem, RegFile, alu, aludec, maindec, signext

NOP = 0


class PipelinedMIPS:
    def __init__(self, program):
        self.program = list(program)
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
        if w.regwrite:
            result = w.readdata if w.memtoreg else w.aluout
            self.rf.write(w.writereg, result)

        # Fetch
        index = self.pc >> 2
        instr = self.program[index] if index < len(self.program) else NOP

        # Decode
        rs = (d.instr >> 21) & 0x1F
        rt = (d.instr >> 16) & 0x1F
        rd = (d.instr >> 11) & 0x1F
        ctrl = maindec(d.instr >> 26)
        alucontrol = aludec(d.instr & 0x3F, ctrl.aluop)
        decoded = ID_EX(ctrl.regwrite, ctrl.memtoreg, ctrl.memwrite, ctrl.alusrc, ctrl.regdst, alucontrol,
                        self.rf.read(rs), self.rf.read(rt),
                        signext(d.instr), rt, rd)

        # Execute
        srcb = e.signimm if e.alusrc else e.rd2
        aluout = alu(e.rd1, srcb, e.alucontrol)
        writereg = e.rd if e.regdst else e.rt

        # Memory
        readdata = self.dmem.read(m.aluout)

        # Clock edge: store to memory, then everything moves one stage forward
        if m.memwrite:
            self.dmem.write(m.aluout, m.writedata)
        self.memwb = MEM_WB(m.regwrite, m.memtoreg, m.aluout, readdata,
                            m.writereg)
        self.exmem = EX_MEM(e.regwrite, e.memtoreg, e.memwrite, aluout,
                            e.rd2, writereg)
        self.idex = decoded
        self.ifid = IF_ID(instr)
        self.pc += 4

    def run(self, cycles=None):
        # 4 extra cycles drain the pipeline
        for _ in range(cycles or len(self.program) + 4):
            self.step()
