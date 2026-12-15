#!/bin/sh
set -eu
root=$PWD
cd "${BUILD_SCRATCH_ROOT:?use a scratch run}"
export UV_CACHE_DIR="$PWD/uv" PYTHONDONTWRITEBYTECODE=1
curl -fsSL --retry 2 https://raw.githubusercontent.com/modelcontextprotocol/servers/172e0d52ae4add9ce7bbade3bfa842fce34157ce/src/git/tests/snapshots/list_tools.json -o git.json
uv venv --python 3.14 venv
uv pip install --quiet --python venv/bin/python pillow 'jsonschema>=4.22,<5'
PYTHONPATH="$root" venv/bin/python "$root/scripts/preview.py" git.json "$root/docs/preview.gif"
