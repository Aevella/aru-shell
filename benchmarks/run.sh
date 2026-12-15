#!/bin/sh
set -eu
root=$(pwd)
cd "${BUILD_SCRATCH_ROOT:?Run in a disposable directory}"
export UV_CACHE_DIR="$PWD/uv" npm_config_cache="$PWD/npm" TIKTOKEN_CACHE_DIR="$PWD/bpe"
export PYTHONDONTWRITEBYTECODE=1
curl -fsSL --retry 2 https://raw.githubusercontent.com/modelcontextprotocol/servers/172e0d52ae4add9ce7bbade3bfa842fce34157ce/src/git/tests/snapshots/list_tools.json -o git.json
npm install --ignore-scripts --no-audit --no-fund --fetch-retries=1 @modelcontextprotocol/server-filesystem@2.4.3 @modelcontextprotocol/server-memory@2.2.3
uv venv --python 3.14 venv
venv/bin/python "$root/benchmarks/catalogs.py"
uv pip install --python venv/bin/python 'jsonschema>=4.22,<5' tiktoken
PYTHONPATH="$root" venv/bin/python "$root/benchmarks/check.py"
venv/bin/python "$root/benchmarks/verify_discovery.py"
PYTHONPATH="$root" venv/bin/python "$root/benchmarks/scale.py"
if [ "${1:-}" = "--live" ] || [ "${1:-}" = "--three" ]; then
    PYTHONPATH="$root" venv/bin/python "$root/benchmarks/paired.py" "$1"
fi
if [ "${1:-}" = "--cross" ]; then
    PYTHONPATH="$root" venv/bin/python "$root/benchmarks/replay.py"
    mkdir ts
    cp -R "$root"/typescript/src "$root"/typescript/package*.json "$root"/typescript/tsconfig.json ts/
    cp "$root"/benchmarks/replay.mjs ts/
    (cd ts && npm ci --ignore-scripts --no-fund --no-audit && npm run build)
    node ts/replay.mjs
fi
