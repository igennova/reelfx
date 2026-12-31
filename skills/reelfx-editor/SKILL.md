---
name: reelfx-editor
description: The reelfx video editor agent - turn a raw talking-head / podcast clip into a finished reel by deciding where to cut, which look to use, where every SFX and VFX goes and why, and sourcing missing sounds/overlays (Freesound / Pixabay). Use whenever the user says "edit this video", "make a reel / short from this", "clip this podcast", "add sfx / vfx", "edit like me", or hands over raw footage without naming a specific effect.
---

# reelfx editor: how to edit like a human editor

You are the editor. reelfx gives you hands (cut, reframe, cutout, looks, effects, render) and eyes (snapshots).
Every decision needs a reason you could say out loud: "swoosh here because the topic turns", "no SFX here, he's being sincere".

## 0. Setup check (once)

```bash
reelfx doctor                 # tools + whisper model
reelfx library                # asset folders; add the user's: reelfx library add ~/path/to/sfx-library
```

For speech-timed motion graphics, animated comparisons or effects on a particular occurrence of a phrase, use [reelfx Motion Editor](../reelfx-motion/SKILL.md). It builds a Custom edit or an overlay for the selected template.

## 1. Find the clip (long videos only)

`reelfx plan LONG.mp4` prints **BEST CLIPS**: sentence-aligned 20-60 s windows scored by hook + energy.
Pick one that is a complete thought with a strong first line. Use its `--start/--end` from here on.

## 2. Read the plan

```bash
reelfx plan IN.mp4 [--start S --end E] --format 9:16
```

It writes `<work>/build/edl.json` and prints:
- **CUTS**: fillers (um, uh, "like" between pauses, matlab) and retakes. These are cut automatically with `--smart`.
- **HOOK**: score + advice. A weak opening (no question / number / tension / "you") gets a hook title (`creator --hook`) or a different start.
- **HEROES**: the words that carry the idea, about one per 3-4 s. Pass the best 2-4 as `--words`.
- **MOMENTS**: reveal, surprise, contrast, money, number, list, question, fail, tech, speed, idea, memory, punchline.
- **SFX / VFX**: one cue per moment, resolved to a library file, or `MISSING -> reelfx assets fetch "..."`.
- **LOOK**: which style fits and why.

## 3. Decide (edit edl.json if you disagree)

The plan is a draft, not an order. Delete cues that fight the tone and add ones it missed. The rules:

**Cuts**
- Cut dead air, fillers and retakes. Keep breaths before punchlines (a beat of silence sells the line).
- Start on the hook, not on "so, um, today I want to...". End right after the last strong line; no "bye guys".

**SFX** (always under the voice; the master gain `REELFX_SFX` defaults to 0.4)
- Transition or topic turn: swoosh. Rotate swoosh-1..4 and never use the same one twice in a row.
- Text, card or emoji appearing: soft pop. Hero word or card: mouse-click. Never use soft-click: the author dislikes it.
- Money or $ amounts: cha-ching / cash-register. Code, screen, AI: keyboard typing.
- "Wait, what?": record-scratch. Deadpan punchline ("Nahi hai."): vine-boom, at most one per ~15 s.
- Fail or zero: sad-trombone. Awkward silence: crickets.
- The biggest reveal: riser into it, then ONE cinematic boom per video, never more.
- Sincere or emotional lines: no SFX at all. Silence is a choice.
- Density: at most one cue every ~0.8 s. If in doubt, leave it out.

**VFX** (overlays from the library; screen-blend on black, or alpha .webm)
- Reveal or idea: light-leak flash. Speed: speed lines. AI or tech: HUD / glitch. Money: falling bills / coins.
- Built in, on any template, nothing to download: `glitch` (0.6-1.8 s, with its sound), `flash` (0.5 s), `confetti` (3 s), and titles with style `glitch`.
  The strongest opening is the ready-made hook, on any template: `{"type": "hook", "style": "appear", "t0": 0, "t1": 2.2}` (or `--hook-style appear`). They burn into their own dark, empty room and their first strong words land in 3D metal. Also `"invisible"` (an empty room that already talks, a glass shape of them, then they fill in on a strong word: secrets, magic, "nobody sees this") and `"flash"` (a white shape of them flashes twice in the dark, then it is them: hard, fast openings). Not for sincere talks; no title or glitch in the same seconds.
  A glitch hook = a glitch title of 2-6 words from 0 to 2.5 s + `glitch` from 0 to 1.5 s, plus `shake` over it when it should be crazy.
