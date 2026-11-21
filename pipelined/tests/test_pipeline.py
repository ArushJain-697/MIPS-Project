"""Compares the pipeline with a simple one-instruction-at-a-time interpreter.

Run from the pipelined folder:  python3 -m unittest -v
"""

import os
import tempfile
import unittest

from mips_sim import PipelinedMIPS
from mips_sim.asm import add, addi, and_, beq, j, lw, or_, slt, sub, sw
from mips_sim.units import signext, u32

MEMFILE = os.path.join(os.path.dirname(__file__), "..", "mem", "memfile.dat")
HALT = beq(0, 0, -1)
ALU = {0x20: lambda a, b: u32(a + b), 0x22: lambda a, b: u32(a - b),
       0x24: lambda a, b: a & b, 0x25: lambda a, b: a | b,
       0x2A: lambda a, b: u32(a - b) >> 31}


def reference_run(words, steps=200):
    reg, mem, pc = [0] * 32, {}, 0
    for _ in range(steps):
        if pc >> 2 >= len(words):
            break
        ins = words[pc >> 2]
        op, rs, rt, rd = ins >> 26, (ins >> 21) & 31, (ins >> 16) & 31, (ins >> 11) & 31
        imm = signext(ins)
        address = u32(reg[rs] + imm) >> 2
        next_pc = pc + 4
        if op == 0 and rd:
            reg[rd] = ALU[ins & 0x3F](reg[rs], reg[rt])
        elif op == 0x08 and rt:
            reg[rt] = u32(reg[rs] + imm)
        elif op == 0x23 and rt:
            reg[rt] = mem.get(address, 0)
        elif op == 0x2B:
            mem[address] = reg[rt]
        elif op == 0x04 and reg[rs] == reg[rt]:
            next_pc = u32(pc + 4 + (imm << 2))
        elif op == 0x02:
            next_pc = (ins & 0x3FFFFFF) << 2
        if next_pc == pc:  # halt loop
            break
        pc = next_pc
    return reg, mem


def pipeline_run(words, cycles=200):
    with tempfile.NamedTemporaryFile("w", suffix=".dat", delete=False) as f:
        f.write("".join(f"{w:08x}\n" for w in words))
    try:
        cpu = PipelinedMIPS(f.name)
    finally:
        os.unlink(f.name)
    for _ in range(cycles):
        cpu.step()
    return cpu


class PipelineTests(unittest.TestCase):
    def check(self, words):
        cpu = pipeline_run(words)
        reg, mem = reference_run(words)
        self.assertEqual(cpu.rf.rf[1:], reg[1:])
        for index, value in mem.items():
            self.assertEqual(cpu.dmem.ram[index], value)

    def test_forwarding_and_alu(self):
        self.check([addi(1, 0, 5), addi(2, 1, 7), add(3, 1, 2), sub(4, 3, 1),
                    and_(5, 4, 3), or_(6, 5, 1), slt(7, 1, 6), sw(7, 8, 0), HALT])

    def test_load_use(self):
        self.check([addi(1, 0, 40), sw(1, 0, 0), lw(2, 0, 0), add(3, 2, 2), HALT])

    def test_branch_and_jump(self):
        self.check([addi(1, 0, 3), addi(2, 0, 3), beq(1, 2, 1), addi(5, 0, 99),
                    j(24), addi(6, 0, 99), addi(7, 0, 1), HALT])

    def test_stalled_branch_is_not_lost(self):
        # beq right after the lw it depends on
        self.check([addi(1, 0, 5), lw(6, 0, 0), beq(6, 0, 1), addi(7, 0, 1), HALT])

    def test_textbook_program(self):
        with open(MEMFILE) as f:
            words = [int(line, 16) for line in f.read().split()]
        cpu = pipeline_run(words, cycles=23)
        self.assertEqual(cpu.dmem.ram[20], 7)  # address 80
        self.assertEqual(cpu.dmem.ram[21], 7)  # address 84


if __name__ == "__main__":
    unittest.main()
