#!/usr/bin/env bash
set -euo pipefail
umask 077
dest=${1:?provide a new virtual environment path}
[[ ! -e $dest && ! -L $dest ]]
python3.12 -m venv "$dest"
"$dest/bin/python" -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r "$(dirname "$0")/litert-requirements.txt"
"$dest/bin/python" -m pip check
"$dest/bin/python" -c 'import litert_lm'
