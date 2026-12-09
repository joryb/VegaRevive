"""Inventory directories, ZIP packages and bounded externally extracted driver archives."""

from contextlib import contextmanager
from hashlib import file_digest, sha256
from pathlib import Path, PurePosixPath
import shutil
import stat
import struct
import subprocess
import tempfile
from zipfile import ZipFile
from . import inf

MAX_TOTAL = 3 * 1024**3
MAX_FILES = 30000


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def safe_member(name):
    pure = PurePosixPath(name.replace("\\", "/"))
    if (not pure.parts or pure.is_absolute() or ".." in pure.parts or ":" in str(pure)
            or str(pure) != name.replace("\\", "/").rstrip("/")):
        raise ValueError("unsafe archive path")
    return pure.as_posix()


@contextmanager
def extracted(source, extractor=None, *, models_only=False, display_package=False):
    if display_package and (models_only or source.suffix.lower() != '.exe' or not source.is_file()):
        raise ValueError('driver installation requires an original Windows EXE archive')
    if source.is_symlink():
        raise ValueError("driver input must not be a symbolic link")
    if source.is_dir():
        yield source
        return
    if not source.is_file() or source.stat().st_size > 2 * 1024**3:
        raise ValueError("bounded regular driver package required")
    with tempfile.TemporaryDirectory(prefix="vega-driver-", dir=source.parent) as directory:
        root = Path(directory)
        if source.suffix.lower() == ".zip":
            with ZipFile(source) as archive:
                names, total = set(), 0
                for item in archive.infolist():
                    name = safe_member(item.filename)
                    if name.casefold() in names or stat.S_ISLNK(item.external_attr >> 16):
                        raise ValueError("aliased or symbolic archive member")
                    names.add(name.casefold())
                    if not models_only or Path(item.filename).suffix.lower() in (".inf", ".cat"):
                        total += item.file_size
                    if total > MAX_TOTAL or len(names) > MAX_FILES:
                        raise ValueError("archive extraction budget exceeded")
                for item in archive.infolist():
                    if models_only and not item.is_dir() and Path(item.filename).suffix.lower() not in (".inf", ".cat"):
                        continue
                    target = root / safe_member(item.filename)
                    if item.is_dir():
                        target.mkdir(parents=True, exist_ok=True)
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(item) as src, target.open("xb") as dst:
                        shutil.copyfileobj(src, dst)
        else:
            if extractor is None or not Path(extractor).is_absolute():
                raise ValueError("EXE/CAB/7z requires an explicit trusted absolute 7zz executable")
            listing = root / "listing.txt"
            with listing.open("wb") as log:
                result = subprocess.run([str(extractor), "l", "-slt", str(source.resolve())],
                                        stdout=log, stderr=subprocess.STDOUT, timeout=20)
            if result.returncode or listing.stat().st_size > 8 * 1024**2:
                raise ValueError("archive member inventory failed or exceeded budget")
            body = listing.read_text(errors="replace").partition("----------\n")[2]
            if not body:
                raise ValueError("extractor did not produce a supported archive inventory")
            seen, selected, total = set(), {}, 0
            display_prefix = 'packages/drivers/display/'
            for block in body.split("\n\n"):
                props = dict(line.split(" = ", 1) for line in block.splitlines() if " = " in line)
                if "Path" not in props:
                    continue
                name = safe_member(props["Path"])
                if name.casefold() in seen or props.get("Symbolic Link") or props.get("Hard Link"):
                    raise ValueError("duplicate or linked external archive member")
                seen.add(name.casefold())
                if display_package and not name.casefold().startswith(display_prefix):
                    continue
                size = props.get("Size", "0")
                if size == "":
                    if not models_only or Path(name).suffix.lower() in (".inf", ".cat"):
                        raise ValueError("required archive member has unknown size")
                    # Legacy SFX archives can omit sizes for unrelated DL_ files.
                    # Those members are never extracted in models-only mode.
                    size = "0"
                if not models_only or Path(name).suffix.lower() in (".inf", ".cat"):
                    count = int(size)
                    if count < 0:
                        raise ValueError('negative archive member size')
                    total += count
                    if display_package and props.get('Folder') != '+':
                        selected[name.casefold()] = count
            if len(seen) > MAX_FILES or total > MAX_TOTAL:
                raise ValueError("external archive exceeds extraction budget")
            if display_package and (not selected or shutil.disk_usage(root).free < total + 512 * 1024**2):
                raise ValueError('complete display driver payload and 512 MiB free reserve required')
            if display_package:
                includes = ['-i!Packages/Drivers/Display/*']
            else:
                patterns = (["*.inf", "*.cat"] if models_only else
                            ["*.inf", "*.cat", "*.sys", "*.dll", "*.bin", "*.rom", "*.fw", "*license*", "*eula*"])
                includes = ["-ir!" + pattern for pattern in patterns]
            command = [str(extractor), "x", "-y", "-bd", "-mmt=1", f"-o{root}", str(source.resolve()),
                       *includes]
            log = root / "extraction.log"
            with log.open("wb") as f:
                proc = subprocess.Popen(command, stdout=f, stderr=subprocess.STDOUT)
                try:
                    import time
                    start = time.monotonic()
                    while proc.poll() is None:
                        items = list(root.rglob("*"))
                        if (time.monotonic()-start > 120 or len(items) > MAX_FILES
                                or any(p.is_symlink() for p in items)
                                or sum(p.stat().st_size for p in items if p.is_file()) > MAX_TOTAL):
                            raise ValueError("external extraction budget exceeded")
                        time.sleep(0.25)
                    if proc.returncode:
                        raise ValueError(f"external extractor failed ({proc.returncode})")
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    proc.wait()
            if display_package:
                actual = {}
                for path in root.rglob('*'):
                    if path in (listing, log):
                        continue
                    item = path.lstat()
                    if (path.is_symlink() or getattr(item, 'st_file_attributes', 0) & 0x400
                            or not path.resolve().is_relative_to(root.resolve())):
                        raise ValueError('display package contains a reparse point or escaped member')
                    if path.is_file():
                        key = path.relative_to(root).as_posix().casefold()
                        if key in actual:
                            raise ValueError('display package contains duplicate names')
                        actual[key] = item.st_size
                if selected != actual:
                    raise ValueError('extracted display files differ from the reviewed archive inventory')
        yield root


