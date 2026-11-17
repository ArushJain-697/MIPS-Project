from mips_sim import PipelinedMIPS
from mips_sim.asm import add, addi, and_, nop, or_, slt, sub

PROGRAM = [
    addi(2, 0, 5),
    addi(3, 0, 12),
    nop(),
    nop(),
    add(4, 2, 3),
    sub(5, 3, 2),
    and_(6, 2, 3),
    or_(7, 2, 3),
    slt(8, 2, 3),
]

cpu = PipelinedMIPS(PROGRAM)
cpu.run()

for reg in range(2, 9):
    print(f"${reg} = {cpu.rf.read(reg)}")
