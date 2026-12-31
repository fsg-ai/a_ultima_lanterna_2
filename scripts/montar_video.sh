#!/usr/bin/env bash
# Junta os PNGs de frames/ em public/video/ultima_lanterna.mp4
set -euo pipefail
cd "$(dirname "$0")/.."

total=$(find frames -name 'frame_*.png' | wc -l)
if [ "$total" -ne 240 ]; then
  echo "Esperava 240 frames, encontrei $total" >&2
  exit 1
fi

mkdir -p public/video
ffmpeg -y -framerate 24 -start_number 1 -i frames/frame_%04d.png \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -movflags +faststart \
  public/video/ultima_lanterna.mp4
ffmpeg -y -i frames/frame_0200.png -frames:v 1 -q:v 3 public/video/poster.jpg

printf '{"data":"%s","qualidade":"%s","commit":"%s"}\n' \
  "$(date -u +%Y-%m-%dT%H:%MZ)" "${QUALIDADE:-local}" "${GITHUB_SHA:-local}" > public/info.json
