---
name: reelfx-grade
description: Colour grade talking-head footage like a colourist with reelfx - measure the clip, auto-correct exposure, blown highlights and colour cast, apply a look (cinematic warm teal-orange, clean, warm, moody, film or any HyperFrames preset), separate the subject from a darker room with the person cutout, and finish with vignette and grain. Use when the user says color grade, make it look cinematic / professional / clean, fix flat / washed-out / too bright footage, or wants the "premium creator" look.
---

# reelfx grade

```bash
reelfx grade clip.mp4                      # comparison PNG: original + every look on one frame (pick one)
reelfx studio clip.mp4 --grade cinematic   # any look/effect command takes --grade (studio defaults to cinematic, creator to clean)
reelfx edit clip.mp4 --style creator --grade warm
```

**What it does:**
1. **Measure.** ffmpeg signalstats on 8 frames: brightness, highlight level, U/V colour cast, saturation.
2. **Correct.** Exposure moves toward the look's target brightness, blown highlights (white walls, windows) are pulled down, most of the colour cast is removed, and flat phone footage gets a little vibrance.
3. **Look.** Colour wheels, curves and adjustments (table below).
4. **Separate.** With a person cutout (studio and the fx looks), the room is graded ~0.2 stop darker and the subject ~0.1 stop brighter: a power window that makes the speaker pop like under a key light.
5. **Finish.** Vignette and grain on the room layer only.

**Looks:**

| Look | Use |
|---|---|
| `cinematic` | Warm low-key teal-orange: teal shadows, warm highlights, skin protected, highlight roll-off. The premium creator look. |
| `clean` | Bright and neutral, true skin. Tutorials and explainers. |
| `warm` | Golden, cosy daylight. |
| `moody` | Deep contrast, cool shadows, muted. Drama and storytelling. |
| `film` | Lifted blacks, warm highlights, grain. |

Any HyperFrames preset also works, e.g. `--grade skin-soft`, `--grade deep-contrast`, `--grade muted-editorial`.

**Rules:**
- Grade the person and the room together. Never grade only one layer differently except through the built-in separation.
- Don't overcook it. If skin turns orange or the walls look grey, pick a calmer look; don't stack looks.
- Lighting and lens matter more than the grade. A grade can't add real depth of field or a key light. Say so if the footage is very flat.
- Rendered by HyperFrames' grading shader (`data-color-grading` on the cam/cutout videos), so it's deterministic. To hand-tune, edit that JSON payload in `<work>/index.html`: adjust / wheels / curves / details.
