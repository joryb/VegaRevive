"""Build, inspect and stage a relocatable experimental VegaRevive SDK archive."""

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import tarfile
import tempfile

from rocm.lab import LabError, gfx900_elf, hash_file, ensure_outside_repo
from rocm.oci import safe_members

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "SDK-MANIFEST.json"
VERSION = "0.11.0-dev"
MAX_MEMBER = 64 * 1024**2
MAX_TOTAL = 96 * 1024**2
PARTS = {"benchmarks", "control", "dashboard", "docs", "firmware", "hip", "inference", "kernels",
         "rocm", "scripts", "sdk", "vegarevive", "validation", "video-generation", "compute", "drivers", "windows", "tests"}
# These workflow sources are required by shipped tracking validators.
# Analysis inputs below are admitted only as checked-in text, never ROM binaries.
VERIFICATION_INPUTS = {
    "firmware/analysis/phase2/wx9100-asic-init.txt",
    "firmware/analysis/phase2/wx9100-vs-mi25.json",
    "firmware/analysis/phase4/display-routes.json",
    "firmware/analysis/phase4/smu-runtime.json",
    ".github/workflows/phase3.yml", ".github/workflows/phase4-clean.yml",
    ".github/workflows/phase4-sdk.yml", ".github/workflows/phase5.yml",
    ".github/workflows/phase6.yml",
    ".github/workflows/phase9-windows-catalog.yml",
}
TOP = {"vegarevive-cli", "README.md", "diagnose.sh", "install.sh", "uninstall.sh", "CHANGELOG.md", "PROGRESS.md", ".gitattributes"}
LLAMA_EXECUTABLES = {"llama-server", "llama-cli", "llama-bench", "llama-quantize", "vr-vulkan-devices"}
LLAMA_LIBRARIES = {"libggml-base.so.1", "libggml-cpu.so.1", "libggml-vulkan.so.1", "libggml.so.1",
                   "libllama.so.1", "libllama-common.so.1", "libmtmd.so.1",
                   "libllama-cli-impl.so", "libllama-server-impl.so", "libllama-bench-impl.so",
                   "libllama-quantize-impl.so"}
LLAMA_REQUIRED_NOTICES = {'bin/llama/LICENSE','bin/llama/licenses/LICENSE-jsonhpp'}


def included(path):
    if path in VERIFICATION_INPUTS:
        return True
    parts = PurePosixPath(path).parts
    if len(parts) == 1:
        return path in TOP
    if parts[0] not in PARTS:
        return False
    if parts[0] == "firmware" and parts[1] in {"modified", "original"}:
        return False
    if parts[0] == "firmware" and parts[1] == "analysis":
        return PurePosixPath(path).suffix in {".json", ".md", ".txt", ".c", ".tsv"}
    return PurePosixPath(path).suffix in (".md", ".py", ".cpp", ".hpp", ".h", ".c", ".sh", ".comp", ".cl",
                                          ".txt", ".json", ".sha256", ".ps1", ".mjs", ".cmake", ".cuh")


