---
name: reelfx-helix
description: reelfx 3D effect "DNA Helix" for talking-head clips: two continuous ribbons of light twist around you over a soft nebula, behind your head and in front of your body (the front fades away over your face); hero words make it flare in their colour, spin and send a surge up the helix. Cinematic text: letterbox, blur-in titles, film subtitles. Use when the user asks for DNA helix, double helix, spiral of light around me, strands wrapping around me, or names reelfx helix.
---

# reelfx helix: DNA Helix

Two continuous ribbons of light twist around you over a soft nebula; the front half fades away over your face. Hero words (`--words "A,B"`) flare the helix in their colour and appear as cinematic titles. Built with Three.js inside HyperFrames, split around the person cutout so 3D passes in front of and behind the speaker.

```bash
reelfx fx helix INPUT.mp4 -o OUTPUT.mp4 [--format 9:16|16:9|source] [--start S --end S] [--words "HERO,WORDS"] [--no-captions]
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
