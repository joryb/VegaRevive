#!/usr/bin/env python3
"""VegaRevive X99-A restoration installer. All modes except --apply are non-deploying."""

import argparse
import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipapp
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "firmware/analysis/mi25-cu"
K = LAB / "kernel"
ART = LAB / "inference-8k-20261220/artifacts.json"
HOME = Path.home()
APP = HOME / ".local/share/vegarevive/ai"
UNIT = HOME / ".config/systemd/user/qwen3268.service"
DRIVER = Path("/usr/local/lib/vegarevive-dp-155")
KERNEL = "6.8.0-155-generic"
SERVICE = "vegarevive-dp-155.service"
NODE = "node-v24.24.0-linux-x64.tar.xz"
NODE_SHA = "e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17"
MODULE_SHA = "d5028a64d601a6657bd5227dfd2cb6e5097a0d35f8d4fc61ea8958a4f6b14a7a"
PACKAGES = (
    "ca-certificates curl xz-utils mesa-vulkan-drivers libvulkan1 linux-firmware "
    "lm-sensors libgomp1 libcurl4t64 zenity xdg-utils desktop-file-utils "
    "procps pciutils kmod git python3 dbus-user-session python3-gi python3-cairo python3-gi-cairo gir1.2-gtk-3.0 pkexec"
).split()
PAYLOAD = ROOT / "payload"
SYS = Path("/sys")
CARDS = {"03": ("0x06", "113-D0513500-S00", 110), "06": ("0x00", "113-D0513300-C104", 260)}


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def text(path):
    return path.read_text().strip() if path.exists() else ""


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_file(path, expected):
    require(path.is_file() and digest(path) == expected, f"Missing or incorrect SHA-256 for {path}")


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def output(*args):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return p.stdout.strip() if p.returncode == 0 else ""


def hardware(sysroot=SYS):
    dmi = sysroot / "class/dmi/id"
    checks = [
        (dmi / "board_vendor", "ASUSTeK COMPUTER INC."),
        (dmi / "board_name", "X99-A"),
        (dmi / "bios_version", "3801"),
    ]
    pci = sysroot / "bus/pci/devices"
    gt = pci / "0000:07:00.0"
    checks.extend([(gt / "vendor", "0x10de"), (gt / "device", "0x1287"), (gt / "boot_vga", "1")])
    for slot, (revision, bios, cap) in CARDS.items():
        dev = pci / f"0000:{slot}:00.0"
        for name, expected in dict(
            vendor="0x1002",
            device="0x6860",
            subsystem_vendor="0x1002",
            subsystem_device="0x0c35",
            revision=revision,
        ).items():
            checks.append((dev / name, expected))
        if (dev / "vbios_version").exists():
            checks.append((dev / "vbios_version", bios))
        for f in dev.glob("hwmon/hwmon*/power1_cap"):
            checks.append((f, str(cap_for(slot, cap, sysroot) * 1000000)))
    return [
        f"{p} expected {value}, got {text(p) or 'missing'}" for p, value in checks if text(p) != value
    ]


def platform_errors():
    errors = hardware()
    osinfo = platform.freedesktop_os_release()
    if (osinfo["ID"], osinfo["VERSION_ID"], platform.machine()) != ("ubuntu", "24.04", "x86_64"):
        errors.append("Requires Ubuntu 24.04 amd64")
    if platform.release() != KERNEL:
        errors.append(f"Boot the tested Ubuntu kernel {KERNEL} before applying")
    secure = list(SYS.glob("firmware/efi/efivars/SecureBoot-*"))
    if (
        len(secure) != 1
        or secure[0].read_bytes()[4:] != b"\0"
        or "[none]" not in text(SYS / "kernel/security/lockdown")
    ):
        errors.append("Requires verified UEFI Secure Boot off and no kernel lockdown")
    if (
        output("findmnt", "-no", "FSTYPE", "/") != "ext4"
        or output("findmnt", "-no", "TARGET", "-T", "/boot") != "/"
    ):
        errors.append("Expected the original ext4 root layout with /boot on root")
    for f in [Path("/boot") / (name + KERNEL) for name in ("vmlinuz-", "initrd.img-")]:
        if not f.is_file():
            errors.append(f"Missing {f}")
    if not Path("/etc/grub.d/41_custom").is_file() or not output("modinfo", "-n", "nct6775"):
        errors.append("Missing GRUB 41_custom or nct6775 kernel module")
    if (PAYLOAD / "board.sha256").exists():
        verify_file(SYS / "class/net/eno1/address", text(PAYLOAD / "board.sha256"))
    return errors


