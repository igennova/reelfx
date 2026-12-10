---
name: reelfx-warp
description: reelfx 3D effect "Warp Tunnel" for talking-head clips: just before the first hero word the room flashes away and you hyper-jump through a tunnel of light streaks and rings; every hero word is another jump (speed burst, shockwave ring, the tunnel shifts to its colour); streaks in front never cross your face. Cinematic text: letterbox, blur-in titles, film subtitles. Use when the user asks for warp, hyperspace, light-speed tunnel, fly through space, jump to warp, or names reelfx warp.
---

# reelfx warp: Warp Tunnel

On a beat the room flashes away and you hyper-jump through a tunnel of light streaks and rings; streaks rush past in front of you, with speed bursts and roll on every beat and a rim glow on you. Built with Three.js inside HyperFrames, split around the person cutout so 3D passes in front of and behind the speaker.

```bash
reelfx fx warp INPUT.mp4 -o OUTPUT.mp4 [--format 9:16|16:9|source] [--start S --end S] [--words "HERO,WORDS"] [--no-captions]
```

## Work loop

1. Run with `--no-render` first. It transcribes, cuts silences, reframes to 9:16 (16:9 input is cropped around the speaker), cuts the person out and writes `snapshots/contact-sheet.jpg` in the project folder (`<input>.reelfx/warp` unless `--work` is set). **Read the contact sheet** before rendering.
2. Tune `<work>/build/plan_fx_warp.json` and re-run (cached steps make this fast):
   - `beats`: seconds where the effect flares (spin burst, pulse, scan, slam). Put them on the punchlines.
   - `words`: key words with times (used for glyphs and beat timing).
   - `colors`: two hex colours. The swap moment is `swap` (seconds) in the plan.
   - `--replan` regenerates the plan from the transcript.
3. Render without `--no-render` and send the MP4.

Best on a clip where the speaker is clearly separated from the background (the cutout is a human-segmentation model; posters of people behind the speaker can confuse it).
