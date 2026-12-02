---
name: reelfx-holo
description: reelfx 3D effect "Hologram Grid" for talking-head clips: the room de-rezzes into a neon holodeck: grid floor to a glowing horizon, a grid wall, floating wireframe solids, data motes; you flicker into a hologram with scanlines and a laser scan through you on beats. Use when the user asks for hologram, holodeck, cyber grid, neon grid floor, tron-like world, digital world, or names reelfx holo.
---

# reelfx holo: Hologram Grid

The room de-rezzes into a neon holodeck: grid floor to a glowing horizon, a grid wall, floating wireframe solids, data motes; you flicker into a hologram with scanlines and a laser scan through you on beats. Built with Three.js inside HyperFrames, split around the person cutout so 3D passes in front of and behind the speaker.

```bash
reelfx fx holo INPUT.mp4 -o OUTPUT.mp4 [--format 9:16|16:9|source] [--start S --end S] [--no-captions]
```

## Work loop

1. Run with `--no-render` first. It transcribes, cuts silences, reframes to 9:16 (16:9 input is cropped around the speaker), cuts the person out and writes `snapshots/contact-sheet.jpg` in the project folder (`<input>.reelfx/holo` unless `--work` is set). **Read the contact sheet** before rendering.
2. Tune `<work>/build/plan_fx_holo.json` and re-run (cached steps make this fast):
   - `beats`: seconds where the effect flares (spin burst, pulse, scan, slam). Put them on the punchlines.
   - `words`: key words with times (used for glyphs and beat timing).
   - `colors`: two hex colours. The de-rez moment is `swap` (seconds) in the plan.
   - `--replan` regenerates the plan from the transcript.
3. Render without `--no-render` and send the MP4.

Best on a clip where the speaker is clearly separated from the background (the cutout is a human-segmentation model; posters of people behind the speaker can confuse it).
