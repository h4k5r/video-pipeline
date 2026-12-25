# video-pipeline

A template for editing talking-head videos with [Claude Code](https://claude.com/claude-code). Claude plans and runs the edit, the Antigravity CLI (`agy`, Gemini) watches and listens to the footage, and you approve the result.

It can:

- cut mistakes, retakes and pauses
- replace a green screen and apply a colour grade
- add animated graphs, titles and captions, including translated ones
- shrink very large source files before editing

## Requirements

Built and used on Linux with an NVIDIA GPU.

| Tool | Used for |
|------|----------|
| `ffmpeg` with NVENC and libass | converting and rendering |
| [`uv`](https://docs.astral.sh/uv/) | Python environment (Python 3.12 or 3.13) |
| NVIDIA GPU | video encoding and Whisper transcription |
| `agy` (Antigravity CLI), signed in | watching footage and reviewing renders |
| Noto Sans and Noto Sans Tamil fonts | graphs and captions |

## Setup

New to this? Follow [`SETUP.md`](SETUP.md), a step-by-step guide that assumes no programming knowledge. A Windows version is on the `windows-low-spec` branch.

```bash
git clone https://github.com/h4k5r/video-pipeline.git
cd video-pipeline
uv sync
```

The first analysis downloads the Whisper `large-v3` model (about 3 GB).

## Usage

The easiest way is to open Claude Code in this folder, put a clip in `raw/`, and ask for the edit. Claude asks about style, titles, graphics and captions before editing; [`WORKFLOW.md`](WORKFLOW.md) has an optional brief you can fill in first. To match another video's style, put it in `reference/`.

To run the steps yourself:

```bash
scripts/convert.sh "raw/My Clip.mp4" my_clip          # only for 8K or very high bitrate
uv run scripts/analyze.py converted/my_clip.mp4       # transcript, silences, frames, Gemini notes
# write edits/my_clip.json (format in WORKFLOW.md)
uv run scripts/render.py edits/my_clip.json           # preview
scripts/review.sh out/my_clip_preview.mp4             # Gemini lists defects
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

`analyze.py`, `style.py` and `review.sh` send video to Google through `agy`. For private footage, run `analyze.py --no-gemini` and skip the review step. If you work through Claude Code, the transcripts and frames Claude reads are sent to Anthropic.
