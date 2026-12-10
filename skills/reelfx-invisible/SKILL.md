---
name: reelfx-invisible
description: reelfx 3D effect "Invisible" for talking-head clips - on a hero word the speaker dissolves away bottom-to-top and only a refracting ghost with a glowing body outline remains over the empty room (a clean background plate rebuilt from the footage); they reappear on a later hero word. Use when the user asks for invisible, invisibility cloak, disappear, vanish, predator effect, or names reelfx invisible.
---

# reelfx invisible: Invisibility cloak

```bash
reelfx fx invisible INPUT.mp4 -o OUT.mp4 --words "VANISH,BACK" [--format 9:16|4:5|16:9]
```

- Needs a locked-off camera (tripod or phone on a stand). reelfx locks the reframe inside each shot automatically and builds one background plate per shot (`assets/fx/plate*.jpg`).
- Vanish on hero 1, reappear on the next hero at least 2.5 s later.
- Areas the body never uncovers are filled with a smooth blend, so they read as cloak refraction rather than room. The more the speaker moves, the cleaner the plate.
