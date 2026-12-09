"""Audit every explicit GPU code object in the pinned TheRock wheel set."""

import argparse
from collections import Counter
import ctypes as c
from email import policy
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
from zipfile import ZipFile

from .lab import LabError, verify_file
from .torch_lab import PACKS, load_lock, zstd_prefix

CHUNK = 1024**2
AMD_TARGETS = {0x28: "gfx803", 0x2c: "gfx900", 0x2d: "gfx902", 0x2e: "gfx904",
               0x2f: "gfx906", 0x30: "gfx908", 0x3f: "gfx90a"}
CLANG_BUNDLE = b"__CLANG_OFFLOAD_BUNDLE__"
HOST_LIBRARIES = {
    "torch/lib": ("libtorch_hip.so",),
    "_rocm_sdk_core/lib": ("libamdhip64.so.7", "libhsa-runtime64.so.1", "libamdocl64.so"),
    "_rocm_sdk_libraries/lib": ("librocblas.so.5", "libhipblas.so.3", "libhipblaslt.so.1",
                              "librocfft.so.0", "libhipfft.so.0", "librocrand.so.1",
                              "libMIOpen.so.1", "librccl.so.1"),
}


def exact_read(stream, count):
    data = stream.read(count)
    if len(data) != count:
        raise LabError("truncated GPU code-object container")
    return data


def hash_remaining(stream, count, initial=b""):
    digest = hashlib.sha256(initial)
    while count:
        chunk = exact_read(stream, min(CHUNK, count))
        digest.update(chunk)
        count -= len(chunk)
    return digest.hexdigest()


def elf_code_object(header):
    if len(header) != 64 or header[:7] != b"\x7fELF\x02\x01\x01":
        raise LabError("expected little-endian ELF64 GPU image")
    kind, machine = struct.unpack_from("<HH", header, 16)
    flags, = struct.unpack_from("<I", header, 48)
    if machine != 224 or kind not in (1, 2, 3):
        raise LabError("expected AMDGPU ELF code-object type")
    arch = AMD_TARGETS.get(flags & 255, f"amdgpu-mach-0x{flags & 255:02x}")
    return {"arch": arch, "elf_flags": hex(flags), "abi_version": header[8], "osabi": header[7],
            "elf_type": kind, "native_gfx900_hsa": arch == "gfx900" and header[7] == 64 and kind == 3}


def table_of_contents(raw, count):
    try:
        import msgpack
    except ImportError as exc:
        raise LabError("install the pinned inventory MessagePack dependency in an isolated environment") from exc

    def pairs(items):
        out = dict(items)
        if len(out) != len(items):
            raise LabError("duplicate key in KPAK table")
        return out

    doc = msgpack.unpackb(raw, raw=False, strict_map_key=True, object_pairs_hook=pairs,
                          max_str_len=65536, max_bin_len=65536, max_map_len=65536, max_array_len=65536)
    if (doc["format_version"], doc["gfx_arches"], doc["compression_scheme"], doc["zstd_offset"]) != (
            1, ["gfx900"], "zstd-per-kernel", 64):
        raise LabError("unexpected KPAK table schema or architecture")
    rows = {}
    for name, devices in doc["toc"].items():
        if set(devices) != {"gfx900"}:
            raise LabError("KPAK entry has an unexpected target declaration")
        entry = devices["gfx900"]
        ordinal = entry["ordinal"]
        if type(ordinal) is not int or ordinal in rows or not 0 <= ordinal < count:
            raise LabError("invalid or duplicate KPAK ordinal")
        if type(entry["original_size"]) is not int or not 64 <= entry["original_size"] <= 512 * CHUNK:
            raise LabError("invalid KPAK original size")
        rows[ordinal] = {"binary_path": name, "declared_bytes": entry["original_size"],
                         "declared_kind": entry["type"], "declared_metadata": entry.get("metadata")}
    if len(rows) != count:
        raise LabError("KPAK table does not describe every frame")
    return rows, doc["zstd_size"]


