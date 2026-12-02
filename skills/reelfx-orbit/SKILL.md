---
name: reelfx-orbit
description: reelfx 3D effect "Orbit" for talking-head clips: tilted glowing rings, planets with light trails, and the key words you say flying in to circle your head in real 3D (in front of the face, behind the head). Use when the user asks for orbit, rings around my head, planets circling me, words orbiting me, or names reelfx orbit.
---

# reelfx orbit: Orbit

Tilted glowing rings, planets with light trails, and the key words you say flying in to circle your head in real 3D (in front of the face, behind the head). Built with Three.js inside HyperFrames, split around the person cutout so 3D passes in front of and behind the speaker.

```bash
reelfx fx orbit INPUT.mp4 -o OUTPUT.mp4 [--format 9:16|16:9|source] [--start S --end S] [--no-captions]
```

## Work loop

1. Run with `--no-render` first. It transcribes, cuts silences, reframes to 9:16 (16:9 input is cropped around the speaker), cuts the person out and writes `snapshots/contact-sheet.jpg` in the project folder (`<input>.reelfx/orbit` unless `--work` is set). **Read the contact sheet** before rendering.
2. Tune `<work>/build/plan_fx_orbit.json` and re-run (cached steps make this fast):
   - `beats`: seconds where the effect flares (spin burst, pulse, scan, slam). Put them on the punchlines.
   - `words`: key words with times (used for orbiting words).
   - `colors`: two hex colours. `--words "AI,MONEY,FUTURE"` picks the orbiting words yourself.
   - `--replan` regenerates the plan from the transcript.
3. Render without `--no-render` and send the MP4.

Best on a clip where the speaker is clearly separated from the background (the cutout is a human-segmentation model; posters of people behind the speaker can confuse it).
