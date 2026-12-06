#!/usr/bin/env bash
set -euo pipefail
# Keep the worker and core on the same origin; do not send user media to a remote service.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
npm install --prefix "$tmp" --no-audit --no-fund --ignore-scripts --save-exact @ffmpeg/ffmpeg@0.12.15 @ffmpeg/core@0.12.10
mkdir -p web/vendor/ffmpeg/esm web/vendor/ffmpeg/core
cp -a "$tmp/node_modules/@ffmpeg/ffmpeg/dist/esm/." web/vendor/ffmpeg/esm/
cp -a "$tmp/node_modules/@ffmpeg/core/dist/esm/ffmpeg-core.js" "$tmp/node_modules/@ffmpeg/core/dist/esm/ffmpeg-core.wasm" web/vendor/ffmpeg/core/
for pkg in ffmpeg core; do
  for file in LICENSE LICENSE.md LICENSE.txt; do
    if [ -f "$tmp/node_modules/@ffmpeg/$pkg/$file" ]; then cp "$tmp/node_modules/@ffmpeg/$pkg/$file" "web/vendor/ffmpeg/$pkg-$file"; fi
  done
done
