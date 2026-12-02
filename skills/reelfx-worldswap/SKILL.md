---
name: reelfx-worldswap
description: Crazy VFX look. A portal tears open next to the speaker's head and they're suddenly standing in an AI-generated world (local FLUX), with flash, sparks, shake, rim light, grade shift, letterbox, captions and SFX. Use when the user asks for a world swap, teleport, portal reveal, "put me in <place>", "change my background to <place> with a cool transition", or a reelfx crazy effect.
---

# reelfx worldswap

```bash
reelfx worldswap INPUT.mp4 -o OUTPUT.mp4 --prompt "where they end up" [--at SECONDS] [--bg image.png] [--seed N] [--format 9:16|16:9|source] [--start S --end S]
```

## Work loop

1. Write the prompt from the user's sentence: describe an **empty place** with mood and lighting (the tool already adds "nobody there" and a cinematic style). Pick something that pays off what they say in the clip.
2. Choose the reveal moment. Run `reelfx prep INPUT.mp4 ...` (or the full command with `--no-render`) and read `<work>/build/timeline.json`; put `--at` on the word that should trigger the swap (a punchline, "let's go", a place name). Without `--at`, it auto-picks a strong word about a third of the way in.
3. Run with `--no-render`, **read `snapshots/contact-sheet.jpg`** (frames just before, at, and after the reveal) and check that the portal opens in visible background, not behind the head. To move it, edit `portal: [x, y]` in `<work>/build/plan_worldswap.json` and re-run.
4. Render without `--no-render`, then send the MP4.

Notes
- FLUX runs locally through `mflux-generate` (set `REELFX_FLUX` if it's not on PATH). Images are cached per prompt+seed; change `--seed` for a variation. `--bg` skips generation.
- The cutout is a human-segmentation model: posters or artwork of people right behind the speaker can be picked up as "person". Pick a clip with a plain background for the cleanest result.
