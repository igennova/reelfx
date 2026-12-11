---
name: reelfx-hype
description: reelfx "Hype" skill - high-energy creator editing for podcasts, reactions and hot takes. The clip stays full frame; on the strongest lines the edit erupts - the spoken phrase slams onto the speaker's chest word by word in tall red condensed type, the hero word lands across the top in chrome letters behind the head, a neon light ribbon swoops in behind the speaker and out over the shoulder, and on the biggest line the room vanishes into a neon light tunnel (rushing frames, light rays). Colour-split glitch cuts, punch-ins with a shake on every hero word, bold captions with the spoken word lit. Red by default, violet and acid palettes. Use when the user asks for hype, viral, energetic, "insane" moments, neon, chrome text, glitch, MrBeast/podcast-clip style editing, or names reelfx hype.
---

# Hype

Calm most of the time, then it explodes on the lines that matter. The contrast is the whole trick: a video where
everything slams is a video where nothing does.

```bash
reelfx hype IN.mp4 --no-render [--words "INSANE,CRAZY"] [--palette red|violet|acid] [--start S --end E]
reelfx hype IN.mp4 --draft
reelfx hype IN.mp4 -o OUT.mp4
```
Over MCP: `preview` / `render` with template `hype`; `get_plan` / `set_plan` with plan `hype`; `skill("hype")`.

## The pieces

| Piece | What it is | Use it for |
|---|---|---|
| hype moment, `ribbon` | the phrase slams onto the chest one word at a time (red, condensed); the hero word lands in chrome behind the head; a neon ribbon draws itself behind the speaker; punch-in + shake on the hero | every strong line, one every ~6-8 s |
| hype moment, `tunnel` | the same stack, but the room vanishes: the speaker is cut out over a neon light tunnel; glitch in and out | **the one line people will quote**, once (twice in videos over a minute) |
| glitch | red/cyan colour-split slices of the clip with a flash | the opening and every tunnel switch (automatic) |
| camera | slow push between moments, punch-in on each hero word | automatic |
| captions | bold, 2-4 words, the spoken word lit in the accent colour; hidden while a stack is on screen | on by default |
| sounds | impact on hero words, swoosh on ribbons, glitch on tunnel switches (asset library, under the voice) | automatic |

## Rules

1. **The hero word is the payoff**, said last: "this shit is actually **INSANE**", "how do they **KILL**". Adjectives
   and verbs with charge (insane, crazy, kill, never, million) beat plain nouns. The planner prefers them.
2. **The chest words are the spoken phrase**, in order, 1-5 words, never across a comma: "THIS SHIT", "HOW DO THEY",
   "THE FUCK OUT OF PEOPLE". If nothing strong comes before the hero, the phrase after it is used.
3. **Leave room to breathe**: at least 1.5 s between moments, at most one every ~7 s. Captions carry the rest.
4. **One tunnel** per video (two over a minute), on the moment with the most energy, never the first one.
5. **Moments need a face on camera**: the cutout and the ribbon need the speaker. Avoid b-roll and wide two-shots.
6. **Red** is the house style; `violet` for tech/night, `acid` for gaming/music.
7. Profanity is the speaker's: keep it if the clip has it and the platform allows it; otherwise edit the plan.

## The plan (edit this, not the HTML)

`<work>/build/plan_hype.json`, times in OUTPUT seconds:
```json
{
 "palette": "red", "captions": true,
 "moments": [
  {"t0": 2.4, "t1": 4.3, "kind": "ribbon", "hero": {"text": "UNSCRIPTED", "t": 2.55}, "body": []},
  {"t0": 10.5, "t1": 13.8, "kind": "tunnel", "hero": {"text": "SCARE", "t": 10.61},
   "body": [{"text": "THE", "t": 11.1}, {"text": "FUCK", "t": 11.3}, {"text": "OUT", "t": 11.7}, {"text": "OF", "t": 12.0}, {"text": "PEOPLE", "t": 12.2}]},
  {"t0": 19.5, "t1": 21.4, "kind": "ribbon", "hero": {"text": "KILL", "t": 20.15},
   "body": [{"text": "HOW", "t": 19.7}, {"text": "DO", "t": 19.8}, {"text": "THEY", "t": 19.9}]}
 ]
}
```
`hero.t` and each `body[].t` are the moments the word is spoken (from the transcript); the word slams in then.
`t0` must be at or before the first word, `t1` about a second after the last.

## Checklist

- [ ] The chrome hero word reads with the head in front of it (not hidden by the head, not off the top).
- [ ] The chest words sit on the chest, inside the frame, never over the mouth.
- [ ] The ribbon passes behind the speaker (hidden by the body), not across the face.
- [ ] The tunnel shows a clean cutout; if the matte is messy (hair, mic), use `ribbon` for that moment.
- [ ] Words are spelled right and match what is said; captions never overlap a stack.
