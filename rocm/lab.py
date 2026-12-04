"""Stage and build the pinned Noble HIP stack without installing system packages."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import tempfile
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
MARKER = "vegarevive-native-hip-lab-v1\n"
DIGEST = re.compile(r"[0-9a-f]{64}")
ELF_AMDGPU = 224
AMDGPU_HSA = 64
GFX900_MACH = 0x2C  # LLVM BinaryFormat/ELF.h EF_AMDGPU_MACH_AMDGCN_GFX900.


class LabError(RuntimeError):
    pass


def hash_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_file(path, record):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != record["bytes"]:
        raise LabError(f"invalid size or file type: {path.name}")
    if hash_file(path) != record["sha256"]:
        raise LabError(f"SHA-256 mismatch: {path.name}")


def validate_lock(lock):
    if lock.get("schema") != 1 or lock.get("os") != "ubuntu-24.04-amd64":
        raise LabError("unsupported package lock schema or platform")
    profiles, packages = lock["profiles"], lock["packages"]
    if set(profiles) != {"hip", "blas", "hipblas"}:
        raise LabError("unknown package profiles")
    members = profiles["hip"] + profiles["blas"] + profiles["hipblas"]
    if set(members) != set(packages) or len(set(members)) != len(members):
        raise LabError("package lock has missing or duplicated profile entries")
    for name, item in packages.items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9.+-]*", name):
            raise LabError("invalid package name")
        if not re.fullmatch(r"[0-9A-Za-z.+:~_-]+", item["version"]):
            raise LabError("invalid package version")
        if not DIGEST.fullmatch(item["sha256"]) or item["arch"] not in {"amd64", "all"}:
            raise LabError("invalid package hash or architecture")
        if any(type(item[k]) != int or not 1 <= item[k] <= bound
               for k, bound in (("bytes", 512_000_000), ("installed_kib", 3_000_000))):
            raise LabError("unbounded package size")
    return profiles, packages


def ensure_outside_repo(path):
    resolved = path.resolve()
    if resolved in REPO.parents or resolved.is_relative_to(REPO) or path.is_symlink():
        raise LabError("use a work directory outside the source tree")
    return resolved


@contextmanager
def use_workspace(where, create=False):
    try:
        import fcntl
    except ImportError as exc:
        raise LabError('the isolated HIP build workspace requires POSIX file locking') from exc
    work = ensure_outside_repo(where)
    if create and not work.exists():
        work.mkdir(mode=0o700)
    if not work.is_dir() or work.stat().st_uid != os.getuid():
        raise LabError("workspace must be a directory owned by this user")
    marker = work / ".vegarevive-lab"
    lock_path = work / ".lock"
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise LabError("the workspace is already in use") from exc
        if not marker.exists():
            if not create or set(work.iterdir()) != {lock_path}:
                raise LabError("workspace must be new and empty")
            marker.write_text(MARKER)
        if marker.is_symlink() or marker.read_text() != MARKER:
            raise LabError("not a VegaRevive lab workspace")
        yield work
    finally:
        os.close(fd)


def acquire_deb(cache, name, item, offline, log):
    path = cache / f"{name}-{item['sha256']}.deb"
    if not path.exists():
        if offline:
            raise LabError(f"package is absent from the offline cache: {name}")
        with tempfile.TemporaryDirectory(dir=cache) as root_name:
            run(["apt-get", "download", f"{name}={item['version']}"],
                Path(root_name), log, dict(os.environ), 180)
            files = list(Path(root_name).glob("*.deb"))
            if len(files) != 1:
                raise LabError(f"unexpected archive count for {name}")
            verify_file(files[0], item)
            try:
                os.link(files[0], path)
            except FileExistsError:
                pass  # Another workspace populated the same immutable cache entry.
    verify_file(path, item)
    return path


def acq_source(cache, record, offline):
    path = cache / f"rocminfo-{record['sha256']}.cc"
    if not path.exists():
        if offline:
            raise LabError("pinned rocminfo source is absent from the offline cache")
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            temporary = Path(tmp) / "rocminfo.cc"
            if urllib.parse.urlsplit(record["url"]).scheme != "https":
                raise LabError("source acquisition requires HTTPS")
            with urllib.request.urlopen(record["url"], timeout=20) as resp:
                if urllib.parse.urlsplit(resp.geturl()).scheme != "https":
                    raise LabError("source redirected away from HTTPS")
                temporary.write_bytes(resp.read(record["bytes"] + 1))
            verify_file(temporary, record)
            try:
                os.link(temporary, path)
            except FileExistsError:
                pass
    verify_file(path, record)
    return path


def run(argv, cwd, logfile, env, seconds=120, allowed=(0,), *, foreground=False):
    with logfile.open("ab") as stream:
        head = (f"argv={json.dumps(list(map(str, argv)))}\n").encode()
        stream.write(head)
        stream.flush()
        try:
            completed = subprocess.run(
                ["timeout", *(["--foreground"] if foreground else []), "--kill-after=5s", str(seconds), "nice", "-n", "10",
                 *map(str, argv)], cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT,
                check=False,
            )
        except OSError as exc:
            raise LabError(f"{argv[0]} unavailable: {exc}") from exc
        stream.write(f"exit={completed.returncode}\n".encode())
    if completed.returncode not in allowed:
        raise LabError(f"{Path(argv[0]).name} failed ({completed.returncode}), see {logfile}")
    return completed.returncode


def gfx900_elf(path):
    with path.open("rb") as stream:
        return gfx900_header(stream.read(64), path.name)


def gfx900_header(header, name):
    if len(header) != 64 or header[:7] != b"\x7fELF\x02\x01\x01":
        raise LabError(f"{name} is not a little-endian ELF64")
    object_type, machine = struct.unpack_from("<HH", header, 16)
    flags, = struct.unpack_from("<I", header, 48)
    if header[7] != AMDGPU_HSA or machine != ELF_AMDGPU or object_type != 3 or (flags & 0xFF) != GFX900_MACH:
        raise LabError(f"{name} is not a linked gfx900 HSA code object")
    return {"osabi": header[7], "abi_version": header[8], "machine": machine,
            "type": object_type, "flags": hex(flags)}


def atomic_json(path, data):
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        destination = Path(temp) / path.name
        with destination.open("x") as handle:
            json.dump(data, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
        destination.replace(path)


def environment(prefix):
    lib = prefix / "usr/lib/x86_64-linux-gnu"
    env = {"PATH": str(prefix / "usr/bin") + ":/usr/bin:/bin",
           "LD_LIBRARY_PATH": str(lib), "LC_ALL": "C", "HOME": str(prefix.parent),
           "OMP_NUM_THREADS": "1"}
    libraries = sorted(lib.glob("rocblas/*/library"))
    if len(libraries) == 1:
        env["ROCBLAS_TENSILE_LIBPATH"] = str(libraries[0])
    return env


def build(work, cache, with_blas=False, offline=False, *, with_hipblas=False):
    if platform.freedesktop_os_release().get("VERSION_CODENAME") != "noble" or platform.machine() != "x86_64":
        raise LabError("this lock assumes Ubuntu 24.04 amd64 host compiler and glibc")
    profiles, packages = validate_lock(json.loads((HERE / "noble-hip-lock.json").read_text()))
    source = json.loads((HERE / "source-lock.json").read_text())["rocminfo"]
    with_blas = with_blas or with_hipblas
    names = profiles["hip"] + (profiles["blas"] if with_blas else []) + (
        profiles["hipblas"] if with_hipblas else [])
    space = sum(packages[n]["installed_kib"] * 1024 + packages[n]["bytes"] for n in names)
    if shutil.disk_usage(work).free < space + 768 * 1024**2:
        raise LabError("insufficient free space for isolated prefix and reserve")
    if (work / "root").exists() or (work / "artifacts").exists():
        raise LabError("build already started; use a fresh workspace with the same archive cache")
    cache.mkdir(exist_ok=True)
    prefix = work / "root"
    artifacts = work / "artifacts"
    prefix.mkdir()
    artifacts.mkdir()
    log = work / "build.log"
    profile = "hip+hipblas" if with_hipblas else "hip+blas" if with_blas else "hip"
    report = {"candidate": "noble-hip", "profile": profile,
              "source": source, "packages": {n: packages[n] for n in names},
              "status": ["SOURCE_AVAILABLE", "BUILD_NOT_RUN"], "kernel": platform.release(),
              "artifacts": [], "device_execution": "DEVICE_EXECUTION_BLOCKED", "hardware_validated": False}
    try:
        for name in names:
            archive = acquire_deb(cache, name, packages[name], offline, log)
            run(["dpkg-deb", "-x", archive, prefix], work, log, dict(os.environ))
        rocminfo = acq_source(cache, source, offline)
        usr = prefix / "usr"
        lib = usr / "lib/x86_64-linux-gnu"
        llvm = usr / "lib/llvm-17"
        compiler = llvm / "bin/clang++"
        env = environment(prefix)
        run([compiler, "--version"], artifacts, log, env)
        link = [f"-L{lib}", f"-Wl,-rpath-link,{lib}"]
        blas_compile = ["-DVEGA_WITH_ROCBLAS"] if with_blas else []
        blas_link = ["-lrocblas"] if with_blas else []
        if with_hipblas:
            blas_compile.append("-DVEGA_WITH_HIPBLAS")
            blas_link.append("-lhipblas")
        hip_args = [compiler, "-x", "hip", "-O2", "--offload-arch=gfx900",
                    f"--rocm-path={usr}", f"--rocm-device-lib-path={llvm}/lib/clang/17/amdgcn/bitcode",
                    "--save-temps=obj", *blas_compile, *link, "-o", "hip-gfx900",
                    REPO / "hip/gfx900_smoke.cpp", "-lamdhip64", *blas_link]
        run(hip_args, artifacts, log, env)
        run([compiler, "-std=c++11", "-O2", "-DLITTLEENDIAN_CPU=1", f"-I{usr}/include",
             rocminfo, *link, "-lhsa-runtime64", "-o", "rocminfo-source"], artifacts, log, env)
        run([compiler, "-std=c++17", "-D__HIP_PLATFORM_AMD__", f"-I{usr}/include",
             *blas_compile, HERE / "runtime_probe.cpp", *link, "-lamdhip64", *blas_link, "-o", "runtime-version"],
            artifacts, log, env)
        report["status"] = ["SOURCE_AVAILABLE", "BUILD_PASS"]
        objects = list(artifacts.glob("*-gfx900.out"))
        if len(objects) != 1:
            raise LabError("expected one linked gfx900 device object")
        obj = objects[0]
        linked_elf = gfx900_elf(obj)
        host = artifacts / "hip-gfx900"
        if obj.read_bytes() not in host.read_bytes():
            raise LabError("validated code object was not embedded in the host executable")
        report["target"] = {"arch": "gfx900", "embedded_elf": linked_elf, "embedded_sha256": hash_file(obj)}
        report["status"].append("ARCHITECTURE_VERIFIED")
        files = [obj, host, artifacts / "rocminfo-source", artifacts / "runtime-version"]
        if with_blas:
            kernels = sorted(p for p in lib.glob("rocblas/*/library/*gfx900*") if p.suffix in (".co", ".hsaco"))
            if not kernels:
                raise LabError("the package has no gfx900 Tensile code objects")
            report["rocblas_code_objects"] = [gfx900_elf(p) for p in kernels]
            files.extend(kernels)
        run([artifacts / "runtime-version"], artifacts, work / "startup.log", env, seconds=15)
        report["status"].append("STARTUP_PASS")
        report["artifacts"] = [{"file": str(p.relative_to(work)), "sha256": hash_file(p),
                                "bytes": p.stat().st_size} for p in files]
        report["rocminfo_exit"] = run([artifacts / "rocminfo-source"], artifacts, work / "rocminfo.log",
                                      env, seconds=15, allowed=(0, 1, 124))
        report["device_execution_reason"] = "MI25 numerical validation not invoked by staging"
    except (OSError, ValueError, LabError) as exc:
        report["status"].append("BUILD_FAIL" if "BUILD_PASS" not in report["status"] else "VALIDATION_FAIL")
        report["error"] = str(exc)
        raise LabError(str(exc)) from exc
    finally:
        atomic_json(work / "report.json", report)
    return report


def execute(work, index, bdf):
    if os.geteuid() == 0:
        raise LabError("run device verification as an unprivileged user with render access")
    if not os.access("/dev/kfd", os.R_OK | os.W_OK):
        raise LabError("current user lacks read/write access to /dev/kfd")
    if index < 0 or not re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]", bdf):
        raise LabError("expected a nonnegative HIP index and a lowercase full PCI BDF")
    pci = Path("/sys/bus/pci/devices") / bdf
    if not pci.is_dir() or ((pci / "vendor").read_text().strip(), (pci / "device").read_text().strip()) != ("0x1002", "0x6860"):
        raise LabError("the BDF is not an enumerated stock AMD Instinct MI25 (1002:6860)")
    report = json.loads((work / "report.json").read_text())
    if "STARTUP_PASS" not in report["status"]:
        raise LabError("stage a verified startup before device execution")
    artifact = next((f for f in report["artifacts"] if f["file"] == "artifacts/hip-gfx900"), None)
    if artifact is None:
        raise LabError("staging report does not include the HIP runner")
    verify_file(work / artifact["file"], artifact)
    log = work / "device-validation.log"
    result = {"bdf": bdf, "hip_index": index, "artifact_sha256": artifact["sha256"], "hardware_validated": False}
    previous = log.stat().st_size if log.exists() else 0
    try:
        run([work / artifact["file"], str(index), bdf], work, log,
            environment(work / "root"), 45, foreground=True)
        with log.open("rb") as stream:
            stream.seek(previous)
            rows = [json.loads(line) for line in stream if line.startswith(b"{")]
        profile = report.get("profile")
        if profile not in ("hip", "hip+blas", "hip+hipblas"):
            raise LabError("unknown staging profile")
        validate_device_record(rows, index, bdf, profile != "hip", with_hipblas=profile == "hip+hipblas")
        result.update(status="NUMERICAL_PASS", numerical_record=rows[0])
    except (OSError, ValueError, LabError) as exc:
        result.update(status="NUMERICAL_FAIL", error=str(exc))
    atomic_json(work / "device-validation.json", result)
    return result


def validate_device_record(rows, index, bdf, with_blas, *, with_hipblas=False):
    expected = {"status": "PASS", "architecture": "gfx900", "device_index": index,
                "checked_elements": 1048576, "bdf": bdf,
                "rocblas_sgemm": "PASS" if with_blas else "NOT_RUN"}
    # Older reports predate the hipBLAS probe and remain admissible for their profile.
    if with_hipblas or len(rows) == 1 and isinstance(rows[0], dict) and "hipblas_sgemm" in rows[0]:
        expected["hipblas_sgemm"] = "PASS" if with_hipblas else "NOT_RUN"
    if len(rows) != 1 or not isinstance(rows[0], dict) or any(rows[0].get(k) != v for k, v in expected.items()):
        raise LabError("device runner did not produce the required numerically verified record")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    stage = commands.add_parser("stage")
    stage.add_argument("work", type=Path)
    stage.add_argument("--cache", type=Path)
    math = stage.add_mutually_exclusive_group()
    math.add_argument("--with-blas", action="store_true")
    math.add_argument("--with-hipblas", action="store_true", help="include hipBLAS, rocBLAS and runtime dependencies")
    stage.add_argument("--offline", action="store_true")
    validate = commands.add_parser("validate-device")
    validate.add_argument("work", type=Path)
    validate.add_argument("--hip-index", type=int, required=True)
    validate.add_argument("--pci", required=True)
    remove = commands.add_parser("clean")
    remove.add_argument("work", type=Path)
    remove.add_argument("--confirm-delete", action="store_true", required=True)
    args = parser.parse_args()
    try:
        if args.command == "stage" and os.geteuid() == 0:
            raise LabError("stage the isolated toolchain as an unprivileged user")
        with use_workspace(args.work, create=args.command == "stage") as work:
            if args.command == "stage":
                cache = ensure_outside_repo(args.cache) if args.cache else work / "cache"
                report = build(work, cache, args.with_blas, args.offline, with_hipblas=args.with_hipblas)
            elif args.command == "validate-device":
                report = execute(work, args.hip_index, args.pci)
            else:
                # Keep the workspace marker and logs. Remove only generated build roots.
                for name in ("root", "artifacts"):
                    if (work / name).exists():
                        shutil.rmtree(work / name)
                report = {"status": "CLEANED_BUILD_PRODUCTS", "cached_archives_preserved": True}
            print(json.dumps(report, indent=2))
            if report.get("status") == "NUMERICAL_FAIL":
                return 1
    except (ValueError, OSError, LabError) as exc:
        parser.exit(2, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
