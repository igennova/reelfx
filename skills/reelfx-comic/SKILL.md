---
name: reelfx-comic
description: reelfx 3D effect "Comic Panels" for talking-head clips: your clip's own key moments become inked comic panels (halftone, caption boxes, starbursts with the key word) that burst out from behind you on each key word, spin into place in 3D and stack up behind you, with action-line bursts. Use when the user asks for comic book, comic panels, manga panels, pop-art panels behind me, or names reelfx comic.
---

# reelfx comic: Comic Panels

Your clip's own key moments become inked comic panels (halftone, caption boxes, starbursts with the key word) that burst out from behind you on each key word, spin into place in 3D and stack up behind you, with action-line bursts. Built with Three.js inside HyperFrames, split around the person cutout so 3D passes in front of and behind the speaker.

```bash
reelfx fx comic INPUT.mp4 -o OUTPUT.mp4 [--format 9:16|16:9|source] [--start S --end S] [--no-captions]
```

## Work loop

1. Run with `--no-render` first. It transcribes, cuts silences, reframes to 9:16 (16:9 input is cropped around the speaker), cuts the person out and writes `snapshots/contact-sheet.jpg` in the project folder (`<input>.reelfx/comic` unless `--work` is set). **Read the contact sheet** before rendering.
2. Tune `<work>/build/plan_fx_comic.json` and re-run (cached steps make this fast):
   - `beats`: seconds where the effect flares (spin burst, pulse, scan, slam). Put them on the punchlines.
   - `words`: key words with times (used for panel captions).
   - `colors`: two hex colours. Each panel = one entry in `words` (time + caption word).
   - `--replan` regenerates the plan from the transcript.
3. Render without `--no-render` and send the MP4.

Best on a clip where the speaker is clearly separated from the background (the cutout is a human-segmentation model; posters of people behind the speaker can confuse it).
