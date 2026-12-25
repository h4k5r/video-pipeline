#!/usr/bin/env bash
# Usage: scripts/convert.sh "raw/My Clip.mp4" my_clip
# Shrinks 8K / very high bitrate footage to at most 4K HEVC at 30 fps. The original is not touched.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# == 2 ]] || { sed -n 2p "$0"; exit 1; }
mkdir -p converted
ffmpeg -v error -stats -n -i "$1" \
  -vf "scale='if(gt(iw,ih),min(3840,iw),min(2160,iw))':-2:flags=lanczos,fps=30" \
  -c:v hevc_nvenc -preset p6 -tune hq -rc vbr -cq 21 -b:v 0 -g 30 -pix_fmt yuv420p -tag:v hvc1 \
  -c:a aac -b:a 192k -movflags +faststart "converted/$2.mp4"
ls -lh "$1" "converted/$2.mp4"