def stage_plan():
    noble = json.loads((ROOT / "rocm/noble-hip-lock.json").read_text())
    torch = json.loads((ROOT / "rocm/therock-torch-eager-lock.json").read_text())
    apt = noble["packages"].values()
    wheels = torch["packages"]
    return {"version": VERSION, "release_status": "EXPERIMENTAL", "hardware_certification": "NOT_RUN",
            "target": "Ubuntu 24.04 amd64, native gfx900",
            "profiles": {
                "noble-hipblas": {"cached_bytes": sum(p["bytes"] for p in apt), "estimated_installed_bytes":
                                  sum(p["installed_kib"] * 1024 for p in apt),
                                  "command": "python3 -m rocm.lab stage WORK --with-hipblas --cache CACHE"},
                "therock-eager": {"cached_bytes": sum(p["bytes"] for p in wheels),
                                  "command": "python3 -m rocm.torch_lab stage CACHE WORK"},
                "vulkan-llama": {"command": "inference/stage-vulkan-noble.sh WORK"},
                "comfy-headless": {"command": "python3 -m inference.comfy.environment plan --profile headless-api --cache CACHE",
                                   "staging": "python3 -m inference.comfy.environment stage --profile headless-api --cache CACHE --base THEROCK_ENV --destination NEW_ENV",
                                   "production_activation": "BLOCKED", "models_included": False}},
            "acquisition": {"torch": "python3 -m rocm.torch_lab fetch CACHE",
                            "native_op_build": "kernels/build-gfx900-ops.sh HIP_LAB WORK"},
            "phase9": {"smu_inventory": "python3 -m firmware.smu_commands inventory",
                       "display_inspection": "python3 -m validation.display ACTUAL_BDF",
                       "offline_tuning": "python3 -m control.capabilities inspect DEVICE_SNAPSHOT.json",
                       "resources": "python3 -m rocm.resources",
                       "modern_hip_development": "python3 -m rocm.hip_devel --help",
                       "compiled_hip_artifact": "python3 -m inference.hip_package --help (separate optional archive; matching runtime required)",
                       "qualification": "Physical MI25 execution NOT_RUN; no firmware or tuning authority"},
            "phase10": {"isolated_native_analysis":"python3 -m firmware.rea_env --help",
                        "hip_deployment":"python3 -m inference.hip_deployment --help (separate acquired matching runtime)",
                        "firmware_coverage":"python3 -m firmware.coverage --help",
                        "three_card_readiness":"python3 -m validation.platform --help",
                        "commissioning":"python3 -m validation.commission procedure",
                        "physical_execution":"NOT_RUN"},
            "phase11": {"community_profiles":"python3 -m rocm.community list",
                        "immutable_image_inspection":"python3 -m rocm.oci --help",
                        "selected_runtime_libraries":"python3 -m rocm.community_runtime --help",
                        "mxfp4_compile_and_cpu_reference":"python3 -m rocm.community_audit --help",
                        "firmware_variants":"python3 -m firmware.variants --help",
                        "controlled_benchmarks":"python3 -m benchmarks.community --help",
                        "runtime_binaries_included":False,"physical_execution":"NOT_RUN"},
            "host_installation": "user workspace only", "firmware_writes": "disabled"}


def source_files():
    git = ["git", "-C", str(ROOT)]
    if subprocess.check_output([*git, "status", "--porcelain", "--untracked-files=all"]):
        raise LabError("package a clean committed tree")
    sha = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    paths = subprocess.check_output([*git, "ls-files", "-z"]).decode().split("\0")[:-1]
    files = {path: ROOT / path for path in paths if included(path)}
    return sha, files


def add(archive, name, data, mode):
    info = tarfile.TarInfo(name)
    info.size, info.mode, info.mtime = len(data), mode, 0
    archive.addfile(info, io.BytesIO(data))


def llama_files(build):
    commit = json.loads((ROOT / "inference/model-lock.json").read_text())["llama_commit"]
    checked = subprocess.check_output(["git", "-C", str(build / "source"), "rev-parse", "HEAD"],
                                      text=True).strip()
    license_file = build / "source/LICENSE"
    if checked != commit or not license_file.read_text().startswith("MIT License\n"):
        raise LabError("llama.cpp checkout or redistribution notice differs from the pinned build")
    binary_dir = (build / "build/bin").resolve()
    files = {"bin/llama/LICENSE": license_file}
    for notice in sorted((build / "source/licenses").iterdir()):
        if notice.is_file() and not notice.is_symlink():
            files[f"bin/llama/licenses/{notice.name}"] = notice
    for name in sorted(LLAMA_EXECUTABLES | LLAMA_LIBRARIES):
        path = (binary_dir / name).resolve()
        if not path.is_relative_to(binary_dir):
            raise LabError("llama.cpp build member escapes its binary directory")
        files[f"bin/llama/{name}"] = path
    return commit, files


def previous_sdk_digest(path,expected):
    """Reject special files before hashing the exact retained archive."""
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as stream:
        metadata=os.fstat(stream.fileno())
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_size!=expected['bytes']:
            raise LabError('reuse requires a regular exact-size prior Phase10 SDK archive')
        return hashlib.file_digest(stream,'sha256').hexdigest()


