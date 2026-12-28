---
name: reelfx-motion
description: Edit reels, talking-head clips, demos and explainers with reelfx when the user wants motion graphics synchronized to speech or specific moments. Use for kinetic captions, visual comparisons, animated callouts, timed screenshots or custom animation layered over a template. For a plain preset edit, use the matching template skill.
---

# reelfx motion editor

Make the edit understandable with sound off and preserve the speaker's meaning with sound on. Follow the requested pacing, format, brand and deliverables. For a critique or plan, stop at the requested artifact.

## Choose the cut first

Use this skill's enclosing reelfx checkout. Resolve any symlink to this folder and go up two directories for the repo root. The commands below run there with a fresh work directory. On Windows use `bin/reelfx.cmd` and `.venv/Scripts/python.exe`.

```sh
./bin/reelfx doctor
./bin/reelfx plan clip.mp4 --format 9:16 --work analysis
```

For long input, find a complete thought in the plan, then run `plan` again with the chosen `--start` and `--end` in a separate folder. Keep the same trim, language and subtitle options on the edit. Inspect the actual source, `build/words_src.json` and `build/edl.json`. Check names, units, numbers and negations against the recording. A transcript can mishear a number. Keep qualifications and the answer to a question in the cut.

Choose moments where a picture will help. For each, identify the spoken anchor, what should become clear, the visual action and when to clear it. Let the viewer see the speaker between dense graphics.

| What the line does | A useful treatment |
|---|---|
| Introduces an unfamiliar term | Emphasize the phrase with a timed caption style. Avoid repeating it in a headline. |
| Compares two quantities | Reveal two bars on a shared zero baseline once both numbers are known. Check the quantities share a unit. |
| Demonstrates an action | Show the relevant screenshot or screen recording as the action starts. Keep a stable crop through the result. |
| Lists steps | Let each step appear when spoken. Use Room for a sequence of tiles, or Gallery for supplied images. |
| Changes topic | Cut on the thought boundary. Use a transition only when it clarifies the change. |
| Shares a personal moment | Hold the shot. Leave the face and pauses clear. |

Reuse one type hierarchy, accent and motion direction. Give the viewer time to read the settled graphic. Check the most crowded frame at phone size. Keep effects under the voice at the default gain of 0.4. A title, zoom or transition can already include a sound.

## Build a timed edit

For precise control, write a small JSON brief in the working directory. Use the [motion planner](scripts/plan_motion.py) to generate a reelfx plan. This example assumes a 6.696-second clip that says “40 minutes” and later “10 minutes”. Replace the values and words with evidence from the actual material.

```json
{
  "captions": "studio",
  "cues": [
    {"phrase": "40 minutes", "type": "text", "style": "highlight"},
    {"phrase": "editing one clip", "type": "zoom"},
    {"phrase": "10 minutes", "duration": 2.9, "type": "compare",
     "labels": ["Before", "Now"], "values": [40, 10], "unit": "min"},
    {"phrase": "minutes", "occurrence": 2, "type": "text", "style": "highlight"}
  ]
}
```

```sh
.venv/bin/python skills/reelfx-motion/scripts/plan_motion.py cues.json \
  --words analysis/build/words_src.json --duration 6.696 -o edits.json
./bin/reelfx custom clip.mp4 --edits edits.json --format 9:16 --work motion --no-render
```

- Set `--duration` to the selected source length before silence cuts. Use end minus start or read the untrimmed file with `ffprobe -v error -show_entries format=duration -of csv=p=0 clip.mp4`.
- `phrase` matches consecutive words ignoring case and outer punctuation. Match the actual transcript spelling. Repeated phrases require a one-based `occurrence`. A cue spans the phrase unless `duration` overrides it. Optional `shift` moves both ends by signed seconds.
- For screen actions or silent footage use `{"at":1.2,"duration":2,"type":"title","text":"Import footage"}`. Omit `--words` when every cue uses `at`. Set `captions` to `none` for a silent design.
- The helper accepts reelfx segment fields such as `{"type":"pic","src":"screen.png","place":"full"}`, `{"type":"made","id":"cards"}` and `{"type":"text","style":"boxed"}` together with the timing fields above. Use `coil` or `helix` in a given custom edit. Check the installed effect catalogue for options.
- `compare` is a helper cue. Supply two short labels, two nonnegative numbers and their shared unit. At least one value must be positive. Use `accent` (six-digit hex), `placement` (upper or lower) and `side` (left or right on wide video) to match the shot. The helper turns the [bar animation](assets/comparison.js) into a local `made` effect. It prints the file path under `~/.reelfx/made/`. Keep this file with the plan for rebuilds, or regenerate it from the brief on another machine.
- To keep a named template, omit `captions` from the brief and run the helper with `--overlay -o motion/over.json`. Then run e.g. `./bin/reelfx studio clip.mp4 --work motion --no-render`. Template overlays support titles, pictures, comparisons, motion and transitions. Per-phrase caption changes and shaders need Custom. The helper preserves existing output files. Use a fresh path for a revision and retain any existing user cues.
- CLI cue times start at zero within the selected source. reelfx maps them through cuts. Use `--cut-silence --smart` on Custom when removing pauses and retakes suits the brief. After cutting, verify actual cue positions against `motion/build/timeline.json`. For MCP `preview` or `render`, add the trim start to both cue times before sending `segments` because MCP subtracts it.

## Inspect and deliver

Open `motion/snapshots/contact-sheet.jpg` and, for vertical work, `safe-zones.jpg` and `motion/build/safezone.json`. Inspect the entrance, settled position and exit of important graphics. Automatic checks can miss text baked into video overlays. Check the build log for skipped effects. Confirm that units, bar lengths and labels match the statement and that no graphic covers eyes, mouth or subtitles. Revise the brief or plan, keeping generated HTML untouched. Preview up to three correction rounds.

When an export is requested, repeat the approved command without `--no-render` and use a separate output path. Add `--save-srt` if needed. Check final frames, audio alignment, stream duration and any subtitle end times. Report the file, key choices, any omitted effects and unresolved issues. Retain editable source files for later changes.
