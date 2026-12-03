"""VegaRevive Control Center CLI."""

import argparse
import json
import os
from pathlib import Path
import signal

from .adapters import discover, plan
from .admission import bounded_bytes, live_vbios_digest, regular_file, strict_json
from .sysfs import ControlError, PCI_ROOT, device_at, inventory
from .trial import recover_hardware, run_hardware


def interrupted(_signum, _frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("bdf")
    inspect.add_argument("--live-vbios", action="store_true", help="read the DRM-mapped VBIOS digest")
    inspect.add_argument("--adapters", action="store_true", help="show documented read/write semantics")
    preview = commands.add_parser("plan")
    preview.add_argument("bdf")
    preview.add_argument("adapter")
    preview.add_argument("request", type=Path)
    trial = commands.add_parser("trial-power")
    trial.add_argument("bdf")
    trial.add_argument("--envelope", type=Path, required=True)
    trial.add_argument("--microwatts", type=int, required=True)
    trial.add_argument("--hip-index", type=int, required=True)
    trial.add_argument("--seconds", type=int, default=60)
    trial.add_argument("--apply-runtime", action="store_true")
    restore = commands.add_parser("recover")
    restore.add_argument("bdf")
    restore.add_argument("--apply-runtime", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "list":
            report = inventory()
        elif args.command == "inspect":
            device = device_at(PCI_ROOT, args.bdf)
            report = device.snapshot()
            if args.live_vbios:
                report["runtime_vbios_sha256"] = live_vbios_digest(device)
            if args.adapters:
                report["adapters"] = discover(report)
        elif args.command == "plan":
            snapshot = device_at(PCI_ROOT, args.bdf).snapshot()
            with regular_file(args.request) as handle:
                report = plan(snapshot, args.adapter, strict_json(bounded_bytes(handle)))
        else:
            if not args.apply_runtime:
                raise ControlError("explicit --apply-runtime is required for a hardware change")
            if os.geteuid() != 0:
                raise ControlError("use an authorized local root operator for sysfs writes")
            device = device_at(PCI_ROOT, args.bdf)
            if args.command == "recover":
                report = recover_hardware(device)
            else:
                if args.hip_index < 0:
                    raise ControlError("explicit nonnegative HIP index required")
                if "HSA_OVERRIDE_GFX_VERSION" in os.environ:
                    raise ControlError("native trial cannot use HSA_OVERRIDE_GFX_VERSION")
                signal.signal(signal.SIGTERM, interrupted)
                report = run_hardware(device, args.envelope, args.microwatts, args.hip_index, args.seconds)
    except (ControlError, OSError, ValueError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Interrupted. Check the recovery journal before restarting experiments.\n")
    print(json.dumps(report, indent=2))
    if report.get("status") == "FAIL":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