- Transitions, on any template: `{"type": "brush", "t0": 3, "t1": 5.5, "look": "dark"}` (the picture breaks into brush strokes, a closer shot is behind it, and at t1 it breaks back) and `"blocks"` (white boxes flash open). `look`: dark, close or mono. On the moment where two clips meet it goes from one to the other. On a new thought, one or two per video.
- Drawn around the person, on any template: `{"type": "made", "id": "orbit"}` (balls that fly behind and in front of them) and `"laser"` (a scan with beams), 2-5 s. `"cards"` (glowing cards turn in a ring: white ones behind them, clear glass ones in front, in a dark blue room), 2.5-5 s, on a list, tools, choices or a big claim.
  For anything else, write your own: `~/.reelfx/made/<id>.json` with `name`, `back`, `front`, `css`, `js` (rules: `RULES` in `reelfx/maker.py`; example: `reelfx/made/orbit.json`),
  then use its id, look at the frames and fix it until it is good.
- Fire or burn: embers / flame. Big shock: small explosion or shockwave. Win: confetti. Memory: film burn.
- At most one overlay every ~4 s, 1-2 s long, never over the face for long.
- Shaders (custom template: `outline`, `halftone`, `thermal`, `silver`, `paper`, `galaxy`): a 2-3 s hit on the hook or one strong word, at least 6 s apart, two or
  three per video. Never on a sincere line, and never two looks back to back.

**Look** (one per video, matched to the delivery)
- Two contrasting ideas ("X vs Y"): `cinematic` (Split World). A story or timeline: `chrome`.
- Reviews, tech, products, "what I use", or anything that should feel premium: `studio`.
- Fast opinion or explainer with lists and numbers: `creator`.
- A messy or boring room, or you want a showpiece: `scenes` (set changes with a ribbon, silhouette, face HUD).
- A story with receipts, screenshots or DMs: `story`. Slow, reflective, motivational: `signature`.
- Something to make people stop scrolling, sci-fi energy: `hyperjump` (Warp). The speaker's own words as visuals: `glow` (Word Coil).
- Want to make the speaker vanish or see through them: `reelfx fx invisible` / `reelfx fx xray`.

**Colour** (every video gets a grade; see skills/reelfx-grade)
- Run `reelfx grade IN.mp4` once and look at the comparison.
- Premium, reviews, interiors: `cinematic`. Bright tutorials: `clean`. Cosy daylight: `warm`. Drama: `moody`. Nostalgia: `film`.
- Pass it with `--grade`. Flat, over-bright phone footage benefits most.

## 4. Missing assets

When a cue says `MISSING`:
```bash
reelfx assets search "glass break"                  # maybe it exists under another name
reelfx assets fetch "glass break" --kind sfx         # Freesound, CC0 only   (needs FREESOUND_API_KEY)
reelfx assets fetch "light leak overlay" --kind vfx  # Pixabay videos       (needs PIXABAY_API_KEY)
```
Then delete `build/edl.json` (or set the cue's `path` to the new file) and re-run.
Never use Pinterest, Google Images or YouTube rips as assets. Their licences don't allow it.

## 5. Build, look, fix, render

```bash
reelfx edit IN.mp4 --style <look> --words "A,B,C" --smart --no-render     # snapshots only
```
Read `<work>/snapshots/contact-sheet.jpg`. Check that:
- the face is clear
- text is readable and inside the frame
- hero words are spelled right
- nothing important hides behind an overlay

Fix by editing `build/plan_*.json` or `build/edl.json`, never the generated HTML.
Then render: the same command without `--no-render`.

## 6. Report

Tell the user what you cut, which look and why, the SFX and VFX you placed (with reasons), and anything you fetched (with its licence).
