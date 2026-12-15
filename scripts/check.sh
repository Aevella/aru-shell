#!/bin/sh
set -eu
root=$PWD
cd "$1"
export npm_config_cache="$PWD/npm" UV_CACHE_DIR="$PWD/uv" PYTHONDONTWRITEBYTECODE=1
mkdir -p ts
cp -R "$root"/typescript/. ts/
cp -R "$root"/tests .; mkdir benchmarks; cp "$root"/benchmarks/scenarios.py benchmarks/
cd ts
npm ci --ignore-scripts --no-fund --no-audit
npm test
npm pack --silent
cd ..
npm install --ignore-scripts --no-audit --no-fund ./ts/aru-shell-*.tgz
cp ts/demo.mjs .; node demo.mjs
mkdir py
cp -R "$root"/aru_shell "$root"/pyproject.toml "$root"/README.md "$root"/LICENSE py/
uv build --quiet py --wheel --out-dir wheels
uv venv --python 3.14 venv
uv pip install --quiet --python venv/bin/python wheels/*.whl
venv/bin/python -m unittest discover -s tests
venv/bin/python "$root/examples/demo.py"
venv/bin/python "$root/examples/size.py"
venv/bin/python "$root/scripts/doc_examples.py" "$root"
mkdir -p "$root/dist"
cp wheels/*.whl ts/*.tgz "$root/dist/"
