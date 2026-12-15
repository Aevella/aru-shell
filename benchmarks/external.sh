#!/bin/sh
set -eu
root=$PWD
cd "${BUILD_SCRATCH_ROOT:?Use a new temporary directory}"
export UV_CACHE_DIR="$PWD/uv" npm_config_cache="$PWD/npm" PYTHONDONTWRITEBYTECODE=1
uv venv --python 3.14 venv
uv pip install --quiet --python venv/bin/python 'jsonschema>=4.22,<5' tiktoken mcp==2.3.0 excel-mcp-server==2.5.4
npm install --ignore-scripts --no-fund --no-audit --fetch-retries=1 @playwright/mcp@0.0.87 chrome-devtools-mcp@1.16.0 @notionhq/notion-mcp-server@2.6.2 @upstash/context7-mcp@4.9.9
mkdir ts
cp -R "$root"/typescript/src "$root"/typescript/package*.json "$root"/typescript/tsconfig.json ts/
(cd ts && npm ci --ignore-scripts --no-fund --no-audit && npm run build)
export PYTHONPATH="$root"
cp "$root/benchmarks/replay.mjs" ts/
venv/bin/python "$root/benchmarks/external.py"
node ts/replay.mjs