def live():
    return (
        all(
            text(SYS / "module/amdgpu/parameters" / name) == "Y"
            for name in ("vegarevive64", "vegarevive_green_dp")
        )
        and output("systemctl", "is-active", SERVICE) == "active"
        and "modules_load=nct6775" in text(Path("/proc/cmdline")).split()
    )


def cooling():
    fan = [p.parent for p in SYS.glob("class/hwmon/hwmon*/name") if text(p) == "nct6791"]
    require(len(fan) == 1 and text(fan[0] / "pwm4_mode") == "1", "Missing NCT6791 PWM4")
    require(
        output("systemctl", "is-active", "vr-wathai") == "active"
        and text(fan[0] / "pwm4_enable") == "1"
        and int(text(fan[0] / "fan4_input")) >= 2000,
        "Check PSU fan power, CHA_FAN3 tach/PWM and vr-wathai service",
    )
    for slot, (_, bios, cap) in CARDS.items():
        dev = SYS / f"bus/pci/devices/0000:{slot}:00.0"
        require(
            text(dev / "vbios_version") == bios and int(text(dev / "mem_info_vram_total")) >= 15 * 2**30,
            f"MI25 {slot} firmware or memory mismatch",
        )
        (h,) = (dev / "hwmon").glob("hwmon*")
        require(
            text(h / "power1_cap") == str(cap_for(slot, cap, SYS) * 1000000)
            and text(h / "power1_cap_default") == str(cap * 1000000),
            "Unexpected GPU power cap",
        )
        for i, label in enumerate(("edge", "junction", "mem"), 1):
            require(
                text(h / f"temp{i}_label") == label and 1000 <= int(text(h / f"temp{i}_input")) < 70000,
                f"Invalid or hot {slot} {label}",
            )


def missing_packages():
    status = output("dpkg-query", "-W", "-f=${Package} ${db:Status-Status}\\n")
    return sorted(
        set(PACKAGES) - {s.split()[0] for s in status.splitlines() if s.endswith(" installed")}
    )


def module_source(args):
    return args.module or next(
        (p for p in (PAYLOAD / "display.ko", DRIVER / "display.ko") if p.is_file()), None
    )


def grub(uuid):
    require(
        re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", uuid),
        "Cannot identify root filesystem UUID",
    )
    return (K / "wathai/custom.cfg.example").read_text().replace("REPLACE_WITH_ROOT_UUID", uuid)


ASTRA_DIR = Path("/usr/local/lib/vegarevive-astra")
ASTRA_FILES = {
    ASTRA_DIR / name: HERE / "astra" / name
    for name in ("settings.py", "astra.py", "astra.svg", "qwen.py", "inference.py")
}
ASTRA_FILES[Path("/usr/local/share/applications/vegarevive-astra.desktop")] = (
    HERE / "astra/vegarevive-astra.desktop"
)


def cap_for(slot, default, sysroot):
    state = Path("/run/vegarevive-astra") / ("cap" + slot)
    if sysroot == SYS and state.is_file():
        require(
            state.stat().st_uid == 0 and not state.stat().st_mode & 0o022 and not state.is_symlink(),
            "Unsafe cap record",
        )
        new = int(text(state))
        require(0 < new <= default, "Cap exceeds OEM limit")
        return new
    return default


def system_files(module, tmp):
    w = K / "wathai"
    verify_file(module, MODULE_SHA)
    config = tmp / "custom.cfg"
    config.write_text(grub(output("findmnt", "-no", "UUID", "/")))
    run("grub-script-check", config)
    return {
        **ASTRA_FILES,
        DRIVER / "display.ko": module,
        DRIVER / "SHA256SUMS": K / "display/MODULES.sha256",
        Path("/usr/lib/systemd/system") / SERVICE: K / "display" / SERVICE,
        Path("/usr/local/lib/vr-wathai/control.py"): w / "control.py",
        Path("/etc/systemd/system/vr-wathai.service"): w / "vr-wathai.service",
        Path("/etc/sensors.d/vegarevive-x99a.conf"): w / "vegarevive-x99a.conf",
        Path("/boot/grub/custom.cfg"): config,
    }


def changes(files):
    todo = {}
    for dest, src in files.items():
        require(not dest.is_symlink(), f"Unexpected symlink {dest}")
        if dest.exists():
            same = text(src) == text(dest) if dest.name == "custom.cfg" else digest(src) == digest(dest)
            require(same, f"Existing file differs, refusing to overwrite {dest}")
        else:
            todo[dest] = src
    return todo


