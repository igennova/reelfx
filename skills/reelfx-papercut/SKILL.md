---
name: reelfx-papercut
description: reelfx "Paper Cut" skill - turn a talking-head clip into a handmade paper-craft collage. The clip is printed on a torn cream paper card on kraft paper, the speaker becomes a cut-out sticker with a thick white border, a pair of scissors cuts the frame along a dotted line at topic changes and the two halves fall away, hero words are spelled in cut-out ransom-note letters (behind the head in sticker scenes), captions are typed on torn paper strips with a highlighter on the spoken word, hand-drawn marker circles/underlines/arrows, masking-tape chapter labels, 12 fps stop-motion jitter, scissor and paper sounds. Use when the user asks for paper cut, paper craft, collage, scrapbook, cut-out, handmade, zine or "scissors transition" editing, or names reelfx papercut.
---

# Paper Cut

You are the editor. The code is the kit (paper, cards, stickers, scissors, letters, strips, marks, sounds); you decide
**where and when** each piece goes so the edit follows what is being said. A good Paper Cut edit feels handmade and
calm, with two or three moments that make people stop scrolling.

```bash
reelfx papercut IN.mp4 --no-render [--words "CREATIVE,TWO"] [--palette kraft|newsprint|pastel] [--format 9:16|4:5|16:9] [--start S --end E]
reelfx papercut IN.mp4 --draft          # fast preview render
reelfx papercut IN.mp4 -o OUT.mp4       # final
```
Over MCP: `preview` / `render` with template `papercut`, `get_plan` / `set_plan` with plan `papercut`.

## The pieces

| Piece | What it is | Use it for |
|---|---|---|
| `card` scene | the clip printed on a torn cream card, slightly tilted, paper shadow | the default; setting up, explaining |
| `sticker` scene | the speaker cut out with a white border, standing on the paper | the punchline / key idea of a section; required for words behind the head |
| `full` scene | the clip full frame between two torn paper bands | a break in rhythm, emotional or visual moments, b-roll |
| `stack` in | the next scene drops on top like a sheet (stop-motion) | most scene changes |
| `cut` in | hard cut | fast lists, staying on the same idea |
| `scissors` in | scissors cut the old scene along a dotted line, halves fall away (~1 s, takes the last second of the previous beat) | **topic changes only**: "but", "here's the thing", a new point. Max 2 per minute, never back to back |
| ransom `words` | the word spelled in cut-out letters, each on its own scrap | the one word that carries each section. `behind` = behind the head (sticker beats only), `top` = over the card's top edge |
| `marks` | marker underline / circle / arrow drawn on | underline a top word; circle something in the frame; arrow to the card |
| `labels` | masking-tape label, top-left | chapter numbers ("No. 02"), a name tag, a one-line kicker |
| captions | torn paper strips, highlighter on the spoken word | on by default; turn off only for music edits |

## Rules

1. **One idea per beat.** A beat is one or two whole sentences (3-6 s). Never cut mid-sentence.
2. **Face first.** Nothing over the eyes or mouth. `top` words sit above the head; `behind` words go behind it.
3. **Hero words: one per beat at most, 1-12 letters.** Pick the word that carries the meaning (a noun or a number), not
   filler ("really", "thing"). Prefer short words: cut-out letters are big.
4. **Scissors are the special effect.** Use them on the 1-2 biggest turns in the story. If everything is a scissors cut,
   nothing is.
5. **Rhythm:** start on `card` (the hook), go to `sticker` for the main point, use `full` sparingly. Don't repeat the same
   scene three times in a row.
6. **Sound stays under the voice.** Snips, paper and stamps are built in; keep `--sfx` at 0.4 unless asked.
7. **Palette:** `kraft` (warm, default), `newsprint` (clean, blue accent, good for tech/business), `pastel` (soft, lifestyle).

## The plan (edit this, not the HTML)

`<work>/build/plan_papercut.json`, times in OUTPUT seconds (after silence cuts):
```json
{
 "palette": "kraft", "captions": true,
 "beats":  [{"t0": 0, "t1": 4.2, "scene": "card", "in": "stack", "tilt": -1.6},
            {"t0": 4.2, "t1": 8.9, "scene": "sticker", "in": "scissors"}],
 "words":  [{"text": "CREATIVE", "t0": 5.1, "t1": 7.0, "place": "behind"}],
 "marks":  [{"type": "underline", "t0": 1.5, "t1": 3.0, "x": 0.25, "y": 0.11, "w": 0.5, "h": 0.02, "rot": -1.5}],
 "labels": [{"text": "No. 01", "t0": 0.15, "t1": 2.6}]
}
```
- `beats` must be contiguous and cover 0 to the end.
- Put a word's `t0` ~0.1 s before it is spoken; keep it up 1.5-2 s.
- Mark coordinates are fractions of the frame (x, y = top-left).
- Fix transcript typos in `build/words_src.json`, then `--replan`.

## Loop

1. `reelfx papercut IN.mp4 --no-render` (or MCP `preview`), then look at `snapshots/` / the contact sheet.
2. Check every frame against the list below. Fix by editing the plan, re-run (cached, seconds).
3. Up to 3 rounds, then `--draft` render, watch it, then the final render.

## Checklist (look at the frames)

- [ ] The face is never covered (letters, marks, labels, strips).
- [ ] Behind-the-head words read: the head covers at most a letter or two.
- [ ] Hero words are spelled right and are words that matter.
- [ ] Scissors cut through the middle of the card/body, not across the eyes, and only on topic changes.
- [ ] Caption strips are inside the frame and don't cover the chin.
- [ ] No two big moments (scissors, ransom word, label) land in the same half-second.
- [ ] The first second has movement (the card stacking in) so the hook lands.
