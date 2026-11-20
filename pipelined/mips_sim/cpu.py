"""5-stage pipeline: F, D, E, M, W.

Results are forwarded from Memory to Execute. A value that is two instructions
old still needs a nop (no forwarding from Writeback yet).
"""

from .hazard_unit import forward_execute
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
        if w.regwrite:
            result = w.readdata if w.memtoreg else w.aluout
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

        # Execute
        srca, writedata = e.rd1, e.rd2
        if forward_execute(e.rs, m.writereg, m.regwrite):
            srca = m.aluout
        if forward_execute(e.rt, m.writereg, m.regwrite):
            writedata = m.aluout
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
        self.idex = decoded
        self.ifid = IF_ID(instr)
        self.pc += 4

    def run(self, cycles=None):
        # 4 extra cycles drain the pipeline
        for _ in range(cycles or self.imem.loaded + 4):
            self.step()
