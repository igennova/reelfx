---
name: reelfx-keynote
description: reelfx "Keynote" skill - cinematic, professional product-film editing for podcasts and interviews (founders, tech, business). Graded full-frame shots with letterbox bars, film grain, anamorphic flare streaks and an opening push-in on the face; big serif-italic words with a small-caps line behind the speaker's head; a stage scene where the speaker is cut out in front of live motion graphics (perspective grid floor, hologram rings, flowing wave lines, a light beam, drifting particles) with a giant outlined word scrolling behind; an orange spiral scene where the clip flies to the right as a tilted card and the spoken words turn on a 3D helix; a name lower third, numbers that count up, light-leak flare transitions and refined subtitles. Orange and white by default. Use when the user asks for cinematic, professional, documentary, keynote, Apple-style, premium interview editing, motion-graphics backgrounds, or names reelfx keynote.
---

# Keynote

The look of a high-end product film: calm, confident, expensive. Fewer moments, each one designed. Best on clean,
well-lit footage (4K sources crop to a sharp 9:16).

```bash
reelfx keynote IN.mp4 --no-render [--name "Mark Zuckerberg" --title "Founder & CEO, Meta"] [--words "FUTURE,WILD"] [--palette ember|ion|mono] [--start S --end E]
reelfx keynote IN.mp4 --draft
reelfx keynote IN.mp4 -o OUT.mp4
```
Over MCP: `preview` / `render` with template `keynote`; `get_plan` / `set_plan` with plan `keynote`; `skill("keynote")`.

## The pieces

| Piece | What it is | Use it for |
|---|---|---|
| `film` beat | the clip full frame, cinematic grade, letterbox bars, grain, flare streaks, a slow push-in; the first beat pushes straight into the face | most of the video, b-roll |
| behind-the-head type | a big serif-italic word (with a small-caps line) behind the speaker's head, in film and stage beats | the one word that carries each section |
| `stage` beat | the speaker cut out (rim light, shadow) over motion graphics drawn live: grid floor, hologram rings, wave lines, light beam, particles, scan line; a giant outlined word scrolling behind | the key idea, once or twice per minute |
| `spiral` beat (3-5 s) | the background turns orange, the clip flies to the right as a tilted card, the sentence's words turn on a 3D helix on the left, each one facing the camera as it is spoken | **the line people should remember** - one per video |
| `flare` in | a warm light leak sweeps across | topic changes |
| `zoom` in | a zoom-through from a tighter, blurred frame | ordinary sentence changes |
| `name` | a lower third that draws itself (`--name`, `--title`) | the first seconds |
| `stats` | thin display numbers that count up, with a rule and a label | every number that matters |
| subtitles | sentence case, brightening word by word (hidden during the spiral) | on by default |

## Rules

1. **Open on the face and the best line.** Trim so the first words are a strong thought from the speaker on camera
   (`--start`). The opening push-in does the rest.
2. **One spiral per video**, on the sentence people should remember (3-5 s, 5-14 words). The planner picks one in the middle; move it in the plan if a better line exists.
3. **Behind-the-head words are nouns or ideas** ("Future", "Conversation", "Wild"), 4+ letters, one every ~6 s.
4. **Stage scenes need the speaker on camera** (not b-roll); keep them 2-5 s.
5. **Orange and white** (`ember`) is the house style; `ion` (cyan) for tech/space, `mono` for serious topics.
6. Always set `--name/--title` for interviews: it makes it look produced.
7. Sound stays under the voice: swooshes on flares and the spiral, soft clicks on titles (asset library).

## The plan (edit this, not the HTML)

`<work>/build/plan_keynote.json`, times in OUTPUT seconds:
```json
{
 "palette": "ember", "captions": true,
 "beats":  [{"t0": 0, "t1": 3.2, "scene": "film", "in": "zoom"},
            {"t0": 9.8, "t1": 13.9, "scene": "spiral", "in": "cut"},
            {"t0": 13.9, "t1": 17.0, "scene": "stage", "in": "flare"}],
 "words":  [{"text": "FUTURE", "kicker": "imagine", "t0": 1.4, "t1": 3.2, "place": "behind"}],
 "spiral": {"t0": 9.8, "t1": 13.9, "words": [{"w": "one", "t": 10.1}, {"w": "of", "t": 10.3}]},
 "stats":  [{"text": "$10B", "label": "training runs", "t0": 20.1, "t1": 22.7}],
 "name":   {"text": "Mark Zuckerberg", "title": "Founder & CEO, Meta", "t0": 0.9, "t1": 4.4}
}
```

## Checklist

- [ ] The first frame is the speaker; the push-in lands on the face.
- [ ] Behind-the-head words sit inside the picture (not under the letterbox) and read with the head in front.
- [ ] The spiral words are inside the picture and the current word is readable; the card never leaves the frame.
- [ ] The stage scene shows the motion graphics around a clean cutout (no b-roll).
- [ ] Subtitles never collide with titles, the lower third or the spiral.
