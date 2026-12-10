---
name: reelfx-scenes
description: reelfx "Scenes" look - lift the speaker out of their real room into cinematic sets (generated locally with FLUX or your own images) that change on the hero words behind a glossy ribbon that sweeps behind the head and across the body; a paper-silhouette scene with a serif headline; a face-tracking HUD with mono readouts; the opening line flying in on an arc over the head; bold captions with the hero word in serif italic. Use when the user asks for background change / replace my background / put me in a cinematic room / ribbon line effect / silhouette / face tracking HUD, or names reelfx scenes.
---

# reelfx scenes

```bash
reelfx scenes clip.mp4 --words "SMART,CREATIVE,AI"                  # sets generated with FLUX (cached)
reelfx scenes clip.mp4 --bg room1.jpg,room2.jpg --words "A,B"         # your own set images
reelfx scenes clip.mp4 --prompt "a neon arcade at night|a japanese tea room"
```

How it works:
- **Scene changes:** each hero word changes the scene. The ribbon draws in, the set swaps behind it, and the ribbon draws out. The order is set, paper, set, set, paper, and so on.
- **Ribbon layers:** the ribbon is drawn in two layers. The upper swoop goes behind the cutout and the lower band crosses in front of the body.
- **Paper scene:** off-white paper, the speaker as a black silhouette, and a headline made of the 1-2 words before the hero (Playfair italic) plus the hero word, huge.
- **HUD:** yellow corner brackets lock onto the face using pose landmarks (the optional pose tracker; falls back to the matte), with mono readouts. Spoken numbers get a big mono stat ("10x").
- **B-roll:** shots with nobody in frame (screen recordings, B-roll) play the real footage, and paper scenes avoid them.
- **Relight:** the speaker gets the cinematic subject grade plus warmth, to match tungsten sets.

Check `snapshots/contact-sheet.jpg`: the ribbon shouldn't cross the face, and the sets should match the speaker's lighting direction.
Tune `build/plan_scenes.json`:
- `scenes[]`: `kind` set/paper, `img`, `lead`, `hero`
- `ribbons`: times
- `hud[]`: `stat`
- `arc.words`
- `broll`

Delete it or pass `--replan` to regenerate.
