"""Combinational and storage building blocks.

Each function/class mirrors one Verilog module from rtl/:
alu.v, aludec.v, maindec.v, signext.v, sl2.v, regfile.v, imem.v, dmem.v
"""

from dataclasses import dataclass

MASK32 = 0xFFFFFFFF


def u32(x: int) -> int:
    return x & MASK32


def to_signed(x: int) -> int:
    x = u32(x)
    return x - (1 << 32) if x & 0x80000000 else x


# ---------------------------------------------------------------- alu.v
def alu(srca: int, srcb: int, alucontrol: int) -> int:
    if alucontrol == 0b000:
        return srca & srcb
    if alucontrol == 0b001:
        return srca | srcb
    if alucontrol == 0b010:
        return u32(srca + srcb)
    if alucontrol == 0b100:
        return srca & u32(~srcb)
    if alucontrol == 0b101:
        return srca | u32(~srcb)
    if alucontrol == 0b110:
        return u32(srca - srcb)
    if alucontrol == 0b111:
        # Same as the RTL: sign bit of (srca - srcb), ignoring overflow.
        return u32(srca - srcb) >> 31
    return 0  # 3'b011 is unused ("don't care") in the RTL


# ---------------------------------------------------------------- aludec.v
_FUNCT = {
    0b100000: 0b010,  # add
    0b100010: 0b110,  # sub
    0b100100: 0b000,  # and
    0b100101: 0b001,  # or
    0b101010: 0b111,  # slt
}


def aludec(funct: int, aluop: int) -> int:
    if aluop == 0b00:
        return 0b010  # add (lw/sw/addi)
    if aluop == 0b01:
        return 0b110  # sub (beq)
    # Unknown funct is 3'bxxx in the RTL; 0 here. funct 0 is `nop` (sll $0,$0,0),
    # which writes to $0 and so has no visible effect either way.
    return _FUNCT.get(funct, 0b000)


# ---------------------------------------------------------------- maindec.v
@dataclass(frozen=True)
class Controls:
    regwrite: int = 0
    regdst: int = 0
    alusrc: int = 0
    branch: int = 0
    memwrite: int = 0
    memtoreg: int = 0
    jump: int = 0
    aluop: int = 0


def _ctrl(bits: str) -> Controls:
    # bits = {regwrite, regdst, alusrc, branch, memwrite, memtoreg, jump, aluop[1:0]}
    b = [int(c) for c in bits]
    return Controls(*b[:7], aluop=(b[7] << 1) | b[8])


_MAINDEC = {
    0b000000: _ctrl("110000010"),  # R-type
    0b100011: _ctrl("101001000"),  # lw
    0b101011: _ctrl("001010000"),  # sw
    0b000100: _ctrl("000100001"),  # beq
    0b001000: _ctrl("101000000"),  # addi
    0b000010: _ctrl("000000100"),  # j
}


def maindec(op: int) -> Controls:
    # Unsupported opcodes are 9'bx in the RTL; treated as a bubble here.
    return _MAINDEC.get(op, Controls())


# ---------------------------------------------------------------- signext.v / sl2.v
def signext(a16: int) -> int:
    a16 &= 0xFFFF
    return a16 | 0xFFFF0000 if a16 & 0x8000 else a16


def sl2(a: int) -> int:
    return u32(a << 2)


# ---------------------------------------------------------------- regfile.v
class RegFile:
    """32 x 32-bit registers. Written on the falling clock edge, so a value
    written back in WB is visible to the instruction in Decode the same cycle."""

    def __init__(self):
        self.rf = [0] * 32

    def read(self, ra: int) -> int:
        return self.rf[ra] if ra != 0 else 0

    def write(self, wa: int, wd: int) -> None:
        self.rf[wa] = u32(wd)


# ---------------------------------------------------------------- imem.v
class IMem:
    """64-word instruction ROM, addressed by pc[7:2]."""

    SIZE = 64

    def __init__(self, path: str):
        self.ram = [0] * self.SIZE
        with open(path) as f:
            words = [ln.split("//")[0].strip() for ln in f]
        words = [w for w in words if w]
        if len(words) > self.SIZE:
            raise ValueError(f"{path}: {len(words)} words, imem holds {self.SIZE}")
        for i, w in enumerate(words):
            self.ram[i] = int(w, 16)
        self.loaded = len(words)

    def read(self, pc: int) -> int:
        return self.ram[(pc >> 2) & 0x3F]


# ---------------------------------------------------------------- dmem.v
class DMem:
    """64-word data RAM, word addressed by a[31:2]. Read is combinational,
    write happens on the rising edge."""

    SIZE = 64

    def __init__(self):
        self.ram = [0] * self.SIZE

    def read(self, a: int) -> int:
        i = a >> 2
        return self.ram[i] if i < self.SIZE else 0

    def write(self, a: int, wd: int) -> None:
        i = a >> 2
        if i < self.SIZE:
            self.ram[i] = u32(wd)
