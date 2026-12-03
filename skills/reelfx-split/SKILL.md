---
name: reelfx-split
description: reelfx 3D effect "Split World" for talks, podcasts and talking heads built on a contrast (familiar vs surprising, old vs new, before vs after): a glowing jagged seam tears open behind the speaker's head, with a warm golden world on one side and a glitchy neon world on the other; on each hero word its world floods across the frame. Hero words punch in as bold yellow blocks, captions are clean white. Use when the user asks for a split world, two worlds, a contrast edit, or names reelfx split.
---

# reelfx split: Split World

A glowing seam tears open right behind the speaker's head. Left of it is a calm, warm world: golden light, soft bokeh and drifting lanterns. Right of it is a glitchy neon world: speed streaks, glitch blocks, chromatic split, and neon shards flying past (some in front of the speaker). When a hero word is said, its world surges across the frame and the seam sprays sparks. Hero words punch in as big yellow blocks with black Anton lettering, and captions are white with the active word in yellow.

```bash
reelfx fx split INPUT.mp4 -o OUTPUT.mp4 --words "FAMILIAR,SURPRISING" [--format 16:9] [--start S --end S]
```

The **first** word in `--words` belongs to the warm world and the rest to the neon world. Every time one of them is said, that world floods in. Sound is one soft click per hero word (`REELFX_SFX` scales it).

## Work loop

1. `--no-render` first and **read `snapshots/contact-sheet.jpg`**. It snapshots just before and after each hero word.
2. Tune `<work>/build/plan_fx_split.json` (`heroes`: [{t, word}]) and re-run. `--words` rebuilds the heroes from the transcript.
3. Render and send.

For multi-camera talks and podcasts the reframe detects camera cuts and follows the head (see `reelfx-timeline` for clipping a section from YouTube).
