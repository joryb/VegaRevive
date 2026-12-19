"""Read two CU mask fields on the two identified idle stock Vega10 boards."""
import json
import os
import platform
import struct
from pathlib import Path

BOARDS = {
    "0000:03:00.0": ("0x06", "113-D0513500-S00"),
    "0000:06:00.0": ("0x00", "113-D0513300-C104"),
}


def check_board(bdf):
    revision, version = BOARDS[bdf]
    pci = Path("/sys/bus/pci/devices") / bdf
    required = {
        "vendor": "0x1002", "device": "0x6860", "subsystem_device": "0x0c35",
        "revision": revision, "vbios_version": version, "gpu_busy_percent": "0",
    }
    if (pci / "driver").resolve(strict=True).name != "amdgpu":
        raise RuntimeError(f"{bdf} driver mismatch")
    for name, expected in required.items():
        if (pci / name).read_text().strip() != expected:
            raise RuntimeError(f"{bdf} unexpected {name}")


def read_engine(fd, engine):
    # Linux v6.8 amdgpu_debugfs_process_reg_op, GRBM banked read with PM lock.
    # Select SE, shader array 0 and all instances. Offset is in bytes.
    select = (1 << 62) | (0x3ff << 44) | (engine << 24) | (1 << 23)
    # Vega10 GC base 0x2000 plus adjacent dword indices 0x26f and 0x270.
    pair = os.pread(fd, 8, select | (0x226f * 4))
    cc, user = struct.unpack("<II", pair)
    active = 0xffff ^ ((cc | user) >> 16)
    return {
        "engine": engine, "cc_raw": f"{cc:#010x}", "user_raw": f"{user:#010x}",
        "cc_inactive": f"{cc >> 16:#06x}", "user_inactive": f"{user >> 16:#06x}",
        "active": f"{active:#06x}", "count": active.bit_count(),
    }


def main():
    if platform.release() != "6.8.0-155-generic":
        raise RuntimeError("Recheck the debugfs ABI for this kernel before use")
    result = {}
    for bdf in BOARDS:
        check_board(bdf)
        path = Path("/sys/kernel/debug/dri") / bdf / "amdgpu_regs"
        with path.open("rb", buffering=0) as regs:
            rows = [read_engine(regs.fileno(), i) for i in range(4)]
        result[bdf] = {"engines": rows, "total": sum(r["count"] for r in rows)}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
