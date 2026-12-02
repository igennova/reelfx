---
name: reelfx-clean
description: Turn a raw talking-head or podcast clip into a finished vertical reel with a giant word behind the speaker's head, word-by-word karaoke captions, punch-in zooms with a small shake on emphasis words, silence cuts and SFX. Use when the user asks to "edit this clip", "make this a reel/short", "add captions", "text behind my head", "giant word behind me", or names a reelfx clean theme.
---

# reelfx clean

One command, fully local: Whisper word timestamps → silence cut → 9:16 reframe around the speaker (for 16:9 input) → person cutout → HyperFrames render.

```bash
reelfx clean INPUT.mp4 -o OUTPUT.mp4 [--theme yellow|red|lime|cyan|pink|orange|purple|mono|fire] [--format 9:16|16:9|source] [--start S --end S]
```

## Work loop

1. Ask nothing you can default. Defaults: `--format 9:16` (a 16:9 podcast clip is reframed on the speaker), theme `yellow`. Only ask if the user wants to keep 16:9.
2. Run with `--no-render` first. It prints the project folder (`<input>.reelfx/clean` unless `--work` is set) and writes `snapshots/contact-sheet.jpg`. **Read the contact sheet** and check:
   - The giant words are meaningful (nouns, numbers, punchlines), not filler.
   - Captions match the speech (Whisper can mishear names and brands).
3. To fix anything, edit `<work>/build/plan_clean.json` and re-run the same command (every step is cached, so a re-run takes seconds):
   - `beats[].word`: the giant word for that beat (also edit `t0`/`t1` to move it).
   - `punches`: seconds where a punch-in zoom + shake + hit SFX lands.
   - `captions`: caption groups; fix spelling in `w`.
   - `--replan` throws the plan away and regenerates it.
4. Render: run again without `--no-render` (`--draft` for a quick preview). Send the MP4 to the user.

Heavy steps (Whisper, background removal, render) respect `$REELFX_LOCK` if the machine shares a build lock.
