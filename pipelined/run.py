import os
import sys

from mips_sim import PipelinedMIPS

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "mem", "basic.dat")

cpu = PipelinedMIPS(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
cpu.dmem.write(16, 99)  # data for the lw in basic.dat
cpu.run()

for reg in range(2, 10):
    print(f"${reg} = {cpu.rf.read(reg)}")
print(f"mem[20] = {cpu.dmem.read(20)}")
