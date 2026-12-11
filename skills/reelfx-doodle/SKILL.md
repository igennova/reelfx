---
name: reelfx-doodle
description: reelfx "Doodle" skill - the clip stays full screen with a moving camera (slow push-ins, punch-in zooms on the face on hero words, whip pans with motion blur on topic changes, zoom jump-cuts, small shakes) while white marker doodles are drawn around the speaker as they talk - a hand-drawn outline traced around the body, crowns, sparkles, lightning, hearts, question marks, skulls, light bulbs, dollar signs, arrows - plus big handwritten words behind the head or beside it with an arrow and a yellow underline, and handwritten captions with a highlighter swash on the key word. Use for podcasts, talking heads, commentary, reactions, or when the user asks for doodle, marker, hand-drawn, sketch, "white outline", camera movement, or names reelfx doodle.
---

# Doodle

The clip is never in a box. The camera moves, and a marker draws on top of the footage like a creator annotating their
own video. It works on any talking video and is the most "native" Reels look in the set.

```bash
reelfx doodle IN.mp4 --no-render [--words "UNSCRIPTED,KILLS"] [--format 9:16|4:5|16:9] [--start S --end E]
reelfx doodle IN.mp4 --draft
reelfx doodle IN.mp4 -o OUT.mp4
```
Over MCP: `preview` / `render` with template `doodle`; `get_plan` / `set_plan` with plan `doodle`; `skill("doodle")`.

## The pieces

| Piece | What it is | Use it for |
|---|---|---|
| `push` beat | the camera slowly pushes in on the face across the beat (alternating wide / close framing between beats) | most beats |
| `outline` beat | a white marker line traced around the speaker's body, drawn on, wobbling at 8 fps | the key point of a section; pairs with a word behind the head |
| `wide` beat | no camera move | b-roll |
| `whip` in | the shot whips out sideways with motion blur and the next whips in | **topic changes**, max 2 per minute |
| `zoomcut` in | a jump to a tighter/wider framing | ordinary sentence changes |
| `punches` | a snap zoom onto the face on a hero word, a tiny shake, then ease back | every hero word (they come from the plan's words) |
| `words` | a big handwritten word: `behind` the head (outline beats) or `side` (beside the head, with an arrow pointing at the speaker and a yellow underline) | one word per ~6 s that carries the idea |
| `doodles` | single-stroke marker drawings around the head: crown, halo, sparkles, star, lightning, heart, question, exclaim, dollar, bulb, fire, skull, zzz, arrows, eyes | what is being said: "best" → crown, "crazy" → lightning, "why" → question, "dead / zombie" → skull, "idea" → bulb, "money" → dollar |
| captions | handwritten, word by word; hero words get a yellow highlighter swash | on by default |

## Rules

1. **Never box the clip.** The camera does the work: push-ins on most beats, a snap punch-in on each hero word.
2. **Doodles go around the head, never on the face.** They sit above (crown, halo, bulb, zzz) or beside (sparkles,
   lightning, skulls, question marks) the head. If a frame is too tight, use fewer doodles, not smaller ones.
3. **One doodle moment every ~2.5 s at most**, and only on words that earn it. A doodle that doesn't match the word is worse than none.
4. **Outline beats are special**: the body outline plus a word behind the head, once or twice per minute.
5. **Whips only on real topic changes.** Everything else is a zoom cut.
6. **White ink, yellow accent.** White for everything; yellow for crowns, bulbs, stars, money and the hero-word underline.
7. Sounds stay under the voice: marker scribbles when something is drawn, swooshes on whips (asset library).

## The plan (edit this, not the HTML)

`<work>/build/plan_doodle.json`, times in OUTPUT seconds:
```json
{
 "captions": true,
 "beats":   [{"t0": 0, "t1": 3.3, "cam": "push", "in": "zoomcut"},
             {"t0": 15.7, "t1": 20.6, "cam": "outline", "in": "whip"}],
 "punches": [{"t": 2.4, "t1": 3.6, "zoom": 1.28}],
 "words":   [{"text": "KILLS", "t0": 30.9, "t1": 32.3, "place": "behind"},
             {"text": "CGI", "t0": 9.5, "t1": 11.4, "place": "side"}],
 "doodles": [{"name": "skull", "t0": 18.0, "t1": 19.9}, {"name": "crown", "t0": 4.1, "t1": 6.0}]
}
```
Add doodle words in `reelfx/looks/doodle.py` (`DOODLE_WORDS`) or draw new ones (`DOODLES`: single-stroke paths in a 100×100 box).

## Checklist

- [ ] No doodle, word or arrow covers the eyes or mouth.
- [ ] The outline follows the body (not the frame edges) and is fully drawn.
- [ ] Doodles match the words being said at that moment.
- [ ] Punch-ins land on the face and never show the frame edge.
- [ ] Behind-the-head words fit the frame and read with the head in front.
- [ ] Captions are readable over bright parts of the shot.
