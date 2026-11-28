"""Check that PYNQ can allocate DMA buffers (CMA via XRT/zocl).

Run through the PYNQ environment wrapper (it uses sudo itself):
    tools/run_pynq.sh tools/alloc_test.py [overlay.bit]

With no argument it loads ~/step05/linear_layer_accel.bit if present, so the
XRT device is set up the same way as for kr260intro step 05.
Prints CMA numbers, the exact exception on any failure, and the largest
single buffer that could be allocated. Exit code 0 if a 1 MB and a 16 MB
buffer both work.
"""
import os
import sys
import traceback

import numpy as np


def cma():
    out = {}
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("Cma"):
                key, val = line.split(":")
                out[key] = int(val.split()[0]) // 1024  # MB
    return out


def try_alloc(mb):
    from pynq import allocate
    n = mb * 1024 * 1024 // 4
    try:
        buf = allocate(shape=(n,), dtype=np.uint32)
    except Exception as e:  # report the exact failure, that's the point
        print(f"  {mb:4d} MB: FAIL {type(e).__name__}: {e}")
        return False
    try:
        pattern = np.arange(n, dtype=np.uint32) ^ 0xA5A5A5A5
        buf[:] = pattern
        buf.flush()
        buf.invalidate()
        ok = np.array_equal(buf, pattern)
        print(f"  {mb:4d} MB: {'ok  ' if ok else 'DATA MISMATCH'} "
              f"phys=0x{buf.physical_address:x}  CmaFree={cma().get('CmaFree')} MB")
        return ok
    finally:
        buf.freebuffer()


def main():
    print("CMA before:", cma(), "(MB)")
    try:
        from pynq import Overlay
        bit = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~" + os.environ.get("SUDO_USER", "") + "/step05/linear_layer_accel.bit")
        if os.path.exists(bit):
            Overlay(bit)
            print("Overlay loaded:", bit)
        else:
            print("No overlay loaded (not found):", bit)
    except Exception:
        print("Overlay load FAILED:")
        traceback.print_exc()

    print("Allocations (each freed before the next):")
    results = {}
    largest = 0
    for mb in (1, 4, 16, 64, 128, 256, 512, 768):
        results[mb] = try_alloc(mb)
        if not results[mb]:
            break
        largest = mb
    print("Largest single buffer:", largest, "MB")
    print("CMA after:", cma(), "(MB)")

    passed = results.get(1) and results.get(16)
    print("ALLOC TEST", "PASS" if passed else "FAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