def system_install(todo):
    # Never replace the distribution driver, change GRUB_DEFAULT or load a module live.
    added = []
    enabled = output("systemctl", "is-enabled", "vr-wathai") == "enabled"
    try:
        for dest, src in todo.items():
            run(
                "sudo",
                "install",
                "-D",
                "-m",
                "0755" if dest == ASTRA_DIR / "settings.py" else "0644",
                src,
                dest,
            )
            added.append(dest)
        if todo:
            run("sudo", "systemctl", "daemon-reload")
        if not enabled:
            run("sudo", "systemctl", "enable", "vr-wathai.service")
    except BaseException:
        for dest in reversed(added):
            subprocess.run(["sudo", "rm", "-f", "--", dest])
        subprocess.run(["sudo", "systemctl", "daemon-reload"])
        raise


def assets():
    metadata = json.loads(ART.read_text())
    yield "runtime.tar.gz", metadata["runtime"]["sha256"], metadata["runtime"]["url"]
    yield NODE, NODE_SHA, "https://nodejs.org/dist/v24.24.0/" + NODE
    for item in [*metadata["models"], metadata["vision"]]:
        if item["filename"].startswith(("Qwen4", "mmproj-Qwen4")):
            yield (
                item["filename"],
                item["sha256"],
                (
                    "https://huggingface.co/"
                    + item["repository"]
                    + "/resolve/"
                    + item["revision"]
                    + "/"
                    + item["filename"]
                ),
            )


def obtain(cache, name, sha, url):
    target = cache / name
    if not target.exists():
        cache.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(target.suffix + ".part")
        run(
            "curl",
            "-fL",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--retry",
            "3",
            "-C",
            "-",
            "-o",
            partial,
            url,
        )
        verify_file(partial, sha)
        partial.rename(target)
    else:
        verify_file(target, sha)
    return target


def unpack(src, dest, inner, program):
    if dest.exists():
        require(
            text(dest / ".archive") == digest(src) and (dest / program).is_file(),
            f"Unexpected existing installation {dest}",
        )
        return
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        with tarfile.open(src) as archive:
            archive.extractall(td, filter="data")
        folder = Path(td) / inner
        require((folder / program).is_file(), f"Archive lacks {program}")
        (folder / ".archive").write_text(digest(src))
        folder.rename(dest)


def app_files():
    for name in ("chat3268.py", "qwen-local", "claude-qwen"):
        yield HERE / name, Path(name)
    for mod in ("__init__", "thermal", "stability", "sysfs", "workloads", "trial", "admission"):
        path = Path("control") / (mod + ".py")
        yield ROOT / path, path


