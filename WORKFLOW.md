# Video editing workflow (generic template)

## 1. Brief
Copy this block into a new session and fill it in.

```
Clip:            raw/<file>
Language spoken: (e.g. Tamil mixed with English)
Output shape:    1080x1920 vertical / 1920x1080 landscape
Cut:             mistakes, retakes, prompting, gaps   (always)
Green screen:    replace with <background> / keep
Graphs:          yes/no; label language
Captions:        none / same language / translated to <language>
Titles:          presenter name, headings, end card
Colour grade:    light / none
Private footage: yes/no   (yes = nothing is sent to Gemini)
```

## 2. Standing rules
- Watching and listening is done by the Antigravity CLI (`agy`, Gemini). Claude reads its notes and still frames.
- No other outside services or plugins.
- Cut mistakes and gaps, not just add captions on top.
- Show a preview before the final render.
- Never modify `raw/`. Delete footage only when asked.

## Machine limits (Windows laptop, RTX 3050 6 GB, 16 GB RAM)
- Edit at 1080p. Use `convert.py --4k` and a 4K `size` only when asked.
- Run one heavy job at a time (transcription, conversion or render).
- About 50 GB is free: check space before converting, and ask before deleting anything.
- In `edits/*.json`, `crop_*` values are pixels at the `size` you work in.

## 3. Steps

| # | Step | Command | Done when |
|---|------|---------|-----------|
| 1 | Add the clip to `raw/` (or download with `yt-dlp`) | | file is there |
| 2 | Convert anything above 1080p | `uv run scripts/convert.py "raw/<file>" <name>` | `converted/<name>.mp4` exists |
| 3 | Analyse | `uv run scripts/analyze.py converted/<name>.mp4` | notes are in `work/<name>/` |
| 4 | Plan the cuts and graphs | read `agy_transcript.txt`, `silences.json`, `sheet.jpg`, `gemini.json` | plan agreed |
| 5 | Write the edit | `edits/<name>.json`, or `edits/<name>_graphics.py` if there are graphs | |
| 6 | Preview | `uv run scripts/render.py edits/<name>.json` | `out/<name>_preview.mp4` |
| 7 | Quality check | `uv run scripts/review.py out/<name>_preview.mp4` | defects fixed and re-rendered |
| 8 | You watch it | | you approve |
| 9 | Final | `uv run scripts/render.py edits/<name>.json --final` | `out/<name>.mp4` |

For private footage, add `--no-gemini` in step 3 and skip step 7.

## 4. The edit file

```json
{
  "source": "converted/<name>.mp4",
  "size": [1080, 1920],
  "keep": [{"start": 0.4, "end": 4.5, "note": "hook"},
           {"start": 5.3, "end": 45.8, "zoom": 1.08, "note": "zoom hides a jump cut"}],
  "key": {"color": "0x386842", "similarity": 0.04, "blend": 0.01,
          "crop_top": 670, "crop_left": 8, "crop_right": 32},
  "background": "work/<name>/background.png",
  "grade": "eq=contrast=1.04:saturation=1.06",
  "captions": true
}
```

`keep` times are source seconds.

Caption options:
- `"captions": true` takes the words from Whisper.
- `"caption_lines": [{"start": 5.3, "end": 7.8, "text": "..."}]` shows your own lines at source times. It does not need Whisper (titles still do), so use it for Tamil, with times from `agy_transcript.txt`.
- `"caption_lines": [{"say": "spoken phrase", "text": "..."}]` times each line by a phrase Whisper hears, and shows it until the next one.
- `"caption_box": true` gives smaller captions on a dark box, for bright footage.

Other keys (titles, translated captions, overlays) are described at the top of `scripts/render.py`.

## 5. Graphs
Use `edits/example_graphics.py` as the example. It calls `setup(name)`, then `layer(start, end, draw)` once for each element, with `box`, `arrow` and `text` from `scripts/graphics.py`, and writes the edit file. Each element appears when it is spoken. Put graphs in empty space, away from the face and hands.

## 6. Lessons
- **Green screen:** test the key on one frame first. A bright screen worked at `similarity` 0.115; a dull one needed 0.04, and higher values erased hair and clothes.
- **Cut times:** check `agy` times against `silences.json`; they are approximate.
- **Tamil speech:** Whisper's transcript was unreliable. Use `agy`'s.
- **Automatic captions** come from Whisper. For Tamil use timed `caption_lines` (section 4). For captions translated from English, the `say` form also works.
- **Complex scripts:** the renderer uses complex text shaping, needed for Tamil.
- **Fast hands** can key badly because of motion blur.
