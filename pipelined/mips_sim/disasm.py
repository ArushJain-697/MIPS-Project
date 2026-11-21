"""Tiny disassembler for the supported subset, used in traces."""

from .units import signext, to_signed

_R = {0b100000: "add", 0b100010: "sub", 0b100100: "and",
      0b100101: "or", 0b101010: "slt"}


def disasm(instr: int) -> str:
    if instr == 0:
        return "nop"
    op = instr >> 26
    rs = (instr >> 21) & 0x1F
    rt = (instr >> 16) & 0x1F
    rd = (instr >> 11) & 0x1F
    imm = to_signed(signext(instr & 0xFFFF))
    if op == 0:
        name = _R.get(instr & 0x3F, f"r?{instr & 0x3F:#x}")
        return f"{name} ${rd}, ${rs}, ${rt}"
    if op == 0b100011:
        return f"lw ${rt}, {imm}(${rs})"
    if op == 0b101011:
        return f"sw ${rt}, {imm}(${rs})"
    if op == 0b000100:
        return f"beq ${rs}, ${rt}, {imm}"
    if op == 0b001000:
        return f"addi ${rt}, ${rs}, {imm}"
    if op == 0b000010:
        return f"j {(instr & 0x3FFFFFF) << 2:#x}"
    return f"??? {instr:08x}"