def inspect_kpack(stream, size):
    magic, version, table = struct.unpack("<4sIQ", exact_read(stream, 16))
    if magic != b"KPAK" or version != 1 or not 69 <= table < size or size - table > 4 * CHUNK:
        raise LabError("unsupported KPAK v1 bounds")
    exact_read(stream, 48)
    count, = struct.unpack("<I", exact_read(stream, 4))
    if not 0 < count <= 65536:
        raise LabError("unbounded KPAK frame count")
    rows = []
    offset = 68
    for ordinal in range(count):
        if offset + 4 > table:
            raise LabError("KPAK frame count overruns the table")
        length, = struct.unpack("<I", exact_read(stream, 4))
        start = offset + 4
        offset = start + length
        if not 0 < length or offset > table:
            raise LabError("KPAK frame overlaps the table")
        prefix = exact_read(stream, min(length, 65536))
        if not prefix.startswith(b"\x28\xb5\x2f\xfd"):
            raise LabError("KPAK frame is not Zstandard")
        elf = elf_code_object(zstd_prefix(prefix))
        if not elf["native_gfx900_hsa"]:
            raise LabError(f"KPAK frame {ordinal} lacks expected native gfx900 HSA code")
        digest = hash_remaining(stream, length - len(prefix), prefix)
        rows.append({"ordinal": ordinal, "offset": start, "compressed_bytes": length,
                     "compressed_sha256": digest, **elf})
    if offset != table:
        raise LabError("gap between KPAK frames and table")
    descriptors, declared_span = table_of_contents(exact_read(stream, size - table), count)
    if declared_span != table - 64:
        raise LabError("KPAK table and frame span disagree")
    return [{**row, **descriptors[row["ordinal"]]} for row in rows]


def paired_code_objects(raw, maximum_unpacked=32*CHUNK):
    if type(maximum_unpacked) is not int or not 32<=maximum_unpacked<=128*CHUNK:raise LabError('bounded compressed output budget required')
    if len(raw) < 32:
        raise LabError("truncated compressed Clang bundle")
    magic, version, compression, length, unpacked, _ = struct.unpack_from("<4sHHQQQ", raw)
    if (magic != b"CCOB" or version != 3 or compression != 1 or length != len(raw)
            or not 32 <= unpacked <= maximum_unpacked or not raw[32:].startswith(b"\x28\xb5\x2f\xfd")):
        raise LabError("unsupported compressed Clang bundle")
    lib = c.CDLL("libzstd.so.1")
    lib.ZSTD_decompress.argtypes = (c.c_void_p, c.c_size_t, c.c_void_p, c.c_size_t)
    lib.ZSTD_decompress.restype = c.c_size_t
    output = c.create_string_buffer(unpacked)
    if lib.ZSTD_decompress(output, unpacked, raw[32:], len(raw)-32) != unpacked:
        raise LabError("compressed Clang bundle failed to decompress")
    data = output.raw
    if not data.startswith(CLANG_BUNDLE):
        raise LabError("decompressed image is not a Clang offload bundle")
    at = len(CLANG_BUNDLE)
    count, = struct.unpack_from("<Q", data, at)
    if not 1 <= count <= 64:
        raise LabError("invalid Clang bundle entry count")
    at += 8
    entries = []
    for _ in range(count):
        if at + 24 > len(data):
            raise LabError("truncated Clang bundle descriptor")
        offset, size, target_len = struct.unpack_from("<QQQ", data, at)
        at += 24
        if not 1 <= target_len <= 512 or at + target_len > len(data):
            raise LabError("invalid Clang bundle target")
        target = data[at:at+target_len].decode("ascii")
        at += target_len
        entries.append((offset, size, target))
    records = []
    previous_end = at
    for offset, size, target in sorted(entries):
        if not previous_end <= offset <= offset + size <= len(data):
            raise LabError("Clang bundle payload overlaps descriptors or another payload")
        previous_end = offset + size
        if target.startswith("host-"):
            continue
        payload = data[offset:offset+size]
        elf = elf_code_object(payload[:64])
        if elf["arch"] != target.split("--")[-1].split(":")[0]:
            raise LabError("Clang bundle target and ELF flags disagree")
        records.append({"bundle_target": target, "decoded_offset": offset, "decoded_bytes": size,
                        "decoded_sha256": hashlib.sha256(payload).hexdigest(), **elf})
    if not records:
        raise LabError("bundle has no GPU object")
    return records


