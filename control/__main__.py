"""VegaRevive Control Center CLI."""

import argparse
import json
import os
from pathlib import Path
import shutil
import signal

from .sysfs import ControlError, PCI_ROOT, device_at, inventory
from .trial import recover, run

STATE = Path("/var/lib/vegarevive/trials")


def interrupted(_signum, _frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    inspect = commands.add_parser("inspect")
    inspect.add_argument("bdf")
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
            report = device_at(PCI_ROOT, args.bdf).snapshot()
        else:
            if not args.apply_runtime:
                raise ControlError("explicit --apply-runtime is required for a hardware change")
            if os.geteuid() != 0:
                raise ControlError("use an authorized local root operator for sysfs writes")
            device = device_at(PCI_ROOT, args.bdf)
            state = STATE / args.bdf
            if args.command == "recover":
                report = recover(device, state)
            else:
                if args.hip_index < 0 or not shutil.which("hipcc") or not os.access("/dev/kfd", os.R_OK | os.W_OK):
                    raise ControlError("explicit HIP index, hipcc and accessible /dev/kfd are required")
                if "HSA_OVERRIDE_GFX_VERSION" in os.environ:
                    raise ControlError("native trial cannot use HSA_OVERRIDE_GFX_VERSION")
                signal.signal(signal.SIGTERM, interrupted)
                report = run(device, state, json.loads(args.envelope.read_text()),
                             args.microwatts, args.hip_index, args.seconds)
    except (ControlError, OSError, ValueError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Interrupted. Check the recovery journal before restarting experiments.\n")
    print(json.dumps(report, indent=2))
    if report.get("status") == "FAIL":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
