#!/usr/bin/env python3
"""Usage: uv run scripts/convert.py "raw/My Clip.mp4" my_clip [--4k]

Shrinks large footage to a 1080p (or 4K) HEVC copy at 30 fps. The original is not touched.
"""
import argparse, subprocess
from pathlib import Path

from common import ROOT, encoder

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path)
    ap.add_argument("name")
    ap.add_argument("--4k", dest="uhd", action="store_true", help="keep 4K; slower and about 4x the pixels")
    a = ap.parse_args()
    long, short = (3840, 2160) if a.uhd else (1920, 1080)
    scale = f"scale='if(gt(iw,ih),min({long},iw),min({short},iw))':-2:flags=lanczos,fps=30"
    out = ROOT / "converted" / f"{a.name}.mp4"
    out.parent.mkdir(exist_ok=True)
    # -hwaccel auto decodes large HEVC on the GPU, which saves CPU time and RAM
    subprocess.run(["ffmpeg", "-v", "error", "-stats", "-n", "-hwaccel", "auto", "-i", str(a.source),
                    "-vf", scale, *encoder(21, codec="hevc"), "-g", "30", "-pix_fmt", "yuv420p",
                    "-tag:v", "hvc1", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                    str(out)], check=True)
    print(f"{a.source.stat().st_size / 1e6:.0f} MB -> {out.stat().st_size / 1e6:.0f} MB: {out}")

if __name__ == "__main__":
    main()
