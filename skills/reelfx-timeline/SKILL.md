---
name: reelfx-timeline
description: reelfx 3D effect "Light Timeline" for talks, podcasts and talking heads: a glowing neon 3D timeline runs behind the speaker into the dark, every spoken word becomes a milestone on it, and chosen hero words rocket out from behind the speaker and slam in huge (RGB split, halo shockwave, sparks, flash, shake, boom). Use when the user asks for a glowing timeline behind someone, words slamming in, a crazy edit of a quote, or names reelfx timeline.
---

# reelfx timeline: Light Timeline

A glowing 3D timeline runs behind the speaker. Every spoken word appears on it as a milestone: a node, a stalk and a label. The timeline glides so the word being said sits right behind the head. Hero words fly out of the dark behind the speaker, punch through them and slam in at the lower third with RGB split, a halo shockwave behind the head, sparks, a white flash, frame shake and a boom.

```bash
reelfx fx timeline INPUT.mp4 -o OUTPUT.mp4 --words "FAMILIAR,SURPRISING" [--start S --end S]
```

`--words` slams **every** time one of those words is said; without it, reelfx picks key words from the transcript. Captions are off, because the timeline already shows every word.

## Clipping from a long video (YouTube talk or podcast)

1. Download only the section around the quote: `yt-dlp -f "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b" --download-sections "*7:05-7:50" --force-keyframes-at-cuts -o raw.mp4 URL` (update yt-dlp if only 360p shows up).
2. Transcribe it (whisper-cli `-ml 1 -oj`) and find the quote's first and last word times, then pass `--start/--end` in raw-file seconds. End about 0.4 s after the last word.

Multi-camera footage is handled: reelfx detects camera cuts, tracks the head every 0.5 s inside each shot, and pans the 9:16 crop smoothly, jumping only at cuts.

## Work loop

1. `--no-render` first and **read `snapshots/contact-sheet.jpg`**. It snapshots just before and after each slam.
2. Tune `<work>/build/plan_fx_timeline.json` (`heroes`: [{t, word}], `colors`, `bloom`) and re-run. Pass `--words` again to rebuild `heroes` from the transcript.
3. Render and send.
