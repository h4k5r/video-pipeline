#!/usr/bin/env python3
"""Usage: uv run scripts/render.py edits/clip.json [--final]

Cut list keys (only "source" and "keep" are required):
  keep        [{"start", "end", "zoom": 1.12, "note"}]  source times; zoom hides jump cuts
  key         {"color": "0x3fcf85", "similarity": 0.13, "blend": 0.05, "crop_left": 200, "crop_right": 50}
  background  image that replaces the keyed green
  grade       ffmpeg filters applied to the footage, e.g. "eq=contrast=1.05"
  captions    true
  caption_box true: smaller captions on a dark box, for bright footage
  fix_words   {"tarun": "Tarun"}
  caption_lines [{"say": "spoken phrase", "text": "caption to show"}]  replaces automatic captions
                or [{"start", "end", "text"}] with source seconds, which skips Whisper (use for Tamil)
  size        [width, height] to work and export at
  overlays    [{"image", "x", "y", "start", "end"}]  start/end are source seconds
  titles      [{"text", "say": "phrase that triggers it", "until": "phrase" or seconds shown,
                "style": "Title"|"Item", "x", "y"}]   x/y on a 1920x1080 frame
"""
import argparse, json, re, subprocess
from pathlib import Path

from analyze import transcribe
from common import ROOT, WINDOWS, encoder

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: Caption,Noto Sans,54,&H00FFFFFF,&H00101010,&H80000000,-1,1,4,1,2,80,80,50
Style: Title,Noto Sans,66,&H00FFFFFF,&H20563A12,&H00000000,-1,3,18,0,7,0,0,0
Style: Item,Noto Sans,52,&H00FFFFFF,&H30201008,&H00000000,-1,3,14,0,7,0,0,0

