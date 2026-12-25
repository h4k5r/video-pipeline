#!/usr/bin/env python3
"""Usage: uv run scripts/review.py out/<name>_preview.mp4     Gemini watches the render and lists defects."""
import shutil, subprocess, sys

from common import ROOT, agy

PROMPT = ("Watch and listen to @qc.mp4 with your own multimodal input; do not run commands. Quality control "
          "of an edited talking-head video. Check for: mistakes, retakes, off-camera prompting, dead air, "
          "clipped words; bad green screen edges or leftover background; graphs, titles or captions that are "
          "wrong, mistimed, misspelled, badly shaped, or covering the face or hands. List only real defects "
          "with times, most serious first.")

if len(sys.argv) != 2:
    sys.exit(__doc__)
work = ROOT / "work" / "review"
work.mkdir(parents=True, exist_ok=True)
shutil.copyfile(sys.argv[1], work / "qc.mp4")
subprocess.run([agy(), "--model", "gemini-helium-high", "--sandbox", "-p", PROMPT], cwd=work, check=True)
