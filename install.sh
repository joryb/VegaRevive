#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in
    --workstation) shift; exec python3 "$root/scripts/workstation/workstation.py" "$@" ;;
    --operator-prefix) exec python3 "$root/scripts/install-operator.py" "${2:?new user prefix required}" "${@:3}" ;;
    --plan|--check|--dry-run|--runtime|--rollback|--uninstall|--recover|--verify|--root|--experimental|--bundle|--yes|--cache|--offline|--help)
        PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m sdk.manager "$@" ;;
    --stage-vulkan) exec "$root/inference/stage-vulkan-noble.sh" "${@:2}" ;;
    --stage-hip) PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m rocm.lab stage "${@:2}" ;;
    "") printf '%s\n' 'BLOCKED: no hardware-validated gfx900 installation manifest exists. Run ./install.sh --plan for host diagnostics.' >&2
        exit 2 ;;
    *) printf '%s\n' 'Usage: ./install.sh [--plan [--output report.json] | --stage-vulkan NEW_DIRECTORY | --stage-hip NEW_DIRECTORY [--with-blas|--with-hipblas]]' >&2
        exit 64 ;;
esac
