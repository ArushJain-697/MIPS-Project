from mips_sim import PipelinedMIPS

PROGRAM = [
    0x20020005,  # addi $2, $0, 5
    0x2003000C,  # addi $3, $0, 12
    0x00000000,  # nop
    0x00000000,  # nop
    0x00432020,  # add  $4, $2, $3
]

cpu = PipelinedMIPS(PROGRAM)
cpu.run()

for reg in (2, 3, 4):
    print(f"${reg} = {cpu.rf.read(reg)}")