def wheel_metadata(archive):
    members = [item for item in archive.infolist()
               if item.filename.count("/") == 1 and item.filename.endswith(".dist-info/METADATA")]
    if len(members) != 1 or members[0].file_size > 2 * CHUNK:
        raise LabError("invalid wheel metadata extent")
    return BytesParser(policy=policy.default).parsebytes(archive.read(members[0]))


def inventory(cache, package_lock=None):
    packages, objects = [], []
    for row in (package_lock or load_lock())["packages"]:
        path = cache / row["file"]
        verify_file(path, row)
        record = {k: row[k] for k in ("name", "version", "sha256", "file")}
        if path.suffix != ".whl":
            packages.append({**record, "requirements": None, "scope": "locked source distribution"})
            continue
        with ZipFile(path) as wheel:
            if len(set(wheel.namelist())) != len(wheel.infolist()):
                raise LabError("duplicate wheel members")
            metadata = wheel_metadata(wheel)
            normalize = lambda name: name.lower().replace("_", "-")
            if normalize(metadata["Name"]) != normalize(row["name"]) or metadata["Version"] != row["version"]:
                raise LabError(f"wheel metadata does not match lock: {path.name}")
            packs = []
            before = len(objects)
            for item in wheel.infolist():
                member = item.filename
                scope = {"package": row["name"], "version": row["version"], "member": member}
                if member.endswith(".kpack"):
                    packs.append(member)
                    with wheel.open(item) as stream:
                        objects.extend({**scope, "status": "ELF_HEADER_VERIFIED", **entry}
                                       for entry in inspect_kpack(stream, item.file_size))
                elif member.endswith((".hsaco", ".co", ".amdgpu")):
                    with wheel.open(item) as stream:
                        header = exact_read(stream, 64)
                        if header.startswith(b"CCOB"):
                            if item.file_size > 32 * CHUNK:
                                raise LabError("unbounded compressed offload bundle")
                            raw = header + exact_read(stream, item.file_size - 64)
                            digest = hashlib.sha256(raw).hexdigest()
                            objects.extend({**scope, "status": "ELF_HEADER_VERIFIED",
                                            "file_sha256": digest, "binary_path": member, **entry}
                                           for entry in paired_code_objects(raw))
                            continue
                        digest = hash_remaining(stream, item.file_size - len(header), header)
                    try:
                        elf = elf_code_object(header)
                        status = "ELF_HEADER_VERIFIED"
                    except LabError:
                        elf, status = {}, "FORMAT_UNRESOLVED"
                    objects.append({**scope, "status": status, "file_sha256": digest,
                                    "binary_path": member, **elf})
            if set(packs) != set(PACKS.get(row["name"], ())):
                raise LabError(f"wheel KPAK inventory differs from expected members: {path.name}")
            packages.append({**record, "requirements": metadata.get_all("Requires-Dist", []),
                             "explicit_code_objects": len(objects) - before, "kpack_members": packs})
    coverage = Counter(r.get("arch", r["status"]) for r in objects)
    return {"schema": 1, "scope": "every KPAK frame and loose .hsaco/.co/.amdgpu in pinned eager wheels",
            "coverage": dict(sorted(coverage.items())), "packages": packages, "code_objects": objects,
            "limitations": ["KPAK hashes cover the compressed frames. Loose hashes cover whole member files.",
                            "Verified headers and logical binary paths do not prove kernel entry points, "
                            "ISA correctness, dispatcher availability or execution.",
                            "Inline offload sections in arbitrary host ELF files are outside this pass."]}


