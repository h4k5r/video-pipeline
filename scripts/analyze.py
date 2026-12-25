#!/usr/bin/env python3
"""Usage: uv run scripts/analyze.py raw/clip.webm [--no-gemini] [--whisper large-v3]"""
import argparse, json, math, os, re, shutil, subprocess, sys, wave
from pathlib import Path

from common import ROOT, WINDOWS, agy, load_cuda_libs, run

def transcribe(wav, model_name):
    load_cuda_libs()
    import numpy as np
    from faster_whisper import WhisperModel
    # Pass samples, not a path: faster-whisper's own decoder breaks with newer PyAV.
    with wave.open(str(wav)) as f:
        audio = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768

    def attempt(device, compute_type):
        model = WhisperModel(model_name, device=device, compute_type=compute_type)
        segments, info = model.transcribe(audio, word_timestamps=True, vad_filter=True)
        segs = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                 "words": [{"start": round(w.start, 2), "end": round(w.end, 2), "word": w.word.strip()}
                           for w in s.words]} for s in segments]
        return {"language": info.language, "segments": segs}

    try:
        return attempt("cuda", "int8_float16")  # fits a 6 GB card
    except (RuntimeError, ValueError) as e:
        print(f"GPU transcription failed, using the CPU (slower): {e}", file=sys.stderr)
        return attempt("cpu", "int8")

def silences(wav, duration):
    log = run("ffmpeg", "-hide_banner", "-i", wav, "-af", "silencedetect=noise=-35dB:d=0.4",
              "-f", "null", "-").stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    ends += [duration] * (len(starts) - len(ends))
    return [{"start": round(max(s, 0), 2), "end": round(e, 2)} for s, e in zip(starts, ends)]

SCHEMA = {"type": "object", "required": ["summary", "scenes", "problems", "highlights"], "properties": {
    "summary": {"type": "string"},
    "scenes": {"type": "array", "items": {"type": "object",
        "required": ["start", "end", "visual", "audio"], "properties": {
        "start": {"type": "number"}, "end": {"type": "number"},
        "visual": {"type": "string"}, "audio": {"type": "string"}}}},
    "problems": {"type": "array", "items": {"type": "string"}},
    "highlights": {"type": "array", "items": {"type": "string"}}}}

def gemini(video, work, model):
    # A small proxy uploads faster and uses less quota.
    proxy = work / "proxy.mp4"
    run("ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "scale=-2:480", "-c:v", "libx264",
        "-crf", "28", "-c:a", "aac", "-b:a", "96k", proxy)
    prompt = ("Watch and listen to @proxy.mp4 using your own multimodal input. Do not run commands. "
              "Give editing notes with times in seconds: a summary, every scene (what is seen and heard), "
              "problems (bad audio, flubs, dead air, burned-in text, shaky shots) and highlights.")
    out = run(agy(), "--model", model, "--sandbox", "--output-format", "json",
              "--json-schema", json.dumps(SCHEMA), "-p", prompt, cwd=work, timeout=900).stdout
    (work / "gemini.json").write_text(out, encoding="utf-8")

VERBATIM = ("Listen to and watch @proxy.mp4 with your own multimodal input; do not run commands. Produce: "
            "(1) a verbatim transcript in phrases of at most 8 words, each line as 'start-end | text', times in "
            "seconds with one decimal, each language in its own script, including every false start, filler, "
            "repetition and off-camera voice; (2) a list 'KEEP' of time ranges forming a clean version with all "
            "mistakes, retakes, prompting and dead air removed without losing any point; (3) a list 'POINTS' of "
            "ideas that could be shown as graphs, with the time each is spoken.")

def verbatim(work, model):
    out = run(agy(), "--model", model, "--sandbox", "-p", VERBATIM, cwd=work, timeout=900).stdout
    (work / "agy_transcript.txt").write_text(out, encoding="utf-8")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", type=Path)
    ap.add_argument("--no-gemini", action="store_true", help="keep the footage on this machine")
    ap.add_argument("--whisper", default="large-v3-turbo")
    ap.add_argument("--gemini-model", default="gemini-helium-medium")
    a = ap.parse_args()
    video = a.video.resolve()
    work = ROOT / "work" / video.stem
    work.mkdir(parents=True, exist_ok=True)

    probe = json.loads(run("ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", video).stdout)
    (work / "probe.json").write_text(json.dumps(probe, indent=1), encoding="utf-8")
    duration = float(probe["format"]["duration"])

    wav = work / "audio.wav"
    run("ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav)
    (work / "silences.json").write_text(json.dumps(silences(wav, duration), indent=1), encoding="utf-8")

    step = max(duration / 25, 0.5)
    rows = math.ceil(math.ceil(duration / step) / 5)
    # Windows ffmpeg often has no font configuration, so name a font file next to the output
    font = ""
    if WINDOWS:
        shutil.copyfile(Path(os.environ["WINDIR"]) / "Fonts" / "arial.ttf", work / "font.ttf")
        font = "fontfile=font.ttf:"
    run("ffmpeg", "-v", "error", "-y", "-i", video, "-vf",
        f"fps=1/{step},scale=384:-2,drawtext={font}text='%{{pts\\:hms}}':x=6:y=6:fontsize=20:"
        f"fontcolor=white:box=1:boxcolor=black@0.6,tile=5x{rows}", "-frames:v", "1", work / "sheet.jpg", cwd=work)

    t = transcribe(wav, a.whisper)
    (work / "transcript.json").write_text(json.dumps(t, indent=1, ensure_ascii=False), encoding="utf-8")
    (work / "transcript.txt").write_text("".join(
        f"[{s['start']:7.2f} - {s['end']:7.2f}] {s['text']}\n" for s in t["segments"]), encoding="utf-8")

    if not a.no_gemini:
        try:
            gemini(video, work, a.gemini_model)
            verbatim(work, a.gemini_model)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            sys.exit(f"Gemini step failed (other results are saved): {getattr(e, 'stderr', e)}")
    print(f"Analysis written to {work}")

if __name__ == "__main__":
    main()
