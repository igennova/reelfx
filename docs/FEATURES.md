# reelfx feature list and build checks

Checked on Apple Silicon macOS at commit `f4ffcd4` with the Motion Editor skill added locally. The app and MCP server returned the same **19 templates**. The seven original test scripts and the [motion planner test](../.github/test-motion.py) all passed locally. The [checks below](#what-passed-locally) describe the coverage.

## What you can do

| Task | Features | Where to start |
|---|---|---|
| Choose a format | Landscape 1920 × 1080 or vertical 1080 × 1920, Fit, Fill, Background blur, automatic person tracking and safe zone guides | Pick a card before importing or click the aspect ratio in the top bar |
| Set the export rate | H.264 MP4 at 24, 30 (default) or 60 fps. AI edits and reference prompts use the selected canvas and safe margins | **Video format** → **Frame rate** |
| Edit a clip | Frame stepping, split, merge, drag to reorder, trim, snapping, ripple delete, undo and redo | **Split** (`S`), **Merge**, **Snap**, `,` and `.` in `reelfx app` |
| Transform video | Crop, scale, rotate, mirror, blur, stabilize, reverse, insert freeze frames and change speed with a constant rate or a linear ramp | **Video tools** |
| Stack video | Place multiple muted videos over the main picture, adjust their timing and size, drag them in Live and change their stacking order | **+ Layer** |
| Place text | Add a timed title, drag opening text and captions in Preview, nudge with arrow keys and export the new layout | **+ Text** and **Position** |
| Refine a template | Drag and drop effects, correct the transcript, preview changes and export an MP4 | `reelfx app` |
| Plan an edit | Score the opening, suggest key words and a look, locate fillers and retakes, propose sound and visual cues | `plan`, then `--smart` on an edit |
| Time motion graphics | Attach graphics to a phrase, a particular repetition or an exact time. Compare two values with animated bars. | [`$reelfx-motion`](../skills/reelfx-motion/SKILL.md) |
| Cut and reframe | Trim, keep or drop ranges, shorten pauses, follow the speaker and separate the person from the background | `prep`, `--start`, `--end`, `--keep`, `--drop` |
| Make shorts | Import a file or supported link, rank segments in longer talks and export each with a chosen or automatic template | `fetch`, `shorts --list`, `shorts` |
| Combine clips | Trim each source, match frame size and audio, join with cuts or crossfades, write a clip timing file | `merge --cuts`, `--crossfade` |
| Cut a story | Arrange clips and photos, add B-roll, adjust crop and zoom, mute pieces, edit words and position captions | App story editor, then `export` |
| Work with subtitles | Local Whisper transcription, SRT/VTT import, SRT export and word-level captions. Language modes include auto, English, Hindi, Hinglish, Tamil and Tanglish | `srt`, `--srt`, `--save-srt`, `--lang` |
| Mix sound | Add music or voiceovers to the timeline, trim and layer tracks, set volume, loop or fade clips, clean speech and manage Phonk music | **+ Audio** in `reelfx app`, `--clean-voice`, `library`, `assets`, `music` |
| Compare colour | Preview cinematic, clean, warm, moody and film grades side by side | `grade`, then `--grade` |
| Review and render | Inspect snapshots, check safe zones, revise the JSON plan and export a draft or full MP4 | `--no-render`, `--draft`, `-o`. Use `--replan` only to regenerate the plan. |
| Direct an edit with AI | Quick selects existing effects. Pro can build reusable effects or a full edit of up to 60 seconds. The app can also study a reference clip | App AI mode with a connected provider |
| Automate edits | 14 MCP tools, 3 prompts and 3 resources cover analysis, preview, plan changes, assets, rendering and frame review | `mcp` · [Agent setup](GUIDE.md#edit-with-claude-or-any-ai-agent-optional) |
| Maintain the editor | Check dependencies, build effect previews from a sample clip and check for updates | `doctor`, `previews`, `update --check` |

Template exports offer 9:16, 4:5 and 16:9. Choose an explicit format when the output shape matters. The CLI also accepts `--format source`, but Float, Story and Clone set a 9:16 output canvas for that option. Merge and story timeline export also support 1:1.

## Templates and effects

Use `reelfx <command> clip.mp4` for a template. The [app catalogue](../reelfx/app/server.py) groups templates by expected speed. A poster appears when a template has no bundled preview video.

| Template | Command | Main treatment | Speed | Preview video |
|---|---|---|---|---|
| Captions & Effects | `custom` | Caption styles and timed effects | Fast | Yes |
| Creator | `creator` | Outlined captions, boxed keywords and emoji | Fast | Yes |
| Float | `float` | Floating glass frame and 3D words | Fast | Yes |
| Phonk | `phonk` | Beat-timed type and slow-motion ending | Fast | No |
| Room | `room` | 3D room with illuminated tiles | Fast | No |
| Signature | `signature` | Red title cards and a widescreen picture band | Fast | Yes |
| Story | `story` | Floating card, screenshots and typed captions | Fast | Yes |
| Doodle | `doodle` | Marker drawings and camera moves | Slower | Yes |
| Gallery | `gallery` | Photos and clips in 3D behind the speaker | Slower | No |
| Glass | `glass` | Frosted panes and shatter transitions | Slower | Yes |
| Grid | `grid` | Animated grid backgrounds | Slower | Yes |
| Halo | `halo` | Camera moves through spatial words, no subtitles | Slower | No |
| Hype | `hype` | Chrome keywords, neon and glitch cuts | Slower | Yes |
| Keynote | `keynote` | Product graphics, lower thirds and counters | Slower | Yes |
| Paper Cut | `papercut` | Torn paper, sticker cutouts and scissors | Slower | Yes |
| Punchy | `clean` | Karaoke captions, punch-ins and large words | Slower | Yes |
| Scenes | `scenes` | Changing sets, silhouette and ribbon effects | Slower | No |
| Spiral | `spiral` | Hologram entrance and glowing spirals | Slower | Yes |
| Studio | `studio` | Behind-the-head words, subtitles and lower thirds | Slower | Yes |

The [CLI](../reelfx/cli.py) also offers `clone` for multiple takes in one shot and `worldswap` for a portal reveal. Neither appears in the app template picker.

| Other controls | Inventory |
|---|---|
| 8 [style presets](../reelfx/presets) for `edit --style` | chrome, cinematic, creator, glow, hyperjump, punchy, signature, studio. Use `styles new` to save a variation. |
| 11 standalone `fx` choices | split, timeline, coil, warp, helix, invisible, xray and four experimental effects (orbit, holo, comic, impact) |
| 18 [caption styles](../reelfx/looks/textfx.py) | The app text picker shows bold, cinema, creator, studio, signature, story, boxed, highlight, pop and bounce. The engine also supports neon, zoom, colorbox, slide, typewriter, glitch, gradient and outline. |
| Openings and transitions | Appear, Invisible and White flash hooks. Particle brush and White blocks transitions. |
| Timed effects | Glitch, flash, confetti, titles, zoom, shake, black and white, overlays and three [reusable effects](../reelfx/made) (cards, laser, orbit) |
| Custom effects | Focus blur, background colour, glow, trails, 3D ribbons and words, plus six shaders (outline, halftone, thermal, silver, paper, galaxy) |

## Build checklist

The launcher runs Python directly. For an existing macOS checkout, use the local launcher so the checks run against the intended copy.

1. Follow the [setup guide](GUIDE.md#install-macos-and-windows) for FFmpeg with subtitle support, ffprobe, Whisper CLI and a model, Node 22+ and npx. The repo uses HyperFrames 0.9.46 by default.
2. Create `.venv` if needed and install the packages used by [install.sh](../install.sh).
3. Check the environment and launch the app.

```sh
test -x .venv/bin/python || python3 -m venv .venv
.venv/bin/python -m pip install numpy anthropic mcp
.venv/bin/python -m pip check
./bin/reelfx doctor
./bin/reelfx app
```

### What passed locally

| Check | Result |
|---|---|
| Python and CLI | Package checks, Python compilation, required doctor checks and help for all 43 registered subcommands passed. Three commands (`reference`, `own`, `pro`) serve internal app jobs. |
| App and MCP | The local app served its HTML and template API. A client connected over stdio, listed the tools, prompts and resources, and read both catalogues. |
| Catalogue | All 19 template names and commands matched the table. FFprobe read 14 bundled template videos. All 18 caption styles generated markup in three aspect ratios. |
| Media input | A download from a local HTTP server matched the original byte for byte. Whisper produced 29 words from a 13.7-second synthetic speech clip. Planning, SRT export and `shorts --list` succeeded. |
| Short selection | Given a separate 94-second synthetic transcript, the [clip picker](../reelfx/clips.py) returned three non-overlapping question-and-answer segments with valid template suggestions. |
| Template render | Float generated three snapshots, a 1920×1080 draft and an SRT file with cleaned speech and smart cues enabled. Audio and video both lasted 4.30 seconds. A rendered frame showed the requested keyword and readable captions. The final SRT cue ran long, as detailed below. |
| Merge | Two 2-second ranges with a 0.3-second crossfade produced 3.7 seconds of both audio and video. |
| Video and text editing | The [timeline test](../.github/test-timeline.py) checks reordered video frames, subtitle order and text placement across cuts. Browser checks covered splitting, trimming, dragging, deleting and undoing edits. MP4 exports retained the repositioned Creator title and custom text. |
| Clip controls | The [video tools test](../.github/test-video-tools.py) checks reversed frames, constant and ramped speeds, a silent freeze, image transforms and muted overlay media. An exported MP4 showed the inset in the chosen position. |
| Video formats | The [format test](../.github/test-formats.py) checks the framing modes, horizontal and vertical crop movement, resolution, frame rates, codec and audio timing after cuts. |
| Timeline audio | The [audio test](../.github/test-audio.py) checks uploads, trim offsets, looping across cuts, fades and volume. A separate MP4 export kept the original sound level and mixed a second signal from 1.0 to 4.5 seconds after a half-second cut. |
| Timeline export | The [export test](../.github/test-export.py) made two 1080×1920 MP4s with B-roll. Both had 6.5 seconds of audio and video. A pixel comparison confirmed captions appeared when enabled. |
| Other tests | The five Python checks for subtitles and voice cleanup, hooks, Pro response validation, transitions and simulated provider errors passed. The [updater test](../.github/test-update.sh) also passed in temporary clones, including app restart. |

The [CI workflow](../.github/workflows/ci.yml) contains the test commands and sample clip recipe. Whisper transcribed “videos” as “video” in the synthetic clip, so review the transcript before publishing. Real-person cutout quality, ranking on a real long video, live AI providers and other operating systems remain untested in this check.

### Optional setup missing on this Mac

| Capability | What it needs |
|---|---|
| Skeleton tracking for `fx xray` | MediaPipe pose environment and landmark model |
| Downloading sound effects | `FREESOUND_API_KEY` |
| Downloading video overlays | `PIXABAY_API_KEY` |
| Generating backgrounds with `worldswap --prompt` or `scenes --prompt` | mflux on Apple Silicon. Both commands also accept supplied images with `--bg`. |

## Suggested next builds

### AI editing and motion graphics

The [Motion Editor skill](../skills/reelfx-motion/SKILL.md) now anchors cues to a specific phrase or time and can generate an animated comparison. It runs through an agent and the existing renderer. These are proposed app improvements, in priority order.

| Priority | Build | How to check it |
|---|---|---|
| 1 | **Keep graphics attached to words.** Let the editor select a transcript phrase, attach a graphic and see its timing on the timeline. Save the occurrence and surrounding words. | Remove a pause before the second mention of a price. The graphic still lands on the second price. Deleting that phrase flags the graphic for review. |
| 2 | **Preview AI changes individually.** Show the proposed cut, the relevant transcript line, a preview frame and the reason for each change. Let the editor keep or reject each change. | Reject one B-roll insert, keep the captions and lock the intro. The next AI revision preserves all three choices. |
| 3 | **Save a brand kit.** Share fonts, colours, logo placement, caption styling and motion speed across templates and generated graphics. | Apply the same kit to Studio and a Custom comparison, then export both in vertical and wide layouts without restyling. |
| 4 | **Check the finished picture.** Sample each graphic at entrance, hold and exit. Combine safe-zone checks with face and subtitle overlap checks, including graphics baked into video layers. | A chart covering a speaker's mouth produces a time-stamped warning and an alternate placement. An out-of-range subtitle or missing effect appears in the same review. |
| 5 | **Add editable explainer graphics.** Start with lower thirds, step diagrams and number counters. Reuse the comparison skill's timing model and keep the on-screen values editable. | Change a label or number and rebuild that visual while keeping the timing, narration and other layers intact. |

### Export and catalogue

1. **Keep subtitles inside the export.** With `float --end 4.3 --save-srt`, the last word ended at 4.30 seconds and the SRT cue ended at 4.45. The [subtitle writer](../reelfx/srt.py) adds reading time without checking the final video duration. Cap the last cue at the export duration and add a test for a word ending on the final frame.
2. **Complete the template gallery.** Bundle preview clips for Gallery, Halo, Phonk, Room and Scenes. Check that all 19 entries in `/api/templates` return a playable preview.
3. **Align the caption menus.** Generate the app picker and CLI help from the same style definitions as MCP, or label intentional subsets. Test that each advertised style can produce a caption.
4. **Expand render coverage.** Add short examples with a real speaker and a long dialogue fixture. Check face framing, safe zones and short selection alongside the synthetic export tests.