def host_libraries(site_packages, objects):
    paths = {r["binary_path"].split("#", 1)[0].rsplit("/", 1)[-1] for r in objects
             if r.get("native_gfx900_hsa")}
    results = []
    for directory, names in HOST_LIBRARIES.items():
        for name in names:
            library = site_packages / directory / name
            if not library.is_file():
                results.append({"library": name, "status": "ABSENT_AT_EXPECTED_PATH"})
                continue
            path = library.resolve()
            if not path.is_relative_to(site_packages.resolve()):
                raise LabError(f"host library escapes staged environment: {name}")
            arguments = ["readelf", "-WSd", str(path)]
            result = subprocess.run(arguments, check=True, capture_output=True, text=True, timeout=15).stdout
            dependencies = re.findall(r"\(NEEDED\).*?\[(.*?)\]", result)
            sections = [line.strip() for line in result.splitlines()
                        if re.search(r"\.(?:hip_fatbin|hipFatBinSegment|rocm_kpack_ref|llvm\.offloading)\s", line)]
            prefix = name.partition(".so")[0] + ".so"
            device_match = sorted(p for p in paths if p == prefix or p.startswith(prefix + "."))
            from .lab import hash_file
            results.append({"library": name, "staged_path": library.relative_to(site_packages).as_posix(),
                            "sha256": hash_file(path), "dependencies": dependencies,
                            "offload_sections": sections, "matching_explicit_gfx900_objects": device_match,
                            "status": "HOST_ELF_INSPECTED", "gpu_execution": "NOT_RUN"})
    return results


def linked_bundle(raw,start):
    """Read one uncompressed Clang bundle at an exact section-relative offset."""
    if raw[start:start+len(CLANG_BUNDLE)]!=CLANG_BUNDLE:raise LabError('unrecognized linked offload container')
    at=start+len(CLANG_BUNDLE)
    if at+8>len(raw):raise LabError('truncated linked bundle count')
    count,=struct.unpack_from('<Q',raw,at);at+=8
    if not 1<=count<=64:raise LabError('invalid linked bundle entry count')
    entries=[]
    for _ in range(count):
        if at+24>len(raw):raise LabError('truncated linked bundle descriptor')
        offset,size,length=struct.unpack_from('<QQQ',raw,at);at+=24
        if not 1<=length<=512 or at+length>len(raw):raise LabError('invalid linked bundle target length')
        try:target=raw[at:at+length].decode('ascii')
        except UnicodeDecodeError as error:raise LabError('non-ASCII linked bundle target') from error
        at+=length;entries.append((start+offset,size,target))
    end=at;records=[]
    for offset,size,target in sorted(entries):
        if not end<=offset<=offset+size<=len(raw):raise LabError('linked bundle payload overlaps or exceeds section')
        end=offset+size
        if target.startswith('host-'):continue
        if size<64:raise LabError('truncated linked GPU ELF')
        info=elf_code_object(raw[offset:offset+64])
        declared=target.split('--')[-1].split(':')[0]
        if declared!=info['arch']:raise LabError('declared linked target and GPU ELF disagree')
        records.append({'bundle_target':target,'section_relative_offset':offset,'bytes':size,
                        'sha256':hashlib.sha256(memoryview(raw)[offset:offset+size]).hexdigest(),**info})
    if not records:raise LabError('linked bundle contains no explicit GPU ELF')
    return records,end