def permitted_llama_member(name):
    path=PurePosixPath(name)
    return (safe_name(name) and (name in {'bin/llama/'+n for n in LLAMA_EXECUTABLES|LLAMA_LIBRARIES}
            or name=='bin/llama/LICENSE' or len(path.parts)==4 and path.parts[:3]==('bin','llama','licenses')))


def package(output, native=None, llama=None, vram=None, llama_sdk=None):
    if llama_sdk is None:return _package(output,native,llama,vram)
    if llama is not None:raise LabError('choose a build or an existing verified SDK, not both')
    output=ensure_outside_repo(Path(output));llama_sdk=Path(llama_sdk)
    if output.exists() or output.is_symlink():raise LabError('package reuse requires a new output archive')
    expected=json.loads((ROOT/'benchmarks/phase10/sdk.json').read_text())
    if llama_sdk.is_symlink() or previous_sdk_digest(llama_sdk,expected)!=expected['sha256']:
        raise LabError('reuse requires the exact prior verified Phase10 SDK archive')
    previous=verify(llama_sdk)
    commit=json.loads((ROOT/'inference/model-lock.json').read_text())['llama_commit']
    if previous['commit']!=expected['commit'] or previous.get('llama_cpp_commit')!=commit:
        raise LabError('prior llama artifact source binding differs')
    selected={r['path']:r for r in previous['artifacts'] if r['path'].startswith('bin/llama/')}
    if any(not permitted_llama_member(name) for name in selected):raise LabError('prior SDK has an unpermitted llama member')
    if not ({'bin/llama/'+n for n in LLAMA_EXECUTABLES|LLAMA_LIBRARIES}|LLAMA_REQUIRED_NOTICES).issubset(selected):
        raise LabError('prior SDK lacks required llama artifacts and notices')
    if shutil.disk_usage(output.parent).free<sum(row['bytes'] for row in selected.values())+MAX_TOTAL+1024**3:
        raise LabError('insufficient prior artifact reuse and archive reserve')
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        files={};temp=Path(temp)
        with safe_members(llama_sdk,max_expanded=MAX_TOTAL+8*1024**2,max_member=MAX_MEMBER) as members:
            for archive,item in members:
                if item.name not in selected:continue
                row=selected[item.name]
                if item.name in files or not item.isfile() or (item.size,item.mode)!=(row['bytes'],row['mode']):raise LabError('prior SDK changed after verification')
                target=temp/item.name;target.parent.mkdir(parents=True,exist_ok=True)
                with archive.extractfile(item) as source,target.open('xb') as result:shutil.copyfileobj(source,result)
                if hash_file(target)!=row['sha256']:raise LabError('reused llama payload differs from verified source')
                files[item.name]=target
        if set(files)!=set(selected) or not files['bin/llama/LICENSE'].read_text().startswith('MIT License\n'):
            raise LabError('complete prior permitted artifact set required')
        if previous_sdk_digest(llama_sdk,expected)!=expected['sha256']:raise LabError('prior SDK changed during artifact reuse')
        return _package(output,native,None,vram,(commit,files),{'sdk_sha256':expected['sha256'],'sdk_source_commit':previous['commit'],
            'scope':'EXACT_PREVIOUSLY_VERIFIED_ARTIFACT_REUSE','recompiled':False})


