# reelfx

**Free, local, one-sentence video edits for Claude Code.** Drop in a raw clip, say what you want, get a finished MP4.
Everything runs on your machine: no subscription, no upload, no watermark.

Two packs:

| Pack | Look | Command |
|---|---|---|
| **Clean**: for podcast clippers and talking heads | Giant word behind your head, word-by-word karaoke captions, punch-in zooms with a small shake on emphasis words, silence cuts, SFX on the beats, 9 colour themes | `reelfx clean clip.mp4` |
| **Crazy**: VFX nobody else ships | **World swap**: a portal tears open next to your head and you're standing in an AI-generated world (flash, sparks, shake, rim light, grade shift, letterbox) | `reelfx worldswap clip.mp4 --prompt "a neon city rooftop at night"` |

In Claude Code you just say it:

> make ~/Downloads/podcast.mp4 into a reel, red theme

> world swap ~/Downloads/me.mov. On "let's go", put me on a mountain road at sunset

## How it works

```
raw clip ─► Whisper (word timestamps) ─► cut silences / dead air ─► 9:16 reframe on the speaker (16:9 input)
        ─► person cutout (HyperFrames remove-background, aligned frame-by-frame to the cam)
        ─► look builder writes a HyperFrames composition (HTML + GSAP) ─► check ─► snapshots ─► render MP4
```

- 16:9 podcast clips are reframed to 9:16 around the speaker. Use `--format 16:9` or `--format source` to keep the shape.
- Every step is cached in `<clip>.reelfx/<look>/`, so re-running after an edit takes seconds.
- Each look writes an editable plan (`build/plan_clean.json`, `build/plan_worldswap.json`) where you, or Claude, can change the giant words, punch-in times, caption spelling, reveal time or portal position, then re-run.
- `--no-render` builds the project and snapshots only (`snapshots/contact-sheet.jpg`); `--draft` renders fast.
- SFX are synthesised in code (whoosh, punch, pop, riser, boom, shimmer), so there is no third-party audio to license.

## Install (macOS, Apple Silicon)

Requirements: Python 3.10+, Node 18+ (for `npx`), ffmpeg, whisper.cpp with a model, and optionally mflux for world swap.

```bash
brew install ffmpeg whisper-cpp node
```

```bash
mkdir -p ~/.cache/whisper && curl -L -o ~/.cache/whisper/ggml-large-v3-turbo.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
```

```bash
git clone <this repo> reelfx && cd reelfx && ./install.sh
```

`install.sh` creates a `.venv` (numpy), links `reelfx` into `~/.local/bin`, and links the skills into `~/.claude/skills/`.
For world swap, install [mflux](https://github.com/filipstrand/mflux) (`pip install mflux` in its own venv). The first run downloads FLUX.1-schnell (4-bit).

Environment (all optional):

| Variable | What it does |
|---|---|
| `REELFX_WHISPER_MODEL` | path to a `ggml-*.bin` model (default: first one found in `~/.cache/whisper`) |
| `REELFX_FLUX` | path to `mflux-generate` |
| `REELFX_FLUX_MODEL` | FLUX model id (default `mflux-community/flux-1-schnell-mflux-q4`) |
| `REELFX_LOCK` | a command prefix that holds a machine-wide lock around heavy steps (Whisper, background removal, FLUX, render) |
| `REELFX_HYPERFRAMES` | HyperFrames CLI version for npx (default `hyperframes@0.9.46`) |

## Usage

```bash
reelfx clean IN.mp4 -o out.mp4 --theme yellow          # yellow red lime cyan pink orange purple mono fire
reelfx clean podcast.mp4 --start 62 --end 118          # clip a section of a long episode
reelfx worldswap IN.mp4 --prompt "inside a colossal gold vault" --at 4.2
reelfx worldswap IN.mp4 --bg my-photo.jpg              # use your own background instead of FLUX
reelfx prep IN.mp4                                     # transcript + cut + cutout only
```

Skills: [`skills/reelfx-clean`](skills/reelfx-clean/SKILL.md), [`skills/reelfx-worldswap`](skills/reelfx-worldswap/SKILL.md).

## Roadmap: next crazy effects

Ported from hand-built reels, in this order:

- **Devil mode**: glowing eyes tracked from the cutout matte, a blue aura, lightning, a yellow outline rim, night grade.
- **Wand beam**: a beam fired from a tracked hand/object that hits the wall and opens the world swap portal.
- **Laugh explosion**: on a laugh, a shockwave, confetti burst and speed lines with a camera kick.

Also planned: more clean styles (paper/collage, minimal subtitles), B-roll inserts, music bed with ducking, a speaker-tracking reframe (the current one is a fixed crop).

## Known limits

- The cutout model (`u2net_human_seg`) is a human segmenter: artwork or posters of people right behind you can be picked up as "you". reelfx keeps only the matte connected to the bottom of the frame and mattes 16:9 sources at full width (much cleaner), but a plain background still gives the best result.
- When you lean right into the lens there's no room behind your head, so that beat's giant word moves in front of you automatically.
- Built and tested on an Apple Silicon Mac. Linux should work with CPU background removal; Windows is untested.

## Credits and licences

reelfx is MIT-licensed (see `LICENSE`). It calls these tools as separate programs or loads them at render time. None of them is copied into this repo except the two fonts.

| Dependency | Used for | Licence |
|---|---|---|
| [HyperFrames](https://github.com/heygen-com/hyperframes) CLI (`hyperframes@0.9.46`, run via npx) | HTML→video render, snapshots, checks, `remove-background` | Apache-2.0 |
| U-2-Net `u2net_human_seg` (downloaded by HyperFrames) | person matte | Apache-2.0 |
| [GSAP](https://gsap.com) 3.15 (loaded from jsDelivr in the composition) | animation timeline | GSAP "Standard No Charge" licence: free, including commercial use, but not OSI open source; not bundled here |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) + OpenAI Whisper weights | word-level transcription | MIT / MIT |
| [mflux](https://github.com/filipstrand/mflux) + FLUX.1 [schnell] | world-swap backgrounds | MIT / Apache-2.0 |
| [FFmpeg](https://ffmpeg.org) | cutting, encoding | LGPL/GPL (invoked as an external program) |
| [NumPy](https://numpy.org) | matte alignment, SFX synthesis | BSD-3-Clause |
| Anton, Montserrat (Google Fonts, bundled in `reelfx/assets/fonts`) | giant words, captions | SIL OFL 1.1 (licence files included) |

The look and timing logic was ported from hand-built HyperFrames reels made by the author.
