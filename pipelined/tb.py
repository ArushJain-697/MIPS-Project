"""Testbench: passes when the program stores 7 to address 84.

    python tb.py            # result only
    python tb.py --trace    # also show all five stages every cycle
"""

import os
import sys

from mips_sim import PipelinedMIPS

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    show_trace = "--trace" in sys.argv
    cpu = PipelinedMIPS(os.path.join(HERE, "mem", "memfile.dat"))
    for _ in range(1000):
        store = cpu.step()
        if show_trace:
            print(cpu.trace)
        if store:
            address, data = store
            print(f"Store: Addr={address:08x}, Data={data:08x}")
            if address == 84 and data == 7:
                print("Simulation succeeded")
                return 0
    print("Simulation timeout!")
    return 1


if __name__ == "__main__":
    sys.exit(main())
