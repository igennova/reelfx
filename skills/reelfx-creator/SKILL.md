---
name: reelfx-creator
description: reelfx "Creator" look, the author's energetic talking-head style - hook title typed on at the top, heavy Montserrat Black uppercase captions with a thick black outline typed letter by letter, hero words in a white box (black text) that jump beside the speaker with a soft flash and punch-in, yellow keywords, emoji pops. Use when the user asks for punchy creator captions, white box words, emoji captions, Hinglish / opinion talking heads, "my style", the two-minds style, or names reelfx creator.
---

# reelfx creator

```bash
reelfx creator INPUT.mp4 -o OUT.mp4 [--words "SMART,CREATIVE"] [--hook "CREATIVE MIND VS SMART MIND"] [--format 9:16|4:5|16:9]
reelfx edit INPUT.mp4 --style creator --words "..."
```

1. Run with `--no-render` and read `<work>/snapshots/contact-sheet.jpg`. Check that side blocks don't cover the face; if they do, set that block's `"side": null` in the plan.
2. `--hook` overrides the opening title (default: the first line). A short contrast hook ("X VS Y", a question, a number) works best.
3. Tune `<work>/build/plan_creator.json`: `hook`, `hook_t1`, `blocks` (t0, t1, words, side L/R/null, emoji), `heroes` (white box + flash + punch-in times), `keys` (yellow word times). Re-run without `--words/--hook` to keep your edits.
4. Emoji come from a small literal map (mind 🧠, money 💰, fast ⚡, win 🏆, no ❌, AI 🤖 ...), at most one per ~4 s; set `"emoji"` in a block to change or add one.
