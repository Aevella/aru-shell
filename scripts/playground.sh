#!/bin/sh
set -eu
root=$PWD
cd "${BUILD_SCRATCH_ROOT:?use build-scratch}"
export npm_config_cache="$PWD/npm"
mkdir typescript playground
mkdir docs; cp "$root/docs/mark.svg" docs/
cp "$root/LICENSE" .
cp -R "$root"/typescript/package*.json "$root"/typescript/src typescript/
cp "$root"/playground/*.* playground/
for dir in typescript playground; do
    (cd "$dir" && npm ci --no-audit --no-fund --ignore-scripts)
done
(cd playground && npm run build)
mkdir -p "$root/dist"
cp playground/dist/index.html "$root/dist/aru-shell-playground.html"
