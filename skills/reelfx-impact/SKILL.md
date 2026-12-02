---
name: reelfx-impact
description: reelfx 3D effect "Impact Letters" for talking-head clips: heavy extruded 3D chrome (or stone) letters drop from the sky and slam down behind your head on key words: red-hot edges, sparks, dust, molten cracks in the wall and a whole-frame shake; the next word knocks the old one away. Use when the user asks for impact text, 3D letters crashing down, heavy metal title, stone letters, word slam, or names reelfx impact.
---

# reelfx impact: Impact Letters

Heavy extruded 3D chrome (or stone) letters drop from the sky and slam down behind your head on key words: red-hot edges, sparks, dust, molten cracks in the wall and a whole-frame shake; the next word knocks the old one away. Built with Three.js inside HyperFrames, split around the person cutout so 3D passes in front of and behind the speaker.

```bash
reelfx fx impact INPUT.mp4 -o OUTPUT.mp4 [--format 9:16|16:9|source] [--start S --end S] [--no-captions]
```

## Work loop

1. Run with `--no-render` first. It transcribes, cuts silences, reframes to 9:16 (16:9 input is cropped around the speaker), cuts the person out and writes `snapshots/contact-sheet.jpg` in the project folder (`<input>.reelfx/impact` unless `--work` is set). **Read the contact sheet** before rendering.
2. Tune `<work>/build/plan_fx_impact.json` and re-run (cached steps make this fast):
   - `beats`: seconds where the effect flares (spin burst, pulse, scan, slam). Put them on the punchlines.
   - `words`: key words with times (used for slams).
   - `colors`: two hex colours. `--words "AI,TAKEOVER"` sets the slammed words; set `"material": "stone"` in the plan for stone letters. Renders with software GL automatically (slower) because the hardware path loses its WebGL context on macOS.
   - `--replan` regenerates the plan from the transcript.
3. Render without `--no-render` and send the MP4.

Best on a clip where the speaker is clearly separated from the background (the cutout is a human-segmentation model; posters of people behind the speaker can confuse it).
