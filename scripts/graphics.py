"""Reusable drawing helpers for animated graphs (see WORKFLOW.md)."""
import os, re, subprocess
from pathlib import Path

from common import ROOT, WINDOWS

# Pillow needs FriBiDi to shape Tamil; on Windows setup.ps1 puts the DLL in tools/
os.environ["PATH"] = f"{ROOT / 'tools'}{os.pathsep}{os.environ['PATH']}"
from PIL import Image, ImageDraw, ImageFont, features

assert features.check("raqm"), "Text shaping is unavailable. On Windows run setup.ps1 to install FriBiDi."

WHITE, MUTED, PANEL = "#ffffff", "#a9bdd6", (12, 24, 44, 235)
BLUE, GREEN, AMBER, RED = "#3b82f6", "#22c55e", "#f59e0b", "#ef4444"

def font(size, tamil):
    if WINDOWS:
        fonts = Path(os.environ["WINDIR"]) / "Fonts"
        names = ["NirmalaB.ttf", "Nirmala.ttc"] if tamil else ["segoeuib.ttf", "arialbd.ttf"]
        path = next(str(fonts / n) for n in names if (fonts / n).exists())
    else:
        family = "Noto Sans Tamil" if tamil else "Noto Sans"
        path = subprocess.check_output(["fc-match", "-f", "%{file}", f"{family}:bold"], text=True)
    def face(index):
        return ImageFont.truetype(path, size, index=index, layout_engine=ImageFont.Layout.RAQM)
    if path.endswith(".ttc"):  # one file with several weights: pick the bold one
        for i in range(8):
            try:
                if face(i).getname()[1] == "Bold":
                    return face(i)
            except OSError:
                break
    return face(0)

def text(d, x, y, s, size=36, fill=WHITE, width=None):
    """Centred text; each script is drawn with its own font. Shrinks to fit width."""
    runs = [r for r in re.split(r"([\u0b80-\u0bff]+(?: +[\u0b80-\u0bff]+)*)", s) if r]
    while True:
        fonts = [font(size, bool(re.match(r"[\u0b80-\u0bff]", r))) for r in runs]
        total = sum(d.textlength(r, font=f) for r, f in zip(runs, fonts))
        if width is None or total <= width or size <= 18:
            break
        size -= 2
    cx = x - total / 2
    for r, f in zip(runs, fonts):
        d.text((cx, y), r, font=f, fill=fill, anchor="ls")
        cx += d.textlength(r, font=f)

overlays = []
_out = {"dir": None, "size": (1080, 1920)}

def setup(name, size=(1080, 1920)):
    """Choose where this video's graphic layers are written and the frame size."""
    _out["dir"], _out["size"] = ROOT / "work" / name / "gfx", size
    _out["dir"].mkdir(parents=True, exist_ok=True)
    overlays.clear()

def layer(start, end, draw):
    """One element: drawn on a full frame, cropped to its bounds, shown from start to end."""
    im = Image.new("RGBA", _out["size"])
    draw(ImageDraw.Draw(im))
    box = im.getbbox()
    box = (box[0] // 2 * 2, box[1] // 2 * 2, box[2], box[3])
    path = _out["dir"] / f"{len(overlays):02}.png"
    im.crop(box).save(path)
    overlays.append({"image": path.relative_to(ROOT).as_posix(), "x": box[0], "y": box[1], "start": start, "end": end})

def box(d, x, y, w, h, label, colour=BLUE, size=36, sub=None):
    d.rounded_rectangle((x, y, x + w, y + h), 20, fill=PANEL, outline=colour, width=5)
    text(d, x + w / 2, y + h / 2 + (-4 if sub else 12), label, size, width=w - 24)
    if sub:
        text(d, x + w / 2, y + h / 2 + 34, sub, 24, MUTED, width=w - 24)

def arrow(d, x1, y1, x2, y2, colour=MUTED):
    d.line((x1, y1, x2, y2), fill=colour, width=6)
    if abs(x2 - x1) > abs(y2 - y1):
        s = 1 if x2 > x1 else -1
        d.polygon([(x2, y2), (x2 - 16 * s, y2 - 11), (x2 - 16 * s, y2 + 11)], fill=colour)
    else:
        d.polygon([(x2, y2), (x2 - 11, y2 - 16), (x2 + 11, y2 - 16)], fill=colour)
