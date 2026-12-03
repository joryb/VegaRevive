"""Stage and inspect one pinned AMD nightly PyTorch eager-mode candidate."""

import argparse
import ctypes as c
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import sys
import tempfile
from urllib.parse import urlsplit
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from .lab import (DIGEST, HERE, LabError, atomic_json, ensure_outside_repo, gfx900_header,
                  hash_file, run, use_workspace, verify_file)

LOCK = HERE / "therock-torch-eager-lock.json"
TRITON_LOCK = HERE / "therock-triton-lock.json"
ORIGINS = {"nightly.repo.amd.com", "files.pythonhosted.org"}
RESERVE = 1536 * 1024**2
PACKS = {
    "amd-torch-device-gfx900": ("torch/.kpack/torch_gfx900.kpack",),
    "rocm-sdk-device-gfx900": tuple(f"_rocm_sdk_libraries/.kpack/{name}_lib_gfx900.kpack"
                                  for name in ("blas", "fft", "rand", "rccl")),
}


def load_lock():
    spec = json.loads(LOCK.read_text())
    files = spec["packages"]
    if spec["schema"] != 1 or len(files) != len({row["name"] for row in files}):
        raise LabError("unsupported or duplicate Torch package lock entries")
    for row in files:
        if (not re.fullmatch(r"[\w.+-]+\.(whl|tar\.gz)", row["file"], re.ASCII)
                or not DIGEST.fullmatch(row["sha256"])
                or type(row["bytes"]) is not int or not 0 < row["bytes"] <= 512 * 1024**2):
            raise LabError("invalid Torch package lock entry")
        check_url(row["url"])
    return spec


def check_url(url):
    origin = urlsplit(url)
    if origin.scheme != "https" or origin.hostname not in ORIGINS:
        raise LabError("Torch archives require an approved HTTPS origin")


def acquire(row, directory):
    destination = directory / row["file"]
    if not destination.exists():
        if shutil.disk_usage(directory).free < row["bytes"] + RESERVE:
            raise LabError("insufficient free space for the wheel cache and reserve")
        check_url(row["url"])
        with tempfile.TemporaryDirectory(dir=directory) as temporary:
            candidate = Path(temporary) / row["file"]
            with urlopen(row["url"], timeout=30) as source, candidate.open("xb") as output:
                check_url(source.geturl())
                remaining = row["bytes"] + 1
                while remaining and (chunk := source.read(min(1024**2, remaining))):
                    output.write(chunk)
                    remaining -= len(chunk)
            verify_file(candidate, row)
            try:
                os.link(candidate, destination)
            except FileExistsError:
                pass
    verify_file(destination, row)


class ZstdInput(c.Structure):
    _fields_ = [("src", c.c_void_p), ("size", c.c_size_t), ("pos", c.c_size_t)]


class ZstdOutput(c.Structure):
    _fields_ = [("dst", c.c_void_p), ("size", c.c_size_t), ("pos", c.c_size_t)]


def zstd_prefix(compressed):
    lib = c.CDLL("libzstd.so.1")
    lib.ZSTD_createDCtx.restype = c.c_void_p
    lib.ZSTD_freeDCtx.argtypes = (c.c_void_p,)
    lib.ZSTD_decompressStream.argtypes = (c.c_void_p, c.POINTER(ZstdOutput), c.POINTER(ZstdInput))
    lib.ZSTD_decompressStream.restype = c.c_size_t
    lib.ZSTD_isError.argtypes = (c.c_size_t,)
    lib.ZSTD_isError.restype = c.c_uint
    payload = c.create_string_buffer(compressed)
    header = c.create_string_buffer(64)
    incoming = ZstdInput(c.addressof(payload), len(compressed), 0)
    outgoing = ZstdOutput(c.addressof(header), len(header), 0)
    context = lib.ZSTD_createDCtx()
    if not context:
        raise LabError("could not allocate Zstandard decoder")
    try:
        result = lib.ZSTD_decompressStream(context, c.byref(outgoing), c.byref(incoming))
        if lib.ZSTD_isError(result) or outgoing.pos != len(header):
            raise LabError("bounded Zstandard sample did not yield a full ELF header")
        return header.raw
    finally:
        lib.ZSTD_freeDCtx(context)


def inspect_pack(source, length, name):
    """Sample the first code object from a KPAK v1 Zstandard frame."""
    prefix = source.read(72)
    if len(prefix) != 72:
        raise LabError(f"short KPAK header: {name}")
    magic, version, toc = struct.unpack_from("<4sIQ", prefix)
    frames, size = struct.unpack_from("<II", prefix, 64)
    if magic != b"KPAK" or version != 1 or not frames or not size or not 72 + size <= toc < length:
        raise LabError(f"unsupported KPAK layout: {name}")
    compressed = source.read(min(size, 65536))
    if not compressed.startswith(b"\x28\xb5\x2f\xfd"):
        raise LabError(f"unsupported KPAK compression: {name}")
    return {"member": name, "container_version": version, "frames_declared": frames,
            "sampled_frame": 0, "elf": gfx900_header(zstd_prefix(compressed), name)}


def inventory(cache, spec):
    unpacked = 0
    objects = []
    for row in spec["packages"]:
        path = cache / row["file"]
        verify_file(path, row)
        if path.suffix == ".whl":
            with ZipFile(path) as archive:
                unpacked += sum(item.file_size for item in archive.infolist())
                for name in PACKS.get(row["name"], ()):
                    with archive.open(name) as source:
                        objects.append(inspect_pack(source, archive.getinfo(name).file_size, name))
    if len(objects) != sum(map(len, PACKS.values())):
        raise LabError("missing expected gfx900 KPAK samples")
    return {"state": "ARCHITECTURE_VERIFIED", "scope": "one sample header per listed pack",
            "lock_sha256": hash_file(LOCK), "unpacked_wheel_bytes": unpacked, "code_objects": objects}


