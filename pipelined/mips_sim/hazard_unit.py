"""Hazard detection. So far: forwarding from Memory into Execute."""


def forward_execute(reg, writereg_m, regwrite_m):
    """Select for an ALU operand: 0b00 = register file, 0b10 = from Memory."""
    if reg != 0 and reg == writereg_m and regwrite_m:
        return 0b10
    return 0b00
