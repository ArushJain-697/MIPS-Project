"""Testbench: passes when the program stores 7 to address 84."""

import os
import sys

from mips_sim import PipelinedMIPS

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    cpu = PipelinedMIPS(os.path.join(HERE, "mem", "memfile.dat"))
    for _ in range(1000):
        store = cpu.step()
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