def pe(raw):
    if len(raw) < 64 or raw[:2] != b"MZ":
        return None
    offset, = struct.unpack_from("<I", raw, 60)
    if offset + 24 > len(raw) or raw[offset:offset+4] != b"PE\0\0":
        raise ValueError("malformed PE offset")
    machine, sections, stamp = struct.unpack_from("<HHI", raw, offset+4)
    size, = struct.unpack_from("<H", raw, offset+20)
    base = offset + 24
    if base + size > len(raw) or size < 96:
        raise ValueError("malformed PE optional header")
    magic, = struct.unpack_from("<H", raw, base)
    start = {0x10b: 96, 0x20b: 112}.get(magic)
    if start is None or size < start:
        raise ValueError("unsupported PE header")
    count, = struct.unpack_from("<I", raw, base + start-4)
    if count > (size-start)//8:
        raise ValueError("PE directories exceed optional header")
    certificate = None
    if count > 4:
        at, length = struct.unpack_from("<II", raw, base+start+32)
        if length:
            if at % 8 or length < 8 or at + length > len(raw):
                raise ValueError("invalid PE certificate range")
            declared, revision, kind = struct.unpack_from("<IHH", raw, at)
            if not 8 <= declared <= length:
                raise ValueError("invalid PE certificate length")
            certificate = {"offset": at, "bytes": length, "revision": revision, "kind": kind,
                           "sha256": sha256(raw[at:at+length]).hexdigest(), "trust": "NOT_RUN"}
    return {"machine": hex(machine), "sections": sections, "coff_timestamp": stamp,
            "certificate": certificate, "signature_trust": "NOT_RUN"}


def inspect(source, extractor=None):
    original_sha = digest(source) if source.is_file() else None
    files, documents = [], []
    with extracted(source, extractor) as root:
        names, total = set(), 0
        for path in sorted(root.rglob("*")):
            if path.is_symlink():
                raise ValueError("package contains a symbolic link")
            if not path.is_file():
                continue
            name = path.relative_to(root).as_posix()
            if name.casefold() in names or len(names) >= MAX_FILES:
                raise ValueError("duplicate package path or too many files")
            names.add(name.casefold())
            total += path.stat().st_size
            if total > MAX_TOTAL:
                raise ValueError("package exceeds byte limit")
            suffix = path.suffix.lower()
            if suffix not in (".inf", ".cat", ".sys", ".dll", ".bin", ".rom", ".fw"):
                continue
            entry = {"path": name, "bytes": path.stat().st_size, "sha256": digest(path)}
            if suffix == ".inf":
                parsed = inf.inspect(path.read_bytes())
                documents.append({"path": name, **parsed})
            elif suffix in (".sys", ".dll"):
                if path.stat().st_size > 256 * 1024**2:
                    entry["pe"] = {"status": "BLOCKED", "reason": "PE exceeds bounded inspection"}
                else:
                    entry["pe"] = pe(path.read_bytes())
            elif suffix == ".cat":
                entry["catalog_signature_validation"] = "NOT_RUN"
            else:
                entry["firmware_role"] = "UNKNOWN"
            files.append(entry)
    if original_sha is not None and digest(source) != original_sha:
        raise ValueError("driver source changed during inspection")
    return {"schema": 1, "source_sha256": original_sha, "files": files, "infs": documents,
            "status": "PASS", "scope": "static package inventory", "physical_windows_execution": "NOT_RUN",
            "digital_signature_trust": "NOT_RUN"}


def match(report, hardware):
    return [{"inf": doc["path"], **row} for doc in report["infs"] for row in inf.match(doc, hardware)]


def compare(left, right):
    a = {v for doc in left["infs"] for row in doc["models"] for v in row["hardware_ids"]}
    b = {v for doc in right["infs"] for row in doc["models"] for v in row["hardware_ids"]}
    return {"added_ids": sorted(b-a), "removed_ids": sorted(a-b), "shared_ids": sorted(a & b),
            "initialization_comparison": "NOT_RUN"}
