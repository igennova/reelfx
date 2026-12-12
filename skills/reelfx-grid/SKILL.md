---
name: reelfx-grid
description: reelfx "Grid" look - the Studio type system (wide Unbounded type, clean subtitles that brighten word by word, giant words behind the head, red-bar lower thirds, question headings) on a moving set - every other sentence the room swaps to an animated grid behind the speaker (a dark grid wall with a red glow behind the head, or a perspective grid floor with a red horizon), opened and closed with a circle wipe from the face. Use when the user wants "grid background", "background changes", "tech / futuristic set", or names reelfx grid.
---

# reelfx Grid

```bash
reelfx grid clip.mp4                                   # 9:16, sets and words picked by the editor brain
reelfx grid clip.mp4 --words "CGI,PROBLEM" --format 16:9
reelfx grid clip.mp4 --no-render                        # build + snapshots, then edit build/plan_grid.json
```

It is the Studio engine (`reelfx/looks/studio.py`, `grid=True`), so everything in `skills/reelfx-studio/SKILL.md` applies.
What Grid adds:

| Piece | When |
|---|---|
| Grid set (`"type": "set"`, `"look": "wall"` or `"floor"`) | every other sentence from the second one, 1.8–6.5 s long, alternating wall / floor |
| Circle wipe from the face | in and out of every set |
| White big words | a behind-the-head word that overlaps a set is always white (the set is dark) |

## Rules

1. Sets need the person cutout. On B-roll or screen recordings (no person in the cutout) the set is skipped automatically; keep it that way.
2. A busy wall right behind the speaker (neon signs, posters of people) can leak into the cutout and show on the grid. Check the snapshots; if it shows, shorten or delete that set in `plan_grid.json`.
3. Keep at least one sentence in the real room between sets, so the swap reads as a change.
4. Plan edits: move a set by changing its `t0`/`t1`, switch `look`, or delete it. Then re-run without `--replan`.

## Checklist

- Face clear, nothing from the old room floating next to the head on the grid.
- Big words readable (white on the grid, dark on bright walls).
- Headings wrap between words, never mid-word.