def probe(python, work, *, bdf=None, hip_index=None):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(work), "TMPDIR": str(work),
           "LC_ALL": "C", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "PYTHONNOUSERSITE": "1"}
    log = work / ("gpu-probe.log" if bdf else "cpu-probe.log")
    # run() appends to logs. Select only records from this invocation.
    start = log.stat().st_size if log.exists() else 0
    cmd = [python, "-I", HERE / "torch_probe.py"]
    if bdf:
        cmd += ["--pci", bdf, "--hip-index", str(hip_index)]
    code = run(cmd, work, log, env, 60, allowed=(0, 1, 2), foreground=True)
    with log.open() as handle:
        handle.seek(start)
        lines = [json.loads(line) for line in handle if line.startswith('{"status":')]
    if len(lines) != 1 or (code, lines[0].get("status")) not in ((0, "PASS"), (1, "FAIL"), (2, "BLOCKED")):
        raise LabError(f"no matching Torch probe report in {log}")
    return lines[0]


def stage(work, cache, spec, checked):
    if (os.geteuid() == 0 or platform.machine() != "x86_64" or sys.version_info[:2] != (3, 12)
            or platform.freedesktop_os_release().get("VERSION_CODENAME") != "noble"):
        raise LabError("stage as a regular user on Ubuntu 24.04 amd64 with Python 3.12")
    if (work / "eager").exists() or shutil.disk_usage(work).free < checked["unpacked_wheel_bytes"] + RESERVE:
        raise LabError("staging already exists or disk reserve is insufficient")
    env = dict(os.environ, TMPDIR=str(work))
    file = work / "install.log"
    run([sys.executable, "-m", "venv", "--without-pip", work / "eager"], work, file, env, 60)
    python = work / "eager" / "bin/python"
    pip = [sys.executable, "-m", "pip", "--python", python, "--isolated", "--disable-pip-version-check",
           "install", "--no-cache-dir", "--no-index", "--no-deps", "--no-compile"]
    wheels = [cache / row["file"] for row in spec["packages"] if row["file"].endswith(".whl")]
    sdist = next(cache / row["file"] for row in spec["packages"] if row["name"] == "rocm")
    run([*pip, *wheels], work, file, env, 900)
    run([*pip, "--no-build-isolation", sdist], work, file, env, 120)
    report = {**checked, "startup": probe(python, work), "excluded": spec["excluded"]}
    atomic_json(work / "report.json", report)
    return report


def add_triton(work, wheel):
    """Resolve the optional dependency in a staged lab for compiler experiments."""
    if os.geteuid() == 0:
        raise LabError("stage as an unprivileged user")
    report = json.loads((work / "report.json").read_text())
    if report["startup"]["status"] != "PASS":
        raise LabError("a verified staged PyTorch workspace is required")
    spec = json.loads(TRITON_LOCK.read_text())
    if wheel.name != spec["file"]:
        raise LabError("wrong Triton wheel version or platform")
    verify_file(wheel, spec)
    with ZipFile(wheel) as archive:
        unpacked = sum(r.file_size for r in archive.infolist())
    if shutil.disk_usage(work).free < unpacked + RESERVE:
        raise LabError("insufficient Triton extraction reserve")
    python = work / "eager/bin/python"
    env = dict(os.environ, TMPDIR=str(work))
    pip = [sys.executable, "-m", "pip", "--python", python, "--isolated",
           "--disable-pip-version-check"]
    log = work / "triton-install.log"
    run([*pip, "install", "--no-cache-dir", "--no-index", "--no-deps", "--no-compile", wheel],
        work, log, env, 600)
    run([*pip, "check"], work, log, env, 30)
    startup = probe(python, work)
    result = {"status": startup["status"], "pip_check": "PASS", "pinned_triton_sha256": spec["sha256"],
              "startup": startup, "gfx900_triton_execution": "NOT_RUN"}
    atomic_json(work / "triton-dependency.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("fetch", "inventory", "stage"):
        child = commands.add_parser(name)
        child.add_argument("cache", type=Path)
        if name == "stage":
            child.add_argument("work", type=Path)
    verify = commands.add_parser("verify")
    verify.add_argument("work", type=Path)
    verify.add_argument("--pci")
    verify.add_argument("--hip-index", type=int)
    triton = commands.add_parser("add-triton")
    triton.add_argument("work", type=Path)
    triton.add_argument("wheel", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "add-triton":
            with use_workspace(args.work) as work:
                report = add_triton(work, args.wheel.resolve())
        elif args.action == "verify":
            work = ensure_outside_repo(args.work)
            if (args.pci is None) != (args.hip_index is None):
                raise LabError("specify both --pci and --hip-index for device validation")
            report = probe(work / "eager/bin/python", work, bdf=args.pci, hip_index=args.hip_index)
        else:
            spec = load_lock()
            cache = ensure_outside_repo(args.cache)
            if args.action == "fetch":
                cache.mkdir(mode=0o700, exist_ok=True)
                for row in spec["packages"]:
                    acquire(row, cache)
            report = inventory(cache, spec)
            if args.action == "stage":
                with use_workspace(args.work, create=True) as work:
                    report = stage(work, cache, spec, report)
        print(json.dumps(report, indent=2, allow_nan=False))
        return {"FAIL": 1, "BLOCKED": 2}.get(report.get("status") or report.get("startup", {}).get("status"), 0)
    except (KeyError, ValueError, OSError, BadZipFile, LabError) as exc:
        parser.exit(2, f"Torch laboratory: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
