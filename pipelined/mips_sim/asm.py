"""Helpers to write test programs without hand-encoding hex."""


def _rtype(funct, rd, rs, rt):
    return (rs << 21) | (rt << 16) | (rd << 11) | funct


def add(rd, rs, rt):
    return _rtype(0x20, rd, rs, rt)


def sub(rd, rs, rt):
    return _rtype(0x22, rd, rs, rt)


def and_(rd, rs, rt):
    return _rtype(0x24, rd, rs, rt)


def or_(rd, rs, rt):
    return _rtype(0x25, rd, rs, rt)


def slt(rd, rs, rt):
    return _rtype(0x2A, rd, rs, rt)


def addi(rt, rs, imm):
    return (0x08 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)


def lw(rt, imm, rs):
    return (0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)


def sw(rt, imm, rs):
    return (0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)


def beq(rs, rt, offset):
    return (0x04 << 26) | (rs << 21) | (rt << 16) | (offset & 0xFFFF)


def j(address):
    return (0x02 << 26) | (address >> 2)


def nop():
    return 0
