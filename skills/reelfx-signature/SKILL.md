---
name: reelfx-signature
description: reelfx "Signature" look, the author's own motivational reel style - widescreen picture kept whole in a band across a black vertical frame, tall Anton uppercase captions rising in word by word, red emphasis words, full-screen red title cards that wipe in on hero words (closing card white-then-black, e.g. "YOUR / GOAL."), slow pushes, film grain. Use when the user asks for red title cards, motivational / reflective reel, "my style", the one-step-closer style, or names reelfx signature.
---

# reelfx signature

```bash
reelfx signature INPUT.mp4 -o OUT.mp4 [--words "FAILURE,CLOSER,GOAL"] [--format 9:16|4:5|16:9] [--start S --end S]
reelfx edit INPUT.mp4 --style signature --words "..."
```

1. Run with `--no-render` and read `<work>/snapshots/contact-sheet.jpg`.
2. Hero words (`--words`) become red title cards the first time each is said; the last one closes the reel and holds ~0.9 s past the voice. The word(s) just before a hero join its card when they belong to the phrase ("ONE STEP / CLOSER"). About one card per 3.5 s at most.
3. Tune `<work>/build/plan_signature.json`: `cards` (t0, t1, lines, last), `red` (times of red caption words), `push` (camera scale keyframes). Re-run without `--words` to keep your edits.
4. Widescreen sources sit in a band; vertical sources fill the frame. No person cutout is needed, so it is fast.
