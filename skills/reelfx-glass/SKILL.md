---
name: reelfx-glass
description: reelfx "Glass" skill - premium frosted-glass editing for tech, AI, business and podcast clips. The clip floats in a rounded glass pane (rim light, reflection, light sweep) over an enlarged, blurred copy of itself with drifting colour light; the speaker is cut out in front of a frosted glass slab; hero words are clear glass letters behind the head or on a frosted card; captions sit in frosted glass pills that brighten word by word; numbers become glass stat cards that count up; the things being talked about appear as floating glass app-style icon tiles (money, AI, idea, brain, zombie...); topic changes crack and shatter the frame into flying glass shards. Use when the user asks for glass, glassmorphism, frosted, premium, Apple-style, clean tech editing, or names reelfx glass.
---

# Glass

Glass is clean and expensive: the opposite of Paper Cut. Use it for tech, AI, money, business and polished podcasts.
The code is the kit; you decide where each piece goes so it follows what is being said. Restraint is the style:
fewer, bigger moments, lots of air, nothing busy.

```bash
reelfx glass IN.mp4 --no-render [--words "CREATIVE,AI"] [--palette aurora|clear|gold] [--format 9:16|4:5|16:9] [--start S --end E]
reelfx glass IN.mp4 --draft          # fast preview render
reelfx glass IN.mp4 -o OUT.mp4       # final
```
Over MCP: `preview` / `render` with template `glass`; `get_plan` / `set_plan` with plan `glass`; `skill("glass")` is this file.

## The pieces

| Piece | What it is | Use it for |
|---|---|---|
| `rail` hook (first 1.5 s) | a train of moments from the video rushes up a tilted, glowing rail with motion blur, brakes, and the live clip in the middle zooms forward into the glass device | on by default for clips over 6 s: it shows the whole video in one second and makes people stay. `"hook": "none"` turns it off |
| `pane` scene | the clip in a floating rounded glass pane over its own blurred room with drifting colour light; a light sweep crosses it on entry | the default; the hook, explaining |
| `slab` scene | the speaker cut out in front of a frosted glass slab | the key point of a section; required for glass words behind the head |
| `full` scene | the clip full frame | b-roll, emotional moments, a break in rhythm |
| `slide` in | the next scene glides up out of a blur | most scene changes |
| `cut` in | hard cut | quick back-and-forth |
| `shatter` in | cracks spread from an impact point, the frame breaks into shards that fly apart (~0.9 s) | **topic changes and big reveals only**: max 2 per minute, never back to back |
| glass `words` | clear glass letters with a white rim and a moving sheen (`behind`, slab beats), or white letters on a frosted card above the pane (`top`) | the one word that carries each section |
| `stats` | a frosted card whose number counts up, with a small label | every number that matters ("$16 billion", "3x", "90%") |
| `icons` | a floating glass app-style tile with an emoji, bobbing gently | the concrete thing being talked about (money 💰, AI 🤖, idea 💡, brain 🧠, zombie 🧟, video 🎥, world 🌍...) |
| `chips` | a small glass chip top-left with a glowing dot ("● 02") | chapters |
| captions | a frosted glass pill; spoken words brighten with a soft glow | on by default |

## Rules

1. **One idea per beat**, whole sentences (3-6 s). Never cut mid-sentence.
2. **Face first.** Icons and stat cards sit at the side away from the face; glass words go behind the head or above the pane.
3. **One glass word every ~6 s at most**, 4+ letters for behind-the-head words. Pick nouns and numbers, not verbs.
4. **Shatter is the special effect.** Only on the 1-2 biggest turns. Everything else is a soft slide.
5. **Icons show nouns.** Max one every ~3 s, never on top of a glass word or a stat card. Pick the emoji that a
   viewer would draw for that word; skip abstract words.
6. **Numbers always get a stat card** when they carry the point ("16 billion"); write the label as 1-3 words.
7. **Palette:** `aurora` (purple/pink/teal light, default), `clear` (cool blue, very clean, business), `gold` (warm, money/luxury).
8. **Sound stays under the voice:** glass break on shatters, swooshes on slides, soft clicks on chips and icons,
   a split-flap on stat cards, coins for money. All from the asset library.

## The plan (edit this, not the HTML)

`<work>/build/plan_glass.json`, times in OUTPUT seconds:
```json
{
 "palette": "aurora", "captions": true, "hook": "rail",
 "beats":  [{"t0": 0, "t1": 3.9, "scene": "pane", "in": "slide"},
            {"t0": 3.9, "t1": 6.3, "scene": "full", "in": "shatter"}],
 "words":  [{"text": "CREATIVE", "t0": 8.7, "t1": 10.6, "place": "behind"}],
 "stats":  [{"text": "$16B", "label": "from scam ads", "t0": 4.1, "t1": 6.7, "side": "R"}],
 "icons":  [{"emoji": "🤖", "t0": 12.0, "t1": 14.2, "side": "L"}],
 "chips":  [{"text": "02", "t0": 4.7, "t1": 7.1}]
}
```
- `beats` must be contiguous and cover 0 to the end.
- `side` is where the card or tile sits: L / R (pick the side away from the speaker's face).
- A stat's `text` counts up when it is a number with an optional prefix/suffix ("$16B", "90%", "3x").

## Loop

1. `reelfx glass IN.mp4 --no-render` (or MCP `preview`), look at the frames.
2. Check them against the list below; fix the plan; re-run (cached, seconds).
3. Up to 3 rounds, then `--draft`, watch it, then the final render.

## Checklist

- [ ] Face never covered (icons, stats, words, chips, pills).
- [ ] Glass words read: on a busy room the slab behind them is visible; behind-the-head words show most letters.
- [ ] Icons match the words being said at that moment.
- [ ] Shatters only on real turns; the cracks start near the middle of the frame.
- [ ] Captions sit below the pane and inside the frame.
- [ ] The first second already moves (the rail hook, or the pane sliding in with the light sweep).
- [ ] The rail stops dead centre and the hero clip lands exactly in the screen (no jump when the bezel fades in).