def linked_library(path):
    """Inventory every recognized Clang/CCOB image in a linked ELF .hip_fatbin.

    Unsupported container forms fail explicitly; no missing image is silently
    treated as covered. Reads regular offline files, never loads the library.
    """
    import os
    import stat
    path=Path(path)
    if path.is_symlink():raise LabError('select the actual linked regular file')
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno());size=before.st_size
        if not stat.S_ISREG(before.st_mode) or not 64<=size<=1024**3:raise LabError('bounded linked regular ELF required')
        header=exact_read(stream,64)
        if header[:7]!=b'\x7fELF\x02\x01\x01':raise LabError('little-endian ELF64 required')
        shoff,=struct.unpack_from('<Q',header,40);width,count,names_index=struct.unpack_from('<HHH',header,58)
        if width!=64 or not 1<=count<=16384 or not 0<names_index<count or shoff+width*count>size:raise LabError('unsupported or truncated linked section table')
        stream.seek(shoff);sections=[struct.unpack('<IIQQQQIIQQ',exact_read(stream,64)) for _ in range(count)]
        names=sections[names_index]
        if names[5]>4*CHUNK or names[4]+names[5]>size:raise LabError('invalid linked section names')
        stream.seek(names[4]);strings=exact_read(stream,names[5]);records=[];bundles=0;section_count=0
        for row in sections:
            if row[0]>=len(strings):raise LabError('invalid linked section-name offset')
            name=strings[row[0]:].split(b'\0',1)[0]
            if name!=b'.hip_fatbin':continue
            if not 1<=row[5]<=512*CHUNK or row[4]+row[5]>size:raise LabError('invalid linked fatbin extent')
            section_count+=1;stream.seek(row[4]);raw=exact_read(stream,row[5]);at=0
            while at<len(raw):
                while at<len(raw) and raw[at]==0:at+=1
                if at==len(raw):break
                if raw[at:at+4]==b'CCOB':
                    if len(raw)-at<32:raise LabError('truncated linked compressed header')
                    compressed_size,=struct.unpack_from('<Q',raw,at+8)
                    if not 32<=compressed_size<=len(raw)-at:raise LabError('linked compressed extent exceeds section')
                    found=paired_code_objects(raw[at:at+compressed_size],maximum_unpacked=128*CHUNK)
                    found=[{**r,'compression':'CCOB_V3_ZSTD','container_section_offset':at,
                            'section_relative_offset':None,'bytes':r['decoded_bytes'],'sha256':r['decoded_sha256']} for r in found]
                    at+=compressed_size
                else:
                    found,at=linked_bundle(raw,at)
                records.extend(found);bundles+=1
                if bundles>4096:raise LabError('linked bundle count exceeds budget')
        after=os.fstat(stream.fileno())
        if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):raise LabError('linked ELF changed during analysis')
        if not records:raise LabError('no recognized explicit linked GPU objects')
        stream.seek(0);digest=hash_remaining(stream,size);final=os.fstat(stream.fileno())
        if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(final.st_dev,final.st_ino,final.st_size,final.st_mtime_ns):raise LabError('linked ELF changed during hashing')
    return {'schema':1,'status':'PASS','scope':'ALL_EXPLICIT_LINKED_HIP_FATBIN_OBJECTS','path':str(path),
            'file_sha256':digest,'file_bytes':size,'fatbin_sections':section_count,'bundle_count':bundles,
            'code_objects':records,'architectures':dict(Counter(r['arch'] for r in records)),
            'all_native_gfx900':all(r['native_gfx900_hsa'] for r in records),'gpu_execution':'NOT_RUN',
            'limitations':['Exact coverage of recognized Clang and bounded CCOB-v3 Zstd bundles in this library only',
                           'Other runtime libraries and on-device execution are separate qualification',
                           'Kernel symbols/entry points not enumerated by this container audit']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path,nargs='?')
    parser.add_argument('--linked-library',type=Path)
    parser.add_argument("--site-packages", type=Path)
    args = parser.parse_args()
    try:
        if args.linked_library:
            if args.cache or args.site_packages:raise LabError('linked library mode is separate from wheel inventory')
            report=linked_library(args.linked_library)
        else:
            if args.cache is None:raise LabError('wheel cache or explicit linked library required')
            report = inventory(args.cache)
        if args.site_packages:
            report["host_library_dependencies"] = host_libraries(args.site_packages, report["code_objects"])
    except (KeyError, TypeError, ValueError, OSError, LabError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"Inventory: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