[Events]
Format: Layer, Start, End, Style, Text
"""

def stamp(t):
    cs = round(t * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"

def norm(word):
    return re.sub(r"[^a-z0-9]", "", word.lower())

def find(words, phrase, after=0.0):
    target = [norm(w) for w in phrase.split()]
    for i in range(len(words) - len(target) + 1):
        if words[i]["start"] >= after and [norm(w["word"]) for w in words[i:i + len(target)]] == target:
            return words[i]["start"]
    raise SystemExit(f"Title phrase not found in the cut audio: {phrase!r}")

def tamil_font(text):
    """Name the Tamil font outright: Linux font fallback takes some letters from a Grantha font."""
    if WINDOWS:  # Nirmala UI already covers Tamil
        return text
    return re.sub(r"[\u0b80-\u0bff]+(?: +[\u0b80-\u0bff]+)*", lambda m: "{\\fnNoto Sans Tamil}" + m[0] + "{\\fn}", text)

def write_ass(words, edit, duration, path):
    events = []
    lines = edit.get("caption_lines")
    if lines and "start" in lines[0]:
        for c in lines:
            events.append((0, output_time(edit["keep"], c["start"]), output_time(edit["keep"], c["end"]), "Caption", c["text"]))
    elif lines:
        # hand-written captions (e.g. a translation), each shown until the next one starts
        starts, after = [], 0.0
        for c in lines:
            after = find(words, c["say"], after)
            starts.append(after)
        for c, a, b in zip(lines, starts, starts[1:] + [duration]):
            events.append((0, a, b, "Caption", c["text"]))
    elif edit.get("captions"):
        fix, line = edit.get("fix_words", {}), []
        cuts, total = [], 0.0
        for k in edit["keep"]:
            total += k["end"] - k["start"]
            cuts.append(total)
        for i, w in enumerate(words):
            line.append(w)
            # end the caption at a cut, so it never runs ahead into the next segment
            crosses = i + 1 < len(words) and any(w["start"] < c <= words[i + 1]["start"] + 0.1 for c in cuts)
            if len(line) == 7 or w["word"][-1:] in ".?!" or i == len(words) - 1 or crosses:
                text = " ".join(fix.get(x["word"], x["word"]) for x in line)
                events.append((0, line[0]["start"], line[-1]["end"], "Caption", text))
                line = []
    for t in edit.get("titles", []):
        start = find(words, t["say"])
        until = t.get("until", 2.5)
        end = find(words, until, start) if isinstance(until, str) else start + until
        tag = f"{{\\pos({t['x']},{t['y']})\\fad(150,150)}}"
        events.append((1, start, min(end, duration), t.get("style", "Item"), tag + t["text"]))
    header = ASS_HEADER.replace("Noto Sans", "Nirmala UI") if WINDOWS else ASS_HEADER  # covers Tamil
    if edit.get("caption_box"):
        header = header.replace(",54,&H00FFFFFF,&H00101010,&H80000000,-1,1,4,1,", ",40,&H00FFFFFF,&H00201810,&H00000000,-1,3,8,0,")
    path.write_text(header + "".join(
        f"Dialogue: {layer},{stamp(a)},{stamp(b)},{style},{tamil_font(text)}\n" for layer, a, b, style, text in events), encoding="utf-8")

def audio_parts(keep):
    parts = []
    for i, k in enumerate(keep):
        s, e = k["start"], k["end"]
        fade = min(0.02, (e - s) / 2)  # stops clicks at cut points
        parts.append(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d={fade},"
                     f"afade=t=out:st={e - s - fade}:d={fade}[a{i}]")
    parts.append("".join(f"[a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1[ac]")
    return parts

def output_time(keep, t):
    """Map a source time to the edited timeline; times in removed parts snap to the next cut."""
    total = 0.0
    for k in keep:
        if t < k["end"]:
            return total + max(t - k["start"], 0)
        total += k["end"] - k["start"]
    return total

def overlay_parts(edit, first_input):
    parts, last = [], "comp"
    for n, o in enumerate(edit.get("overlays", [])):
        a, b = output_time(edit["keep"], o["start"]), output_time(edit["keep"], o["end"])
        parts.append(f"[{first_input + n}:v]format=rgba,fade=in:st={a:.3f}:d=0.3:alpha=1[o{n}]")
        parts.append(f"[{last}][o{n}]overlay={o['x']}:{o['y']}:eof_action=pass:"
                     f"enable='gte(t,{a:.3f})*lt(t,{b:.3f})'[c{n}]")
        last = f"c{n}"
    return parts, last

def video_parts(edit, width, height):
    keep, parts = edit["keep"], []
    for i, k in enumerate(keep):
        z = k.get("zoom", 1)
        # crop toward the upper part of the frame so the head stays in
        punch = f",crop=iw/{z}:ih/{z}:(iw-ow)/2:(ih-oh)*0.3,scale={width}:{height}" if z != 1 else ""
        parts.append(f"[0:v]trim={k['start']}:{k['end']},setpts=PTS-STARTPTS,scale={width}:{height}{punch},setsar=1[v{i}]")
    parts.append("".join(f"[v{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=0[vc]")
    fg = []
    if key := edit.get("key"):
        left, right, top = key.get("crop_left", 0), key.get("crop_right", 0), key.get("crop_top", 0)
        fg += [f"chromakey={key['color']}:{key['similarity']}:{key['blend']}", "format=rgba",
               "despill=type=green",
               f"crop=iw-{left + right}:ih-{top}:{left}:{top}", f"pad={width}:{height}:{left}:{top}:color=black@0"]
    if edit.get("grade"):
        fg.append(edit["grade"])
    parts.append(f"[vc]{','.join(fg) or 'null'}[fg]")
    if edit.get("background"):
        parts.append(f"[1:v]scale={width}:{height},setsar=1[bg]")
        parts.append("[bg][fg]overlay=shortest=1:format=auto[comp]")
    else:
        parts.append("[fg]null[comp]")
    return parts

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("edit", type=Path)
    ap.add_argument("--final", action="store_true", help="full resolution; default is a 480p preview")
    a = ap.parse_args()
    edit = json.loads(a.edit.read_text(encoding="utf-8-sig"))
    source = ROOT / edit["source"]
    keep = edit["keep"]
    if not keep or any(k["end"] <= k["start"] or k["start"] < 0 for k in keep):
        raise SystemExit("keep must hold segments with 0 <= start < end")
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate", "-of", "json", str(source)],
        check=True, capture_output=True, text=True).stdout)["streams"][0]

    # "size" sets the working and output resolution; default is the source's
    width, height = edit.get("size", (probe["width"], probe["height"]))
    parts = audio_parts(keep) + video_parts(edit, width, height)
    filters = []
    if edit.get("captions") or edit.get("caption_lines") or edit.get("titles"):
        ass = ROOT / "work" / source.stem / f"{a.edit.stem}.ass"
        ass.parent.mkdir(parents=True, exist_ok=True)
        words, lines = [], edit.get("caption_lines")
        if edit.get("titles") or not (lines and "start" in lines[0]):
            # Transcribe the cut audio itself: re-timing the raw transcript drops and adds words.
            wav = ass.with_suffix(".wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-filter_complex",
                            ";".join(audio_parts(keep)), "-map", "[ac]", "-ac", "1", "-ar", "16000",
                            str(wav)], check=True)
            words = [w for s in transcribe(wav, "large-v3-turbo")["segments"] for w in s["words"]]
        write_ass(words, edit, sum(k["end"] - k["start"] for k in keep), ass)
        filters.append(f"ass={ass.relative_to(ROOT).as_posix()}:shaping=complex")  # needed for Tamil, Hindi etc.
    if not a.final:
        filters.append("scale=-2:480" if width >= height else "scale=540:-2")
    extra, last = overlay_parts(edit, 2 if edit.get("background") else 1)
    parts += extra
    parts.append(f"[{last}]{','.join(filters) or 'null'}[v]")
    parts.append("[ac]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")

    inputs = ["-i", str(source)]
    if edit.get("background"):
        inputs += ["-loop", "1", "-framerate", probe["r_frame_rate"], "-i", edit["background"]]
    for o in edit.get("overlays", []):
        inputs += ["-loop", "1", "-framerate", "30", "-t",
                   str(sum(k["end"] - k["start"] for k in keep)), "-i", o["image"]]
    (ROOT / "out").mkdir(exist_ok=True)
    out = ROOT / "out" / f"{a.edit.stem}{'' if a.final else '_preview'}.mp4"
    video = encoder(20, "p5") if a.final else encoder(26, "p4")
    # a long graph can exceed the Windows command-line limit, so pass it as a file
    graph = ROOT / "work" / f"{a.edit.stem}.filtergraph"
    graph.parent.mkdir(exist_ok=True)
    graph.write_text(";".join(parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-/filter_complex", str(graph),
                    "-map", "[v]", "-map", "[a]", *video,
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(out)], check=True, cwd=ROOT)
    print(out)

if __name__ == "__main__":
    main()
