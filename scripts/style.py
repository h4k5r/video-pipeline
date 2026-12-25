#!/usr/bin/env python3
"""Usage: uv run scripts/style.py reference/<video>     Gemini watches it and writes down its editing style."""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PROMPT = ("Watch and listen to @{name} with your own multimodal input; do not run commands. Describe its editing "
          "style so another video can be edited the same way: frame shape and layout; pacing and typical shot "
          "length; jump cuts, zooms and transitions; captions (position, size, colours, words per line, "
          "animation); titles and graphs; background; colour grade; music and sound effects. Give times for "
          "examples. Describe only what you see and hear.")

if len(sys.argv) != 2:
    sys.exit(__doc__)
source = Path(sys.argv[1]).resolve()
work = ROOT / "work" / "style" / source.stem
work.mkdir(parents=True, exist_ok=True)
# a small copy uploads faster; the plain name avoids trouble with spaces in the prompt
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-vf",
                "scale='if(gt(iw,ih),-2,480)':'if(gt(iw,ih),480,-2)'", "-c:v", "libx264", "-crf", "28",
                "-c:a", "aac", "-b:a", "96k", str(work / "ref.mp4")], check=True)
out = subprocess.run(["agy", "--model", "gemini-helium-high", "--sandbox", "-p", PROMPT.format(name="ref.mp4")],
                     cwd=work, check=True, capture_output=True, text=True, encoding="utf-8").stdout
(work / "style.md").write_text(out, encoding="utf-8")
print(out)
print(f"Saved to {work / 'style.md'}")