def _package(output, native=None, llama=None, vram=None, llama_override=None, reuse_provenance=None):
    commit, sources = source_files()
    if native is not None:
        values = list(native.glob("*-gfx900.out"))
        executable = native / "gfx900-ops"
        if len(values) != 1:
            raise LabError("expected one linked native operator code object")
        architecture = gfx900_elf(values[0])
        if values[0].read_bytes() not in executable.read_bytes():
            raise LabError("native code object is missing from the host executable")
        sources.update({"bin/gfx900-ops": executable, "bin/gfx900-ops.hsaco": values[0]})
    else:
        architecture = None
    vram_architecture = None
    if vram is not None:
        objects = list(vram.glob('*-gfx900.out'))
        executable = vram/'gfx900-vram'
        expected_sources = [hash_file(ROOT/'hip/vram.cpp'), hash_file(ROOT/'hip/collector_common.hpp')]
        if len(objects)!=1 or (vram/'SOURCE-SHA256').read_text().splitlines()!=expected_sources:
            raise LabError('VRAM build must match the current source and one native gfx900 object')
        vram_architecture = gfx900_elf(objects[0])
        if objects[0].read_bytes() not in executable.read_bytes():
            raise LabError('VRAM code object is absent from its host executable')
        sources.update({'bin/gfx900-vram':executable,'bin/gfx900-vram.hsaco':objects[0],
                        'bin/SOURCE-SHA256':vram/'SOURCE-SHA256','bin/SHA256SUMS':vram/'SHA256SUMS'})
    llama_commit = None
    if llama is not None:
        llama_commit, files = llama_files(llama)
        sources.update(files)
    elif llama_override is not None:
        llama_commit,files=llama_override;sources.update(files)
    if shutil.disk_usage(output.parent).free < MAX_TOTAL + 1024**3:
        raise LabError("insufficient archive destination reserve")
    entries = []
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp) / "bundle.tar.gz"
        with candidate.open("wb") as handle, gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0) as gz:
            with tarfile.open(mode="w|", fileobj=gz) as archive:
                for name, path in sorted(sources.items()):
                    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_MEMBER:
                        raise LabError(f"unsupported package member: {name}")
                    data = path.read_bytes()
                    executable = name in ("bin/gfx900-ops", "bin/gfx900-vram") or (
                        name.startswith("bin/llama/") and Path(name).name in LLAMA_EXECUTABLES)
                    mode = 0o755 if name.endswith(".sh") or executable else 0o644
                    entries.append({"path": name, "bytes": len(data), "mode": mode,
                                    "sha256": hashlib.sha256(data).hexdigest()})
                    add(archive, name, data, mode)
                manifest = {**stage_plan(), "schema": 1, "commit": commit, "artifacts": entries,
                            "native_operator_elf": architecture, "native_vram_elf": vram_architecture, "llama_cpp_commit": llama_commit,
                            "llama_reuse_provenance":reuse_provenance}
                add(archive, MANIFEST, (json.dumps(manifest, indent=2) + "\n").encode(), 0o644)
        verify(candidate)
        os.link(candidate, output)
    return {"archive": str(output), "sha256": hash_file(output), "bytes": output.stat().st_size,
            "commit": commit, "members": len(entries)}


def safe_name(name):
    path = PurePosixPath(name)
    return bool(path.parts and not path.is_absolute() and not {"..", "."}.intersection(path.parts)
                and str(path) == name and "\\" not in name)


