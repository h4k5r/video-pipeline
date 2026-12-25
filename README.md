# video-pipeline

A template for editing talking-head videos with [Claude Code](https://claude.com/claude-code). Claude plans and runs the edit, the Antigravity CLI (`agy`, Gemini) watches and listens to the footage, and you approve the result.

It can:

- cut mistakes, retakes and pauses
- replace a green screen and apply a colour grade
- add animated graphs, titles and captions, including translated ones
- shrink very large source files before editing

## Requirements

This branch targets a modest Windows 11 laptop: 6 cores, 16 GB RAM, an RTX 3050 6 GB and about 50 GB free. The `main` branch is the Linux version.

You need the Antigravity CLI (`agy`) installed and signed in, and Claude Code if you want Claude to run the edit. The setup script installs ffmpeg, `uv`, yt-dlp, the Python packages and FriBiDi (through MSYS2, for Tamil text in graphs).

## Setup

New to this? Follow [`SETUP.md`](SETUP.md), a step-by-step guide that assumes no programming knowledge.

```powershell
git clone -b windows-low-spec https://github.com/h4k5r/video-pipeline.git
cd video-pipeline
powershell -ExecutionPolicy Bypass -File setup.ps1
```

The first analysis downloads the Whisper `large-v3-turbo` model.

## Usage

The easiest way is to open Claude Code in this folder, put a clip in `raw/`, and fill in the brief at the top of [`WORKFLOW.md`](WORKFLOW.md).

To run the steps yourself:

```powershell
uv run scripts/convert.py "raw/My Clip.mp4" my_clip   # for anything above 1080p
uv run scripts/analyze.py converted/my_clip.mp4       # transcript, silences, frames, Gemini notes
# write edits/my_clip.json (format in WORKFLOW.md)
uv run scripts/render.py edits/my_clip.json           # preview
uv run scripts/review.py out/my_clip_preview.mp4      # Gemini lists defects
uv run scripts/render.py edits/my_clip.json --final   # final render
```

If you skip the conversion, point `analyze.py` and the edit file at the clip in `raw/`.

For graphs, copy [`edits/example_graphics.py`](edits/example_graphics.py), change the text and timings, and run it with `uv run`. It writes the edit file for you.

## Layout

```
raw/        source footage (never modified)
reference/  videos whose editing style you want to match
converted/  smaller working copies
work/       transcripts, frames and notes
edits/      cut lists and graph scripts
out/        renders
scripts/    convert, analyze, render, review, graphics
assets/     backgrounds
```

Footage, renders, analysis files and your own edit files are ignored by git.

## Privacy

`analyze.py`, `style.py` and `review.py` send video to Google through `agy`. For private footage, run `analyze.py --no-gemini` and skip the review step. If you work through Claude Code, the transcripts and frames Claude reads are sent to Anthropic.
