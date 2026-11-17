"""5-stage pipeline: F, D, E, M, W.

No hazard handling yet, so a program needs nops between dependent instructions.
"""

from .units import RegFile, alu, aludec, maindec, signext

NOP = 0


class PipelinedMIPS:
    def __init__(self, program):
        self.program = list(program)
        self.rf = RegFile()
        self.pc = 0
        self.ifid = NOP
        self.idex = None   # (controls, alucontrol, rd1, rd2, signimm, rt, rd)
        self.exmem = None  # (regwrite, result, writereg)
        self.memwb = None

    def step(self):
        """Advance one clock cycle."""
        # Writeback goes first, so Decode can read the value in the same cycle
        if self.memwb:
            regwrite, result, writereg = self.memwb
            if regwrite:
                self.rf.write(writereg, result)

        # Fetch
        index = self.pc >> 2
        instr = self.program[index] if index < len(self.program) else NOP

        # Decode
        d = self.ifid
        rs, rt, rd = (d >> 21) & 0x1F, (d >> 16) & 0x1F, (d >> 11) & 0x1F
        ctrl = maindec(d >> 26)
        decoded = (ctrl, aludec(d & 0x3F, ctrl.aluop),
                   self.rf.read(rs), self.rf.read(rt), signext(d), rt, rd)

        # Execute
        executed = None
        if self.idex:
            c, alucontrol, rd1, rd2, signimm, e_rt, e_rd = self.idex
            srcb = signimm if c.alusrc else rd2
            executed = (c.regwrite, alu(rd1, srcb, alucontrol),
                        e_rd if c.regdst else e_rt)

        # Clock edge: everything moves one stage forward
        self.memwb = self.exmem
        self.exmem = executed
        self.idex = decoded
        self.ifid = instr
        self.pc += 4

    def run(self, cycles=None):
        # 4 extra cycles drain the pipeline
        for _ in range(cycles or len(self.program) + 4):
            self.step()
