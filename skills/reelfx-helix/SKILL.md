---
name: reelfx-helix
description: reelfx 3D effect "DNA Helix" for talking-head clips: a double helix of light (glowing strands, rungs and drifting glyphs from your own words) twisting around your body, passing in front of your face and behind your head; it spins harder and flares on every beat. Use when the user asks for DNA helix, double helix, spiral of light around me, strands wrapping around me, or names reelfx helix.
---

# reelfx helix: DNA Helix

A double helix of light (glowing strands, rungs and drifting glyphs from your own words) twisting around your body, passing in front of your face and behind your head; it spins harder and flares on every beat. Built with Three.js inside HyperFrames, split around the person cutout so 3D passes in front of and behind the speaker.

```bash
reelfx fx helix INPUT.mp4 -o OUTPUT.mp4 [--format 9:16|16:9|source] [--start S --end S] [--no-captions]
```

## Work loop

1. Run with `--no-render` first. It transcribes, cuts silences, reframes to 9:16 (16:9 input is cropped around the speaker), cuts the person out and writes `snapshots/contact-sheet.jpg` in the project folder (`<input>.reelfx/helix` unless `--work` is set). **Read the contact sheet** before rendering.
2. Tune `<work>/build/plan_fx_helix.json` and re-run (cached steps make this fast):
   - `beats`: seconds where the effect flares (spin burst, pulse, scan, slam). Put them on the punchlines.
   - `words`: key words with times (used for glyphs and beat timing).
   - `colors`: two hex colours. 
   - `--replan` regenerates the plan from the transcript.
3. Render without `--no-render` and send the MP4.

Best on a clip where the speaker is clearly separated from the background (the cutout is a human-segmentation model; posters of people behind the speaker can confuse it).
