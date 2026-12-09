"""Verify pinned GGUF variants and run reproducible CPU inference in a local lab."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

from rocm.lab import LabError, ensure_outside_repo, hash_file, verify_file

LOCK = Path(__file__).with_name("model-lock.json")
PROMPT = "Once upon a time"
TOKEN_COUNT = 8
BDF = re.compile(r"[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]")


def acquire_model(work, record, offline):
    model = work / record["file"]
    if not model.exists():
        if offline:
            raise LabError(f"missing offline model: {model.name}")
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            candidate = Path(tmp) / model.name
            with urllib.request.urlopen(record["url"], timeout=20) as connection:
                if urllib.parse.urlsplit(connection.geturl()).scheme != "https":
                    raise LabError("model download requires HTTPS")
                candidate.write_bytes(connection.read(record["bytes"] + 1))
            verify_file(candidate, record)
            candidate.rename(model)
    verify_file(model, record)
    return model


def binary_version(binary, commit):
    output = subprocess.check_output([binary, "--version"], stderr=subprocess.STDOUT, text=True,
                                     timeout=15, env=inference_environment())
    if f"commit {commit[:7]})" not in output:
        raise LabError(f"{binary.name} does not report the pinned build commit")
    return next(line for line in output.splitlines() if f"commit {commit[:7]})" in line)


def quantize(quantizer, model, work, variants, commit):
    output = {}
    for name, record in variants.items():
        path = work / record["file"]
        if not path.exists():
            with tempfile.TemporaryDirectory(dir=work) as tmp:
                candidate = Path(tmp) / path.name
                logfile = work / f"quantize-{name}.log"
                with logfile.open("a+b") as log:
                    start = log.tell()
                    subprocess.run([quantizer, model, candidate, name, "1"], stdout=log,
                                   stderr=subprocess.STDOUT, check=True, timeout=60,
                                   env=inference_environment())
                    log.seek(start)
                    if f"commit {commit[:7]})".encode() not in log.read():
                        raise LabError(f"quantizer build did not report the pinned commit, see {logfile}")
                verify_file(candidate, record)
                candidate.rename(path)
        verify_file(path, record)
        output[name] = path
    return output


def request(port, api_key, route, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(f"http://127.0.0.1:{port}{route}", data=data, headers={
        "Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=4) as response:
        return json.loads(response.read(1024 * 1024))


def inference_environment():
    return {k: v for k, v in os.environ.items() if not k.startswith(("LLAMA_", "GGML_"))}


def select_vulkan_device(output, bdf):
    if not BDF.fullmatch(bdf):
        raise LabError("expected a lowercase PCI BDF such as 0000:03:00.0")
    devices = []
    for row in output.splitlines():
        parts = row.split("\t")
        if len(parts) != 4:
            raise LabError(f"invalid Vulkan discovery row: {row!r}")
        name, address, free, total = parts
        if not re.fullmatch(r"Vulkan[0-9]+", name) or not free.isdecimal() or not total.isdecimal():
            raise LabError(f"invalid Vulkan discovery row: {row!r}")
        if address == bdf:
            devices.append({"name": name, "bdf": address, "free_bytes": int(free), "total_bytes": int(total)})
    if len(devices) != 1:
        raise LabError(f"expected one supported Vulkan device at {bdf}, found {len(devices)}")
    return devices[0]


def discover_vulkan(binary, bdf):
    output = subprocess.check_output([binary], env=inference_environment(), text=True, timeout=15)
    return select_vulkan_device(output, bdf)


def discover_vulkan_group(binary, bdfs):
    if not isinstance(bdfs,list) or not 1<=len(bdfs)<=4 or len(set(bdfs))!=len(bdfs):raise LabError('unique selected BDF list required')
    output=subprocess.check_output([binary],env=inference_environment(),text=True,timeout=15)
    devices=[select_vulkan_device(output,bdf) for bdf in bdfs]
    if len({d['name'] for d in devices})!=len(devices):raise LabError('one Vulkan index maps to multiple PCI devices')
    return devices


@contextmanager
def server_session(binary, model, logfile, work, device=None, observer=None, configuration=None,
                   *, backend='vulkan', workload_env=None):
    # Popen changes cwd to the run directory. Bind caller-relative artifacts
    # before that transition so a relocated SDK can use --bin bin/llama.
    binary=Path(binary).absolute();model=Path(model).absolute()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    key = secrets.token_urlsafe(32)
    env = inference_environment() if workload_env is None else workload_env.copy()
    env["LLAMA_API_KEY"] = key
    from .configuration import device_argument
    devices=device if isinstance(device,list) else [device] if device else []
    device_name=device_argument(devices,configuration or {},backend=backend) if devices else 'none'
    argv = [binary, "--host", "127.0.0.1", "--port", str(port), "--no-webui", "--model", model,
            "--device", device_name, "--gpu-layers", "999" if device else "0",
            "--ctx-size", "256", "--parallel", "1",
            "--threads", "1", "--threads-batch", "1"]
    if configuration is not None:
        from .configuration import arguments
        configured=arguments(configuration,gpu=device is not None)
        # Replace existing defaults rather than passing duplicate flags.
        for flag in ("--gpu-layers","--ctx-size"):
            index=argv.index(flag);del argv[index:index+2]
        argv+=configured
    with logfile.open("xb") as log, subprocess.Popen(argv, cwd=work, env=env,
            stdout=log, stderr=subprocess.STDOUT) as server:
        try:
            deadline = time.monotonic() + 30
            while True:
                if server.poll() is not None or time.monotonic() >= deadline:
                    raise LabError(f"llama-server failed to start, see {logfile}")
                try:
                    if request(port, key, "/health").get("status") == "ok":
                        break
                except (OSError, ValueError):
                    pass
                time.sleep(0.1)
            if observer is not None: observer(server.pid)
            yield port, key
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def checked_tokens(first, second, expected=None):
    if any(not isinstance(row, list) or len(row) != TOKEN_COUNT or
           any(type(value) != int or value < 0 for value in row) for row in (first, second)):
        raise LabError("inference did not return the required number of valid token IDs")
    if first != second or (expected is not None and first != expected):
        raise LabError(f"CPU token mismatch: {first} versus {second}, expected {expected}")
    return first


def run_reference(work, binaries, offline, lock, bdf=None):
    server = binaries / "llama-server"
    version = binary_version(server, lock["llama_commit"])
    device = discover_vulkan(binaries / "vr-vulkan-devices", bdf) if bdf else None
    model = acquire_model(work, lock["model"], offline)
    variants = quantize(binaries / "llama-quantize", model, work, lock["variants"], lock["llama_commit"])
    backend = "vulkan" if device else "cpu"
    status = "VULKAN_NUMERICAL_PASS" if device else "CPU_REFERENCE_PASS"
    report = {"backend": backend, "status": status, "device": device, "llama_commit": lock["llama_commit"],
              "llama_version": version, "server_sha256": hash_file(server), "models": {}}
    request_body = {"prompt": PROMPT, "n_predict": TOKEN_COUNT, "seed": 1, "temperature": 0,
                    "return_tokens": True, "cache_prompt": False}
    report["completion_request"] = request_body
    run = Path(tempfile.mkdtemp(prefix=f"{backend}-reference-", dir=work))
    for name, path in {"F32": model, **variants}.items():
        logfile = run / f"{name}.log"
        with server_session(server, path, logfile, work, device) as (port, key):
            generated = [request(port, key, "/completion", request_body).get("tokens") for _ in range(2)]
        if device and not re.search(r"offloaded [1-9][0-9]*/[1-9][0-9]* layers to GPU", logfile.read_text()):
            raise LabError(f"Vulkan run did not report any GPU-layer offload, see {logfile}")
        expected = lock["expected_tokens"][name]
        report["models"][name] = {"tokens": checked_tokens(*generated, expected),
                                  "file": path.name, "sha256": hash_file(path), "repeats": 2}
    (run / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_cache", type=Path)
    parser.add_argument("--bin", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--gpu-pci", metavar="BDF", help="test an explicitly selected Vulkan GPU against CPU tokens")
    args = parser.parse_args()
    try:
        work = ensure_outside_repo(args.model_cache)
        work.mkdir(mode=0o700, exist_ok=True)
        report = run_reference(work, args.bin.resolve(), args.offline, json.loads(LOCK.read_text()), args.gpu_pci)
        print(json.dumps(report, indent=2))
    except (OSError, ValueError, LabError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"Inference check failed: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
