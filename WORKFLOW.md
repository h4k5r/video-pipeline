# Video editing workflow (generic template)

## 1. Brief (optional)
The user can copy this block into a new session and fill it in. Anything left blank is asked about in section 4.

```
Clip:            raw/<file>
Style reference: reference/<file> / none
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
| 3b | If there is a style reference, describe it | `uv run scripts/style.py reference/<file>` | `work/style/<name>/style.md` |
| 4 | Read the analysis, then ask the questions in section 4 | read `agy_transcript.txt`, `silences.json`, `sheet.jpg`, `gemini.json` | the user has answered and agreed the plan |
| 5 | Write the edit | `edits/<name>.json`, or `edits/<name>_graphics.py` if there are graphs | |
| 6 | Preview | `uv run scripts/render.py edits/<name>.json` | `out/<name>_preview.mp4` |
| 7 | Quality check | `uv run scripts/review.py out/<name>_preview.mp4` | defects fixed and re-rendered |
| 8 | You watch it | | you approve |
| 9 | Final | `uv run scripts/render.py edits/<name>.json --final` | `out/<name>.mp4` |

For private footage, add `--no-gemini` in step 3 and skip step 7.

When there is a reference, follow `style.md` for pacing, captions, graphs and colour. Copy the style only, not its footage, music or logos. Say which parts the renderer cannot reproduce. A private reference is uploaded to Google by this step too.

## 4. Ask before editing
**Do not write an edit file or render anything until the user has answered.** Analyse the clip first (steps 2 to 3b), so the suggestions fit what is actually said and shown.

How to ask:
- Use the question tool, in rounds of up to four questions, in plain language.
- Offer two or three concrete suggestions for each, with the recommended one first.
- **Always let the user type a custom answer**, and say so: "pick one, or describe your own". A custom answer overrides the suggestions and any style reference.
- Skip what the brief or `style.md` already answers, but list those choices so the user can change them.
- Never fill in a name, job title, heading or figure by guessing.

| Topic | Ask about | Example suggestions |
|---|---|---|
| Format | where it will be posted, shape, target length | vertical for Reels/Shorts; landscape for YouTube |
| Cuts | how tight; anything that must stay or go | tight; natural pauses kept |
| Overall style | the look and pace | clean and minimal; energetic with zooms; match a reference; **custom** |
| Colours and fonts | brand colours, preferred font | dark blue and white; brand colours (ask for them); **custom** |
| Background | keep, or replace with what | plain gradient; their own image; keep original; **custom** |
| Titles | exact wording of the title, speaker name and role, end card | propose wording from the transcript; none; **custom** |
| Graphics | which points get a graphic, what kind, label language | flow chart, timeline, comparison, checklist, none; **custom** |
| Captions | language, size, plain or boxed | same as speech; translated; none; **custom** |
| Colour grade | strength | light; warm; none; **custom** |

Then ask what else the edit needs, and name whatever is missing: a logo, a background image, a reference video in `reference/`, correct spellings of names, real numbers for any chart, and whether the footage is private.

Finish by summarising the plan (cuts, style, titles, graphics with their times) and wait for the user's go-ahead. If a choice is something `render.py` cannot do yet, such as music or animated transitions, say so and ask whether to add it or leave it out.

## 5. The edit file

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

## 6. Graphs
Use `edits/example_graphics.py` as the example. It calls `setup(name)`, then `layer(start, end, draw)` once for each element, with `box`, `arrow` and `text` from `scripts/graphics.py`, and writes the edit file. Each element appears when it is spoken. Put graphs in empty space, away from the face and hands.

## 7. Lessons
- **Green screen:** test the key on one frame first. A bright screen worked at `similarity` 0.115; a dull one needed 0.04, and higher values erased hair and clothes.
- **Cut times:** check `agy` times against `silences.json`; they are approximate.
- **Tamil speech:** Whisper's transcript was unreliable. Use `agy`'s.
- **Automatic captions** come from Whisper. For Tamil use timed `caption_lines` (section 5). For captions translated from English, the `say` form also works.
- **Complex scripts:** the renderer uses complex text shaping, needed for Tamil.
- **Fast hands** can key badly because of motion blur.
