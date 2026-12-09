#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
case "${1:-}" in
    --operator-prefix) exec python3 "$root/scripts/install-operator.py" --uninstall "${2:?operator prefix required}" ;;
    --runtime|--root) PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m sdk.manager --uninstall "$@" ;;
    --clean-hip) PYTHONPATH="$root${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m rocm.lab clean "${@:2}" ;;
    "") printf '%s\n' 'No production VegaRevive installation exists. Staged products are contained in their selected directories.' ;;
    *) printf '%s\n' 'Usage: ./uninstall.sh --operator-prefix DIRECTORY | --clean-hip DIRECTORY --confirm-delete' >&2
        exit 64 ;;
esac