def verify(path):
    found = {}
    total = 0
    with tarfile.open(path, "r:gz") as archive:
        text = None
        for item in archive:
            total += item.size
            if (not safe_name(item.name) or not item.isfile() or item.name in found or
                    not 0 <= item.size <= MAX_MEMBER or total > MAX_TOTAL or item.mode not in (0o644, 0o755)):
                raise LabError(f"unsafe bundle member: {item.name}")
            stream = archive.extractfile(item)
            if item.name == MANIFEST:
                if text is not None or item.size > 1024**2:
                    raise LabError("invalid bundle manifest extent")
                text = json.load(stream)
            else:
                found[item.name] = {"path": item.name, "bytes": item.size, "mode": item.mode,
                                    "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
    listed = text["artifacts"] if isinstance(text, dict) else []
    if (not listed or text.get("schema") != 1 or text.get("hardware_certification") != "NOT_RUN"
            or len(listed) != len(found) or {row["path"]: row for row in listed} != found):
        raise LabError("bundle manifest does not match the archive")
    return text


def stage(path, output):
    manifest = verify(path)
    if output.exists() or output.is_symlink():
        raise LabError("stage to a new directory")
    if shutil.disk_usage(output.parent).free < sum(r["bytes"] for r in manifest["artifacts"]) + 1024**3:
        raise LabError("insufficient extraction reserve")
    # Verify copied bytes again before publishing the directory.
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        candidate = Path(temp) / "sdk"
        candidate.mkdir(mode=0o700)
        expected = {row["path"]: row for row in manifest["artifacts"]}
        seen = set()
        with tarfile.open(path, "r:gz") as archive:
            for item in archive:
                row = expected.get(item.name)
                if item.name in seen or not item.isfile() or (row is None and item.name != MANIFEST):
                    raise LabError("archive changed after verification")
                seen.add(item.name)
                target = candidate / item.name
                target.parent.mkdir(parents=True, exist_ok=True)
                stream = archive.extractfile(item)
                if item.name == MANIFEST:
                    if item.size > 1024**2 or json.load(stream) != manifest:
                        raise LabError("archive manifest changed after verification")
                    target.write_text(json.dumps(manifest, indent=2) + "\n")
                else:
                    if (item.size, item.mode) != (row["bytes"], row["mode"]):
                        raise LabError("archive member metadata changed after verification")
                    with target.open("xb") as file:
                        shutil.copyfileobj(stream, file)
                    if target.stat().st_size != row["bytes"] or hash_file(target) != row["sha256"]:
                        raise LabError(f"extracted member mismatch: {item.name}")
                    target.chmod(item.mode)
        if seen != set(expected) | {MANIFEST}:
            raise LabError("archive is incomplete")
        output.mkdir(mode=0o700)
        created = output.lstat()
        try:
            candidate.rename(output)
        except OSError:
            if os.path.samestat(created, output.lstat()):
                output.rmdir()
            raise
    return {"status": "STAGED_EXPERIMENTAL", "directory": str(output), "commit": manifest["commit"]}


def uninstall(path, directory):
    manifest = verify(path)
    if directory.is_symlink():
        raise LabError("stage directory cannot be a symlink")
    directory = directory.resolve(strict=True)
    marker = directory / MANIFEST
    if marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 1024**2:
        raise LabError("missing staged SDK manifest")
    if json.loads(marker.read_text()) != manifest:
        raise LabError("staged SDK manifest differs from supplied archive")
    removed, preserved, parents = [], [], set()
    for row in manifest["artifacts"]:
        file = directory / row["path"]
        if not file.exists() and not file.is_symlink():
            continue
        if (file.is_symlink() or file.resolve() != file or not file.is_file()
                or file.stat().st_size != row["bytes"] or hash_file(file) != row["sha256"]):
            preserved.append(row["path"])
            continue
        file.unlink()
        removed.append(row["path"])
        parents.update(parent for parent in file.parents if parent != directory and parent.is_relative_to(directory))
    for parent in sorted(parents, key=lambda p: -len(p.parts)):
        if not parent.is_symlink() and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
    if not preserved:
        marker.unlink()
        if not any(directory.iterdir()):
            directory.rmdir()
    return {"status": "UNINSTALLED_MANAGED_FILES", "removed": removed, "modified_members_preserved": preserved}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("plan")
    for name in ("package", "verify", "stage", "uninstall"):
        action = sub.add_parser(name)
        action.add_argument("archive", type=Path)
        if name == "package":
            action.add_argument("--native-ops", type=Path)
            action.add_argument("--llama-build", type=Path)
            action.add_argument("--vram-build", type=Path)
            action.add_argument("--llama-sdk", type=Path, help="reuse permitted llama artifacts from the exact verified Phase10 SDK")
        elif name in ("stage", "uninstall"):
            action.add_argument("directory", type=Path)
            if name == "uninstall":
                action.add_argument("--confirm-delete", action="store_true", required=True)
    args = parser.parse_args()
    try:
        if args.action == "plan":
            output = stage_plan()
        elif args.action == "package":
            output = package(args.archive, args.native_ops, args.llama_build, args.vram_build, args.llama_sdk)
        elif args.action == "verify":
            manifest = verify(args.archive)
            output = {"status": "PASS", "sha256": hash_file(args.archive), "commit": manifest["commit"],
                      "members": len(manifest["artifacts"])}
        elif args.action == "stage":
            output = stage(args.archive, args.directory)
        else:
            output = uninstall(args.archive, args.directory)
        print(json.dumps(output, indent=2))
    except (ValueError, TypeError, KeyError, OSError, LabError, tarfile.TarError) as exc:
        parser.exit(2, f"SDK: {exc}\n")


if __name__ == "__main__":
    main()
