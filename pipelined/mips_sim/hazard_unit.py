"""Hazard detection. So far: forwarding into Execute."""


def forward_execute(reg, writereg_m, regwrite_m, writereg_w, regwrite_w):
    """Select for an ALU operand:
    0b00 = register file, 0b01 = from Writeback, 0b10 = from Memory.
    Memory wins because its value is newer.
    """
    if reg != 0 and reg == writereg_m and regwrite_m:
        return 0b10
    if reg != 0 and reg == writereg_w and regwrite_w:
        return 0b01
    return 0b00
