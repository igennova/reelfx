---
name: reelfx-coil
description: reelfx 3D effect "Word Coil" for talking-head and podcast clips: a glowing 3D spiral made of the speaker's own words. Each word lands in front of their chest as it is said, and everything already said winds up around the body, behind the head and out the top, with neon rails, light pulses, sparks and bloom. Use when the user asks for a glowing spiral of words, text spiralling around me, words wrapping around the speaker, a 3D text coil or vortex, or names reelfx coil.
---

# reelfx coil: Word Coil

A glowing 3D spiral of the speaker's own words, wrapped around the body. Each word lands in front of the chest as it is said, and the coil winds everything already said up and around, passing behind the head. Key words burn amber; beats flare the coil. Built with Three.js inside HyperFrames, split around the person cutout so the text passes in front of and behind the speaker. Rendered with bloom.

```bash
reelfx fx coil INPUT.mp4 -o OUTPUT.mp4 [--format 9:16|16:9|source] [--start S --end S] [--words "AI,ROBOTS"]
```

The coil replaces captions (it already spells every word), so captions are off for this effect.

## Work loop

1. Run with `--no-render` first. It transcribes, cuts silences, reframes 16:9 podcasts to 9:16 around the speaker, cuts the person out and writes `snapshots/contact-sheet.jpg` in the project folder (`<input>.reelfx/coil` unless `--work` is set). **Read the contact sheet** before rendering.
2. Tune `<work>/build/plan_fx_coil.json` and re-run (cached steps make this fast):
   - `words`: the key words that burn amber (match spoken words, upper case).
   - `beats`: seconds where the coil flares.
   - `colors`: [rail/text glow, key-word colour].
   - `turns` (default 2.7): how many turns of the coil stay visible. `bloom` (default 0.85): glow strength.
   - `--replan` regenerates the plan from the transcript.
3. Render without `--no-render` and send the MP4.

Best on a clip with one clear speaker. For multi-person podcast shots, use `--start/--end` on a stretch where the speaker is centred, or the reframe may pick the wrong person.
