"""Hazard detection. Forwarding into Execute and Decode, and the load-use stall."""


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


def forward_decode(reg, writereg_m, regwrite_m):
    """True if the branch comparator should take this operand from Memory."""
    return reg != 0 and reg == writereg_m and bool(regwrite_m)


def load_use_stall(rs_d, rt_d, rt_e, memtoreg_e):
    """A lw only has its data after Memory, too late to forward to the very
    next instruction, so that one has to wait a cycle."""
    return bool(memtoreg_e) and rt_e in (rs_d, rt_d)
