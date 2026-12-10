---
name: reelfx-xray
description: reelfx 3D effect "Skeleton X-ray" for talking-head clips - an airport-scanner sweep turns the shot into an X-ray on the first hero word; the room goes dark, the body becomes a glowing negative and a radiograph skeleton (skull, spine, ribcage, collarbones, arm and hand bones) follows the speaker's real pose; it flickers on later hero words. Use when the user asks for x-ray, skeleton, see-through bones, scanner, or names reelfx xray.
---

# reelfx xray: Skeleton X-ray

```bash
reelfx fx xray INPUT.mp4 -o OUT.mp4 --words "HERO,WORDS" [--format 9:16|4:5|16:9] [--start S --end S]
```

- Needs the optional pose tracker once (`reelfx doctor` shows it): a Python 3.12 venv with mediapipe at `~/.reelfx/pose` and `~/.reelfx/pose_landmarker_lite.task`.
- The first hero word triggers the scan; later heroes make it flicker. Pose is cached in `<work>/build/pose.json`.
- Best when the upper body and arms are in frame. Bones fade out when the tracker isn't sure (hands out of shot).
