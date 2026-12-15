#!/bin/sh
set -eu
root=$PWD
cd "${BUILD_SCRATCH_ROOT:?Use a fresh disposable directory}"
export UV_CACHE_DIR="$PWD/uv" npm_config_cache="$PWD/npm" PYTHONDONTWRITEBYTECODE=1
uv venv --python 3.14 venv
uv pip install --quiet --python venv/bin/python 'jsonschema>=4.22,<5' tiktoken mcp==2.3.0 excel-mcp-server==2.5.4
npm install --ignore-scripts --no-fund --no-audit --fetch-retries=1 @playwright/mcp@0.0.87 chrome-devtools-mcp@1.16.0 @notionhq/notion-mcp-server@2.6.2 @upstash/context7-mcp@4.9.9
export PYTHONPATH="$root:$root/benchmarks"
venv/bin/python - <<'PY'
from external import services, connect, catalog, asyncio, json, Path
async def main():
    for name in services:
        async with asyncio.timeout(45), connect(name) as s:
            Path(name + ".json").write_text(json.dumps(await catalog(s)))
asyncio.run(main())
PY
if [ "${1:-}" = "--menus" ]; then exec venv/bin/python "$root/benchmarks/menus.py" "${2:---check}"; fi
if [ "${1:-}" = "--compare" ]; then
    venv/bin/python "$root/benchmarks/compare_selection.py" --live
elif [ "${1:-}" = "--diagnose" ]; then
    venv/bin/python "$root/benchmarks/diagnose_selection.py" --live
else
    venv/bin/python "$root/benchmarks/selection.py" "${1:---check}"
fi
