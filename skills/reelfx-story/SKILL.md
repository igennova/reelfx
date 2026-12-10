---
name: reelfx-story
description: reelfx "Story" look - the storytime format done properly - the clip plays in a rounded floating card on a rich colour background that shifts colour between chapters, the card tilts and punches on the beats, receipts/screenshots slap on like stickers (tilt, shadow, pop) and peel away, and big lowercase captions type on word by word with a blinking cursor. Use when the user wants storytime / receipts / screenshot proof / "video in a box on a colour background", or names reelfx story.
---

# reelfx story

```bash
reelfx story clip.mp4 --proof dm.png@6.2 --proof profile.png@13
reelfx story clip.mp4 --palette sunset        # royal | sunset | mint | mono (default: contrasts the footage)
```

- The card keeps the clip's shape but goes portrait-ish (wide clips are cropped around the speaker).
- A new chapter (background colour) starts at a sentence boundary every ~5 s.
- Receipts land above the card on alternating sides at the given second, stay ~2.6 s and peel off. Use real screenshots the user provides; blur private info first.
- Tune `build/plan_story.json`:
  - `chapters` (t, bg, accent)
  - `proofs` (t0, t1, img, side, tilt)
  - `punches`, `tilts`
