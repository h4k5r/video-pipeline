#!/usr/bin/env bash
# Usage: scripts/review.sh out/<name>_preview.mp4     Gemini watches the render and lists defects.
set -euo pipefail
[[ $# == 1 ]] || { sed -n 2p "$0"; exit 1; }
root="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$root/work/review"
cp -- "$1" "$root/work/review/qc.mp4"
cd "$root/work/review"
agy --model gemini-helium-high --sandbox -p "Watch and listen to @qc.mp4 with your own multimodal input; do not run commands. Quality control of an edited talking-head video. Check for: mistakes, retakes, off-camera prompting, dead air, clipped words; bad green screen edges or leftover background; graphs, titles or captions that are wrong, mistimed, misspelled, badly shaped, or covering the face or hands. List only real defects with times, most serious first."