def write_new(path, data, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        require(not path.is_symlink() and path.read_bytes() == data, f"Conflict at {path}")
    else:
        with path.open("xb") as f:
            f.write(data)
    path.chmod(mode)


def tool_env(app):
    os.environ["PATH"] = str(app / "node/bin") + ":" + str(app / "tools/bin") + ":" + os.environ["PATH"]


def space_needed(app, cache):
    # Leave room for tools, extraction, and metadata on the app volume.
    reserve = 2 * 1024**3
    cache.mkdir(parents=True, exist_ok=True)
    same_device = cache.stat().st_dev == app.stat().st_dev
    download = copy = 0
    metadata = json.loads(ART.read_text())
    for item in [*metadata["models"], metadata["vision"]]:
        name = item["filename"]
        if not name.startswith(("Qwen4", "mmproj-Qwen4")) or (app / name).exists():
            continue
        if not (cache / name).exists():
            download += item["size"]
        if not same_device:
            copy += item["size"]
    require(
        shutil.disk_usage(app).free >= reserve + (download if same_device else copy),
        "Insufficient disk space for Qwen and the runtime",
    )
    require(shutil.disk_usage(cache).free >= download, "Insufficient model cache space")


def prepare(app, cache):
    app.mkdir(parents=True, exist_ok=True, mode=0o700)
    require(not app.is_symlink() and app.stat().st_uid == os.getuid(), "Unexpected application owner")
    app.chmod(0o700)
    space_needed(app, cache)
    for src, rel in app_files():
        write_new(app / rel, src.read_bytes(), 0o700 if len(rel.parts) == 1 else 0o600)
    for name, sha, url in assets():
        print("Checking", name, flush=True)
        src = next((f for f in (app / name, PAYLOAD / name, cache / name) if f.exists()), None)
        if src:
            verify_file(src, sha)
        else:
            src = obtain(cache, name, sha, url)
        if name == NODE:
            unpack(src, app / "node", NODE.removesuffix(".tar.xz"), "bin/node")
        elif name == "runtime.tar.gz":
            unpack(src, app / "runtime", "llama-b13548", "llama-server")
        else:
            dest = app / name
            if not dest.exists():
                try:
                    os.link(src, dest)
                except OSError:
                    tmp = app / (name + ".part")
                    shutil.copyfile(src, tmp)
                    verify_file(tmp, sha)
                    tmp.rename(dest)
            write_new(app / (name + ".verified"), sha.encode())
    tool_env(app)
    require(output("node", "--version") == "v24.24.0", "Node installation failed")
    if not (app / "tools/bin/ccr").exists() or not (app / "tools/bin/claude").exists():
        run(
            "npm",
            "install",
            "--global",
            "--prefix",
            app / "tools",
            "--no-fund",
            "--no-audit",
            "--allow-scripts=better-sqlite3",
            "@musistudio/claude-code-router@3.1.6",
            "@anthropic-ai/claude-code@2.1.353",
        )
    require(
        json.loads(
            (app / "tools/lib/node_modules/@musistudio/claude-code-router/package.json").read_text()
        )["version"]
        == "3.1.6",
        "CCR package version mismatch",
    )
    run(
        "node",
        "-e",
        "require('better-sqlite3')(':memory:').close()",
        cwd=app / "tools/lib/node_modules/@musistudio/claude-code-router",
    )
    run("claude", "--version", env=dict(os.environ, HOME=str(app)))
    run("ccr", "--help", stdout=subprocess.DEVNULL)
    run(sys.executable, "-c", "from control.thermal import supervise, KernelFaultMonitor", cwd=app)
    run(
        app / "runtime/llama-server",
        "--version",
        env=dict(
            os.environ,
            LD_LIBRARY_PATH=str(app / "runtime"),
            VK_DRIVER_FILES="/usr/share/vulkan/icd.d/radeon_icd.json",
        ),
    )
    key = app / "chat3268.key"
    if not key.exists():
        write_new(key, (secrets.token_hex(24) + "\n").encode())
    require(
        not key.is_symlink() and len(text(key)) >= 32 and not key.stat().st_mode & 0o077,
        "Missing or insecure Qwen key",
    )


def install_user(app):
    import router

    require(re.fullmatch(r"/[\w./-]+", str(app)), "Unsupported home path for systemd")
    unit = (HERE / "qwen3268.service").read_text().replace("@APP@", str(app))
    write_new(UNIT, unit.encode())
    for name in ("claude-qwen", "qwen-local"):
        link = HOME / ".local/bin" / name
        link.parent.mkdir(parents=True, exist_ok=True)
        if not link.is_symlink():
            link.symlink_to(app / name)
        require(link.resolve() == app / name, f"Conflict at {link}")
    for action, title in [
        ("open", "Qwen Local"),
        ("key", "Qwen Local Key"),
        ("stop", "Stop Qwen Local"),
    ]:
        entry = f"""[Desktop Entry]
Type=Application
Name={title}
Exec={app}/qwen-local {action}
Icon=internet-chat
Terminal=false
Categories=Utility;
"""
        launcher = HOME / ".local/share/applications" / f"qwen3268-{action}.desktop"
        write_new(launcher, entry.encode(), 0o644)
        run("desktop-file-validate", launcher)
        if action == "open" and (HOME / "Desktop").is_dir():
            write_new(HOME / "Desktop/Qwen-Local.desktop", entry.encode(), 0o755)
    router.configure(app)
    run("systemctl", "--user", "daemon-reload")


def check_stack(app, full=False):
    import router

    managed = app == APP
    if managed:
        tool_env(app)
    require((HOME / ".local/bin/claude-qwen").is_file(), "Missing claude-qwen launcher")
    require(
        (app / "qwen-local").is_file() and (app / "chat3268.py").is_file(), "Incomplete server scripts"
    )
    for name in ("node", "npm", "claude", "ccr"):
        require(shutil.which(name), f"Missing {name}")
    for name, sha, _ in assets():
        if name.endswith(".gguf"):
            require(
                text(app / (name + ".verified")) == sha and (app / name).is_file(), f"Missing {name}"
            )
            if full:
                verify_file(app / name, sha)
    require((app / "runtime/llama-server").is_file(), "Missing llama-server")
    require(output("systemctl", "--user", "is-active", "qwen3268") == "active", "Qwen Local inactive")
    require((app / "chat-ready").is_file(), "Qwen placement check pending or failed")
    req = router.urllib.request.Request(
        router.LOCAL + "/models", headers={"Authorization": "Bearer " + text(app / "chat3268.key")}
    )
    with router.http.open(req, timeout=6) as response:
        require(b"qwen-local" in response.read(), "Qwen model alias missing")
    props = router.urllib.request.Request("http://127.0.0.1:8080/props", headers=req.headers)
    with router.http.open(props, timeout=10) as response:
        data = json.load(response)
    require(data.get("modalities", {}).get("vision") is True, "Vision encoder inactive")
    require(data["default_generation_settings"]["n_ctx"] == 65536, "Expected 65536 context")
    router.verify(app / "router" if managed else HOME)
    print("Verified Qwen API, vision, 65536 context allocation, CCR gateway and isolated Qwen profile")


def pack(path, module, cache):
    require(not path.exists(), "Choose a new installer filename")
    verify_file(module, MODULE_SHA)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for f in [
            *ASTRA_FILES.values(),
            HERE / "workstation.py",
            HERE / "router.py",
            HERE / "qwen3268.service",
            *[src for src, _ in app_files()],
            ART,
            K / "display/MODULES.sha256",
            K / "display" / SERVICE,
            *[
                K / "wathai" / n
                for n in (
                    "vr-wathai.service",
                    "control.py",
                    "custom.cfg.example",
                    "vegarevive-x99a.conf",
                )
            ],
        ]:
            target = stage / f.relative_to(ROOT)
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(f, target)
        payload = stage / "payload"
        payload.mkdir()
        shutil.copyfile(module, payload / "display.ko")
        (payload / "board.sha256").write_text(digest(SYS / "class/net/eno1/address"))
        for name, sha, url in list(assets())[:2]:
            shutil.copyfile(obtain(cache, name, sha, url), payload / name)
        (stage / "__main__.py").write_text("""import sys, tempfile, zipfile, runpy
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
    with zipfile.ZipFile(sys.argv[0]) as archive:
        archive.extractall(td)
    folder=Path(td)/'scripts/workstation'
    sys.path.insert(0,str(folder))
    runpy.run_path(str(folder/'workstation.py'),run_name='__main__')
""")
        zipapp.create_archive(stage, target=path, interpreter="/usr/bin/python3", compressed=True)
        path.chmod(0o700)
    print("Private installer. Contains a local hardware identifier digest and donor-derived driver.")
    print(digest(path), path)


def known_app():
    if UNIT.exists():
        directory = next(
            (
                line.split("=", 1)[1]
                for line in text(UNIT).splitlines()
                if line.startswith("WorkingDirectory=")
            ),
            "",
        )
        require(
            directory and Path(directory).is_absolute() and Path(directory).is_relative_to(HOME),
            f"Unrecognized user service {UNIT}",
        )
        return Path(directory)
    return APP


def preflight_user(app):
    require(output("systemctl", "--user", "show-environment"), "Run from the logged-in desktop account")
    expected = (HERE / "qwen3268.service").read_text().replace("@APP@", str(app))
    require(not UNIT.exists() or text(UNIT) == expected.strip(), f"Conflicting systemd unit {UNIT}")
    if app == APP:
        for name in ("claude-qwen", "qwen-local"):
            p = HOME / ".local/bin" / name
            require(
                not (p.exists() or p.is_symlink()) or p.resolve() == app / name,
                f"Conflicting launcher {p}",
            )
        if not UNIT.exists():
            import socket

            for port in (8080, 3456, 3458):
                with socket.socket() as sock:
                    require(sock.connect_ex(("127.0.0.1", port)) != 0, f"Port {port} is already in use")


def start(app):
    if app == APP:
        tool_env(app)
    elif (
        output("systemctl", "--user", "is-active", "qwen3268") == "active"
        and (app / "chat-ready").exists()
    ):
        try:
            check_stack(app)
            return
        except OSError:
            run("ccr", "start", "--no-open", stdout=subprocess.DEVNULL)
    else:
        run("ccr", "start", "--no-open", stdout=subprocess.DEVNULL)
    run("systemctl", "--user", "start", "qwen3268")
    import time

    for _ in range(180):
        if (app / "chat-ready").exists():
            check_stack(app)
            return
        require(
            output("systemctl", "--user", "is-active", "qwen3268") == "active",
            "Server stopped. Check fan, power and journal before retrying.",
        )
        time.sleep(1)
    raise RuntimeError("Server readiness timeout")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", "--dry-run", action="store_true", help="Print preflight without changes (default)"
    )
    mode.add_argument(
        "--apply", action="store_true", help="Install missing components, preserving existing profiles"
    )
    mode.add_argument(
        "--verify", action="store_true", help="Check live stack and rehash all Qwen shards"
    )
    mode.add_argument(
        "--pack", type=Path, help="Build one private self-extracting workstation installer"
    )
    parser.add_argument(
        "--cache", type=Path, default=HOME / ".cache/vegarevive", help="Model and archive cache"
    )
    parser.add_argument("--module", type=Path, help="Reviewed private display.ko with pinned SHA-256")
    parser.add_argument(
        "--confirm-wiring",
        action="store_true",
        help="Confirm PSU-supplied Wathai with PWM and tach on CHA_FAN3, forced airflow on both boards",
    )
    args = parser.parse_args()
    os.umask(0o077)
    require(os.geteuid() != 0, "Run as the desktop user. Only host installation uses sudo.")
    module = module_source(args)
    errors = platform_errors()
    for error in errors:
        print("BLOCKED", error)
    require(not errors, "Host mismatch. No changes made.")
    print("Matched ASUS X99-A 3801, Ubuntu 24.04", KERNEL, "Brown 03, Green 06, GT 730 07")
    require(module, "Use the private package or supply a verified --module")
    if args.pack:
        require(live(), "Only export from a verified active profile")
        cooling()
        pack(args.pack, module, args.cache)
        return
    with tempfile.TemporaryDirectory() as tmp:
        todo = changes(system_files(module, Path(tmp)))
        missing = missing_packages()
        app = known_app()
        preflight_user(app)
        print("Missing Ubuntu packages:", ", ".join(missing) or "none")
        print("System files to install:", ", ".join(map(str, todo)) or "none")
        print("Driver profile:", "loaded" if live() else "requires manual GRUB selection after setup")
        print("Cooling:", output("systemctl", "is-active", "vr-wathai") or "inactive")
        print("User stack:", app, "(existing)" if UNIT.exists() else "(new)")
        if app == APP:
            tool_env(app)
        print(
            "Commands:",
            ", ".join(
                k + "=" + str(shutil.which(k) or "install") for k in ("node", "npm", "claude", "ccr")
            ),
        )
        if args.verify:
            require(not todo and not missing and live(), "Installation incomplete")
            cooling()
            check_stack(app, full=True)
            return
        if not args.apply:
            if live() and not todo:
                cooling()
                if UNIT.exists() and output("systemctl", "--user", "is-active", "qwen3268") == "active":
                    check_stack(app)
            print("Read-only preflight finished. Run --apply to install.")
            return
        enabled = output("systemctl", "is-enabled", "vr-wathai") == "enabled"
        if todo or not enabled or not live():
            require(
                args.confirm_wiring, "Verify physical airflow and fan wiring before --confirm-wiring"
            )
        if not live() or DRIVER / "display.ko" in todo or Path("/boot/grub/custom.cfg") in todo:
            require(
                (PAYLOAD / "board.sha256").exists(),
                "Build --pack on the original workstation before restoring",
            )
        if missing:
            run("sudo", "apt-get", "update")
            run("sudo", "apt-get", "install", "--no-remove", "-y", *missing)
            require(not missing_packages(), "Dependencies still missing")
        if app == APP:
            prepare(app, args.cache)
        if todo or not enabled:
            system_install(todo)
        if not live():
            print("Host staged. Reboot manually with GT 730, choose vr-dp-fans-155, then rerun --apply.")
            return
        if output("systemctl", "is-active", "vr-wathai") != "active":
            require(args.confirm_wiring, "Verify wiring before starting vr-wathai")
            run("sudo", "systemctl", "start", "vr-wathai.service")
        cooling()
        if app == APP:
            install_user(app)
        if (HOME / "Desktop").is_dir():
            shortcut = HOME / "Desktop/VegaRevive-Astra.desktop"
            write_new(shortcut, (HERE / "astra/vegarevive-astra.desktop").read_bytes(), 0o755)
        start(app)
        print("Ready at http://localhost:8080/ and via claude-qwen")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit("VegaRevive stopped: " + str(exc))
