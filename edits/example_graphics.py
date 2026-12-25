#!/usr/bin/env python3
"""Example: copy to <name>_graphics.py, change the text and times, then run it with uv.

Draws each graph element and writes edits/<name>.json. Times are source seconds.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from graphics import *

NAME = "example"
setup(NAME)

layer(1.0, 12.0, lambda d: text(d, 540, 200, "Heading", 56))
layer(3.0, 12.0, lambda d: box(d, 370, 260, 340, 90, "Step one"))
layer(6.0, 12.0, lambda d: (arrow(d, 540, 352, 540, 418), box(d, 370, 420, 340, 90, "Step two", GREEN)))

(ROOT / f"edits/{NAME}.json").write_text(json.dumps({
    "source": f"converted/{NAME}.mp4", "size": [1080, 1920],
    "keep": [{"start": 0.0, "end": 12.0}],
    "overlays": overlays}, indent=1), encoding="utf-8")
print(len(overlays), "layers")
