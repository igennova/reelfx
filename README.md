# reelfx

**A free video editor that runs on your laptop.** Drop in a talking-head clip, pick a template, and export a finished reel: captions, cutouts, words behind your head, 3D effects, sound effects.

No subscription, no tokens, no upload, no watermark. Everything runs locally on your own computer.
Claude and other AI agents can drive it if you have them, but you don't need them.

> 🚧 **Building in public.** reelfx works today, but it isn't polished yet. I'm improving it every day and adding templates as I go.
> Try it, break it, open an issue, or add your own template: it's built so anyone can.

## Watch the launch video

<p align="center"><a href="https://github.com/igennova/reelfx/raw/main/docs/reelfx-launch.mp4"><img src="docs/showcase/launch-teaser.webp" width="820" alt="reelfx launch video: a kid hits a token limit, the problem gets kicked away, and the templates spin past on a 3D ring"></a><br>
<a href="https://github.com/igennova/reelfx/raw/main/docs/reelfx-launch.mp4"><b>▶ Watch the full launch video (28 s, with sound)</b></a></p>

<sub>Made with reelfx and HyperFrames. Voice: ElevenLabs. Music: "Product Launch" by Viacheslav Starostin (Pixabay).</sub>

## Showcase

Raw podcast clip in, finished vertical edit out. Every clip below was made by reelfx on a laptop, with one command each.

<p align="center"><img src="docs/showcase/before-after.webp" width="720" alt="Before: the raw 16:9 podcast clip. After: the same moment edited with the Hype template"><br><sub><b>Before → After</b> (Hype template)</sub></p>

<table>
<tr>
<td align="center"><img src="docs/showcase/hype.webp" width="240" alt="Hype template"><br><b>Hype</b><br><sub>phrase slams, neon tunnel, glitch cuts</sub></td>
<td align="center"><img src="docs/showcase/keynote.webp" width="240" alt="Keynote template"><br><b>Keynote</b><br><sub>product-film edit, 3D word spiral</sub></td>
<td align="center"><img src="docs/showcase/doodle.webp" width="240" alt="Doodle template"><br><b>Doodle</b><br><sub>marker doodles, moving camera</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/showcase/glass.webp" width="240" alt="Glass template"><br><b>Glass</b><br><sub>frosted glass, shatter transition</sub></td>
<td align="center"><img src="docs/showcase/papercut.webp" width="240" alt="Paper Cut template"><br><b>Paper Cut</b><br><sub>paper collage, scissor cuts</sub></td>
<td align="center"><img src="docs/showcase/grid-mkbhd.webp" width="240" alt="Grid template"><br><b>Grid</b><br><sub>the room swaps to animated grid sets</sub></td>
</tr>
<tr>
<td align="center" colspan="3"><img src="docs/showcase/studio-mkbhd-sets.webp" width="720" alt="Studio template in 16:9"><br><b>Studio</b> (16:9: every template also exports 16:9 and 4:5)<br><sub>giant words behind the head with a camera push, the room swapping to grid sets, clean subtitles, lower thirds</sub></td>
</tr>
</table>

<sub>Showcase clips use short excerpts of public videos (The Joe Rogan Experience, Mark Zuckerberg, Marques Brownlee) to demonstrate the editing styles. All rights to the original footage belong to their owners.</sub>

## Quick start

```bash
git clone https://github.com/igennova/reelfx.git && cd reelfx && ./install.sh
reelfx doctor --fix      # checks everything and tells you the exact fix for anything missing
reelfx app               # opens the editor in your browser
```

Or straight from the terminal:

```bash
reelfx hype my-clip.mp4          # or keynote, doodle, glass, papercut, studio, grid, creator…
```

Full requirements are in [Install](#install-macos-apple-silicon).

## The app (no terminal needed)

```bash
reelfx app
```

This opens a CapCut-style editor in your browser at `http://127.0.0.1:8765`.
1. Drop a video.
2. Analyze the speech. The transcript appears; tap words to make them hero words.
3. Pick a template from the gallery.
4. Choose the format, colour grade, captions and smart SFX/VFX.
5. Export, and download the MP4.

**Templates come in two kinds:**
- **⚡ Fast edits (2D):** Captions & Effects, Creator, Signature, Story. They never cut you out of the background, so they export in a fraction of the time.
- **Pro edits (cutout & 3D):** Hype, Keynote, Doodle, Glass, Paper Cut, Studio, Grid, Scenes, Punchy. They cut you out for words behind your head and 3D scenes, so they take longer.

**Categories:** All · Captions · Cinematic · Viral · Party · Story.

**Effects on any part:** open the **Effects** tab, then drag on the timeline under your video to select a part (or leave it empty for the whole video), and tap an effect. It appears as a coloured bar you can delete.
- **Text styles (18):** bold karaoke, cinema, creator, studio, signature, story, neon, pop pills, boxed, highlight, sudden zoom, bounce, colour box, slide in, typewriter, glitch, gradient, outline
- **Glow** (cuts you out, slower): neon outline, aura, echo trail, focus blur, background colour
- **Overlays:** confetti, light leak, fire, glitch, speed lines, explosion
- **Motion:** punch zoom, shake
- **Look:** black-and-white
- **Title:** your own text

**Sounds and VFX tabs:** browse your own sound and overlay library (every folder you added with `reelfx library add`), listen or watch, then click to add one at the playhead or drag it onto the timeline.

These run on the **Captions & Effects** template: your full video, no cuts unless you switch them on. From the terminal: `reelfx custom clip.mp4 --captions-style neon` or `--edits edits.json`.

Everything runs on your machine. Projects live in `~/.reelfx/projects`, and template preview clips go in `~/.reelfx/previews/<template>.mp4`.

**✨ Edit with Claude** (optional): Claude reads your transcript and the editor brain's plan, then picks the template, hero words, format, grade, trim and hook. It explains each choice before you export. It uses Claude Opus 5.5 with structured output.

To connect it, run `ant auth login` once, or set `ANTHROPIC_API_KEY`, or paste a key in the app (saved only to `~/.reelfx/config.json`). Without Claude, every template still works.

## Templates

**Skills** are finished looks: code for the pieces plus a style guide (`skills/reelfx-<name>/SKILL.md`) that tells Claude where and when to use them. Over MCP, Claude reads it with `skill("papercut")`.

| Skill | What it does | Command |
|---|---|---|
| **Keynote** | Cinematic product-film editing: graded shots with letterbox, grain and anamorphic flares, an opening push-in, big serif words behind the head, the speaker cut out over live motion graphics (grid floor, hologram rings, waves, light, particles), an orange scene where the words turn on a 3D spiral beside the clip, a name lower third, counting numbers, light-leak transitions | `reelfx keynote clip.mp4 --name "Name" --title "Role" [--palette ember\|ion\|mono]` |
| **Hype** | High-energy creator editing: on the strongest lines the spoken words slam onto the speaker's chest in tall red type while the hero word lands in chrome letters behind the head, a neon light ribbon swoops in behind the speaker, the room turns into a neon light tunnel on the biggest line, colour-split glitch cuts, punch-ins with a shake, bold captions with the spoken word lit. Palettes red, violet, acid | `reelfx hype IN.mp4` |
| **Grid** | The Studio type system on a moving set: every other line the room swaps to an animated grid behind the speaker (a dark grid wall with a red glow behind the head, or a perspective grid floor with a red horizon), opened and closed with a circle wipe from the face; big words land behind the head on the grid, clean subtitles, lower thirds, question headings. B-roll is left alone | `reelfx grid clip.mp4 [--words "CGI,PROBLEM"]` |
| **Doodle** | The clip stays full screen with a moving camera (push-ins, punch-in zooms on the face on hero words, whip pans with motion blur, zoom jump-cuts, small shakes) while white marker doodles are drawn around the speaker: a hand-drawn outline traced around the body, crowns, sparkles, lightning, skulls, question marks, arrows, big handwritten words behind or beside the head, handwritten captions with a highlighter swash | `reelfx doodle clip.mp4 [--words "UNSCRIPTED,KILLS"]` |
| **Glass** | Premium frosted glass: the clip in a floating glass pane over its own blurred room with drifting colour light, the speaker cut out in front of a frosted slab, clear glass letters behind the head, frosted caption pills, numbers as glass stat cards that count up, glass icon tiles for what is said (💰 🤖 💡 🧟), a shatter transition (cracks, then flying shards) on topic changes, and a rail hook (a train of moments rushes up a rail, brakes, the clip zooms forward) | `reelfx glass clip.mp4 [--palette aurora\|clear\|gold] [--words "CREATIVE,AI"]` |
| **Paper Cut** | Handmade paper collage: the clip printed on a torn paper card, the speaker as a white-border sticker on kraft paper, scissors that cut the frame along a dotted line on topic changes (the halves fall away), hero words in cut-out ransom letters (behind the head in sticker scenes), captions on torn paper strips with a highlighter, marker underlines, tape labels, 12 fps stop-motion jitter, scissor and paper sounds. B-roll is detected and shown full frame | `reelfx papercut clip.mp4 [--palette kraft\|newsprint\|pastel] [--words "TWO,CREATIVE,AI"]` |

**Creator styles** (2D, no cutout, fast), ported from the author's own reels:

| Look | What it does | Command |
|---|---|---|
| **Signature** | Widescreen picture in a band, tall Anton captions rising in, red words, full-screen red title cards that wipe in on hero words and a white-then-black closing card | `reelfx signature clip.mp4 --words "FAILURE,CLOSER,GOAL"` |
| **Studio** | Premium tech-creator edit: wide geometric type, clean subtitles brightening word by word, giant words behind your head with a camera push, the room swapping to animated grid sets in quiet moments, red-bar lower thirds, question headings, story-sticker card, natural colour, punch-ins | `reelfx studio clip.mp4 --words "MAC,MONITOR" --card "Which monitor for Mac?"` |
| **Scenes** | You're lifted into cinematic sets (local FLUX or your images) that change on hero words behind a glossy ribbon; paper-silhouette scene with serif headline; face-tracking HUD; arc text | `reelfx scenes clip.mp4 --words "SMART,AI"` |
| **Story** | Storytime format: your clip in a floating card on a colour that shifts per chapter, receipts that slap on, typed lowercase captions with a cursor | `reelfx story clip.mp4 --proof dm.png@6` |
| **Creator** | Hook title typed on, heavy outlined Montserrat captions, hero words in white boxes beside you with a flash and punch-in, yellow keywords, emoji pops | `reelfx creator clip.mp4 --words "SMART,CREATIVE"` |

Also in the repo (earlier work, still usable): `reelfx clean` (giant word behind the head + karaoke captions + punch-ins) and `reelfx worldswap` (portal into an AI-generated world).

## 3D effects pack

| Effect | What it does | Command |
|---|---|---|
| **Split World** | A glowing seam tears open behind your head: a warm golden world on one side, a glitchy neon world on the other; on each hero word its world floods the frame. Cinematic text: letterbox, thin wide-tracked titles that blur into focus, film subtitles | `reelfx fx split clip.mp4 --words "FAMILIAR,SURPRISING"` |
| **Chrome Timeline** | A big twisted silver pipe (wound with chrome cables) runs behind you and rolls as you talk (level in wide shots, a diagonal sash behind your head in close-ups); every word stands on it as a chrome milestone, and hero words fly out from behind you and slam in as chrome lettering (halo shockwave, sparks, soft clicks) | `reelfx fx timeline clip.mp4 --words "FAMILIAR,SURPRISING"` |
| **Word Coil** | A glowing 3D spiral made of your own words: each word lands at your collar as you say it, and everything said winds up around you and behind your head (neon rails, sparks, bloom) | `reelfx fx coil clip.mp4` |
| **Warp Tunnel** | Just before your first hero word the room flashes away and you hyper-jump through a tunnel of light; every hero word is another jump (shockwave ring, the tunnel shifts to its colour). Streaks rush past in front of you but never cross your face. Cinematic text | `reelfx fx warp clip.mp4 --words "FAMILIAR,SURPRISING"` |
| **DNA Helix** | Two ribbons of light twist around you over a soft nebula, behind your head and in front of your body (fading away over your face); hero words flare it in their colour and send a surge up the helix. Cinematic text | `reelfx fx helix clip.mp4 --words "FAMILIAR,SURPRISING"` |
| **Skeleton X-ray** | A scanner sweep turns the shot into an X-ray: dark room, glowing negative body, and a radiograph skeleton that follows your real pose (MediaPipe) | `reelfx fx xray clip.mp4 --words "SMART,CREATIVE"` |
| **Invisible** | You dissolve away on a hero word; only a refracting ghost with a glowing outline stays over the empty room (a clean plate rebuilt from the footage), then you come back | `reelfx fx invisible clip.mp4 --words "VANISH,BACK"` |

**Experimental** (older, not yet at the same quality bar):

| Effect | What it does | Command |
|---|---|---|
| **Orbit** | Tilted rings, planets with light trails, and the words you say flying in to circle your head | `reelfx fx orbit clip.mp4` |
| **Hologram Grid** | The room de-rezzes into a neon holodeck (grid floor, horizon, wireframes); you flicker into a hologram with laser scans | `reelfx fx holo clip.mp4` |
| **Comic Panels** | Your own key moments become inked comic panels that burst out from behind you and stack up in 3D | `reelfx fx comic clip.mp4` |
| **Impact Letters** | Heavy 3D chrome letters slam down behind your head on key words: sparks, dust, molten cracks, frame shake | `reelfx fx impact clip.mp4` |

Every effect also does word-by-word captions, silence cuts, a 9:16 reframe for 16:9 clips, and sound effects on the beats.

In Claude Code you just say it:

> clip 7:21 of this YouTube talk where he says "to sell something familiar…" and edit it like crazy with the chrome timeline

> put a glowing spiral of his words around him in ~/Downloads/podcast.mp4

> put a DNA helix around me in ~/Downloads/clip.mp4

> make my podcast clip go into a warp tunnel on "and that's when it hit me"

## Install (macOS, Apple Silicon)

All you need is a laptop. Everything below is free.

Requirements: Python 3.10+, Node 18+ (for `npx`), ffmpeg, whisper.cpp with a model, and optionally mflux for world swap.

```bash
brew install ffmpeg whisper-cpp node
```

```bash
mkdir -p ~/.cache/whisper && curl -L -o ~/.cache/whisper/ggml-large-v3-turbo.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
```

```bash
git clone https://github.com/igennova/reelfx.git && cd reelfx && ./install.sh
reelfx doctor --fix      # checks everything, downloads a Whisper model if you don't have one
```

`install.sh` creates a `.venv` (numpy), links `reelfx` into `~/.local/bin`, and links the skills into `~/.claude/skills/`.
For world swap, install [mflux](https://github.com/filipstrand/mflux) (`pip install mflux` in its own venv). The first run downloads FLUX.1-schnell (4-bit).

Environment (all optional):

| Variable | What it does |
|---|---|
| `REELFX_WHISPER_MODEL` | path to a `ggml-*.bin` model (default: first one found in `~/.cache/reelfx`, `~/.cache/whisper`, `~/models`) |
| `REELFX_FLUX` | path to `mflux-generate` |
| `REELFX_FLUX_MODEL` | FLUX model id (default `mflux-community/flux-1-schnell-mflux-q4`) |
| `REELFX_LOCK` | a command prefix that holds a machine-wide lock around heavy steps (Whisper, background removal, FLUX, render) |
| `REELFX_SFX` | effect sound volume, 0 to 1 (default `0.4`, sits under the voice; `0` mutes SFX) |
| `REELFX_STYLES` | folder for your own styles (default `~/.config/reelfx/styles`) |
| `REELFX_HYPERFRAMES` | HyperFrames CLI version for npx (default `hyperframes@0.9.46`) |

## Edit with Claude or any AI agent (optional)

You don't need any AI subscription to use reelfx: the app and every template work on their own.
If you do use Claude Code, Cursor or another agent, it can drive reelfx like an editor: pick the moment, the template and the hero words, look at the frames, fix them, and render.

reelfx ships an MCP server, so any agent can edit with it: Claude Code, Claude Desktop, Cursor, Windsurf, or anything that speaks MCP.

```bash
reelfx mcp        # stdio server; your agent app starts it for you
```

| App | How to connect |
|---|---|
| Claude Code | inside this repo it's automatic (`.mcp.json`); anywhere else: `claude mcp add reelfx -- /path/to/reelfx/bin/reelfx mcp` |
| Claude Desktop | Settings → Developer → Edit config, add `"reelfx": {"command": "/path/to/reelfx/bin/reelfx", "args": ["mcp"]}` under `mcpServers` |
| Cursor | `.cursor/mcp.json` (project) or `~/.cursor/mcp.json`, same entry as above |

**Tools:**

| Tool | What it does |
|---|---|
| `analyze` | transcript, cuts, hook score, hero words, moments, suggested template, best clips |
| `templates`, `effects` | the catalogues |
| `preview` | builds the edit and returns its frames as an image, so the agent sees its work |
| `get_plan`, `set_plan` | read and fix words, timings, positions |
| `render` | the final MP4, or as a background job polled with `job` |
| `frames` | verify the final video |
| `assets_search`, `assets_fetch` | find or download sounds and overlays |
| `grade_compare` | compare colour grades |

**Prompts (the loops):**
- `edit_video`: analyze, decide, preview, look, fix (up to 3 rounds), render, verify, report.
- `podcast_to_shorts`: finds the best clips of a long video and edits each one.
- `review_edit`: a strict editor checklist on a finished video.

**Resources:** `reelfx://playbook`, `reelfx://templates`, `reelfx://effects`.

In any connected agent, just say *"edit ~/Downloads/clip.mp4 for reels"* or run the `edit_video` prompt.

## Make your own template

reelfx is meant to grow with its users. There are two ways to add a look:

**1. A style (no code).** A style is one JSON file that bundles a template with your settings (format, captions, words, sound level, notes):

```bash
reelfx styles new mine --from cinematic     # -> ~/.config/reelfx/styles/mine.json
reelfx edit clip.mp4 --style mine
```

**2. A new template (code).** Each template is one Python file that writes a [HyperFrames](https://github.com/heygen-com/hyperframes) composition (HTML + GSAP), so if you can build it in a web page, you can make it a video look:
1. Copy a template such as `reelfx/looks/hype.py` to `reelfx/looks/<name>.py`. Its `build(r, ...)` gets the prepared clip (transcript, cutout, head tracking) and returns the times to snapshot.
2. Add a `<name>` command in `reelfx/cli.py`, next to the others.
3. Add it to the app's gallery in `reelfx/app/server.py` (`TEMPLATES`) and give it an icon in `reelfx/app/static/index.html`.
4. Write `skills/reelfx-<name>/SKILL.md`: the style guide that tells an AI agent when and how to use it.
5. Run it on a clip, look at `snapshots/contact-sheet.jpg`, render, and open a pull request with a short clip of the result.

## Contributing

Issues and pull requests are welcome: new templates, bug reports with the clip that broke it (or a description), Windows/Linux fixes, faster rendering.
Please only share footage you have the right to use.

## How it works

```
raw clip ─► Whisper (word timestamps) ─► cut silences / dead air ─► 9:16 reframe on the speaker (16:9 input)
        ─► person cutout (HyperFrames remove-background, aligned frame-by-frame to the cam)
        ─► look builder writes a HyperFrames composition (HTML + GSAP) ─► check ─► snapshots ─► render MP4
```

- 16:9 podcast clips are reframed to 9:16 around the speaker. Multi-camera footage is handled: camera cuts are detected and the crop follows the head inside each shot. Use `--format 16:9` or `--format source` to keep the shape, or `--format 4:5` (1080×1350) for the Instagram feed: full-size in the feed, still a Short on YouTube.
- Every step is cached in `<clip>.reelfx/<look>/`, so re-running after an edit takes seconds.
- Each look writes an editable plan (`build/plan_clean.json`, `build/plan_worldswap.json`) where you, or Claude, can change the giant words, punch-in times, caption spelling, reveal time or portal position, then re-run.
- `--no-render` builds the project and snapshots only (`snapshots/contact-sheet.jpg`); `--draft` renders fast.
- Sounds come from your own library folders (Pixabay, Freesound…, indexed with `reelfx library add`). If a sound is missing, a built-in synthesised one (click, whoosh, pop, punch, riser, boom…) fills in, so a fresh install still works.

## The editor brain

reelfx doesn't just apply effects, it decides like an editor:

```bash
reelfx plan clip.mp4                      # cuts (fillers, retakes), hook score, hero words, moments, SFX/VFX cues, best look, best clips
reelfx edit clip.mp4 --style creator --smart --words "A,B"   # apply: smart cut + every SFX/VFX cue on top of the look
```

- Moments map to sounds and overlays by meaning: money gets cha-ching, "wait, what?" gets a record scratch, AI gets keyboard typing plus a HUD, the big reveal gets a riser and the one cinematic boom, speed gets speed lines, a win gets confetti.
- The rules come from a real editor's library notes: rotate swooshes, at most one boom per video, no SFX on sincere lines.
- The plan is `build/edl.json`, which you or your agent can edit before rendering.
- **Asset library:** `reelfx library add ~/my-sfx` indexes your own SFX/VFX folders (their README tables become searchable meanings).
- `reelfx assets search "glass break"` finds the best match; `reelfx assets fetch "glass break" --kind sfx` downloads a CC0 sound from Freesound (`FREESOUND_API_KEY`) or a Pixabay overlay (`PIXABAY_API_KEY`), with the licence saved next to it.
- Media is never committed to this repo.
- The full editing playbook for agents is [skills/reelfx-editor](skills/reelfx-editor/SKILL.md).

## Colour grading

`reelfx grade clip.mp4` renders the original frame next to every look.
Any command takes `--grade cinematic | clean | warm | moody | film | <HyperFrames preset>`.

How it works:
- It measures the clip (brightness, blown highlights, colour cast), corrects it, then applies the look: teal shadows with warm highlights, skin protected, highlight roll-off.
- When a person cutout exists, it grades the room slightly darker than the subject (a power window), so the speaker pops.
- It finishes with vignette and grain.
- `creator` defaults to `clean`; `keynote` and `hype` to `cinematic`; Studio and the rest stay ungraded unless you pass `--grade`.

## Styles

A style is one JSON file that bundles a whole edit: effect, format, captions, SFX level and notes for the agent.

```bash
reelfx styles                                   # cinematic, chrome, glow, hyperjump, punchy, signature, creator (+ yours)
reelfx edit clip.mp4 --style cinematic --words "FAMILIAR,SURPRISING"
reelfx styles new mine --from cinematic         # -> ~/.config/reelfx/styles/mine.json, edit it, then --style mine
```

| Style | Look | Format |
|---|---|---|
| `cinematic` | Split World, letterbox, film subtitles | 4:5 |
| `chrome` | Chrome Timeline, hero words slam in | 16:9 |
| `glow` | Word Coil | 9:16 |
| `hyperjump` | Warp Tunnel, a jump on every hero word | 9:16 |
| `punchy` | giant word + bold karaoke captions + punch-ins | 9:16 |
| `signature` | the author's motivational style: picture band, Anton captions, red words, full-screen red title cards | 9:16 |
| `studio` | premium tech-creator: wide type, words behind the head, red-bar lower thirds, question headings | 9:16 |
| `creator` | the author's energetic style: hook title, outlined captions, white-box hero words, yellow keywords, emoji | 9:16 |

Using Cursor, Codex or another agent instead of Claude Code? Point it at [AGENTS.md](AGENTS.md).

## Usage

```bash
reelfx clean IN.mp4 -o out.mp4 --theme yellow          # yellow red lime cyan pink orange purple mono fire
reelfx clean podcast.mp4 --start 62 --end 118          # clip a section of a long episode
reelfx worldswap IN.mp4 --prompt "inside a colossal gold vault" --at 4.2
reelfx worldswap IN.mp4 --bg my-photo.jpg              # use your own background instead of FLUX
reelfx prep IN.mp4                                     # transcript + cut + cutout only
```

```bash
reelfx fx helix IN.mp4 -o out.mp4                      # split | timeline | coil | helix | orbit | warp | holo | comic | impact
reelfx fx impact IN.mp4 --words "AI,TAKEOVER"          # choose the words yourself
reelfx fx orbit IN.mp4 --no-render                     # project + snapshots only, then tune build/plan_fx_orbit.json
```

Skills (one per effect): `skills/reelfx-split`, `reelfx-timeline`, `reelfx-coil`, `reelfx-helix`, `reelfx-orbit`, `reelfx-warp`, `reelfx-holo`, `reelfx-comic`, `reelfx-impact`, plus `reelfx-clean` and `reelfx-worldswap`.

## Roadmap

reelfx is being built in public. Next up:
- One-command install, and Windows support.
- Faster previews and renders for the 3D looks.
- More templates, from me and from you (see *Make your own template*).
- **Shatter**: the speaker explodes into 3D shards on a beat and reassembles.
- More 3D effects in the same front/behind system (light trails drawn by your hands, particle aura, depth-of-field dolly).

## Known limits

- The cutout model (`u2net_human_seg`) is a human segmenter: artwork or posters of people right behind you can be picked up as "you". reelfx keeps only the matte connected to the bottom of the frame and mattes 16:9 sources at full width (much cleaner), but a plain background still gives the best result.
- When you lean right into the lens there's no room behind your head, so that beat's giant word moves in front of you automatically.
- **Impact Letters** renders with software WebGL (SwiftShader), because headless Chrome on macOS loses the hardware WebGL context on it. It's slower but identical; reelfx switches automatically.
- Built and tested on an Apple Silicon Mac. Linux should work with CPU background removal; Windows is untested.

## Credits and licences

reelfx is MIT-licensed (see `LICENSE`). It calls these tools as separate programs or loads them at render time. None of them is copied into this repo except the two fonts.

| Dependency | Used for | Licence |
|---|---|---|
| [HyperFrames](https://github.com/heygen-com/hyperframes) CLI (`hyperframes@0.9.46`, run via npx) | HTML→video render, snapshots, checks, `remove-background` | Apache-2.0 |
| U-2-Net `u2net_human_seg` (downloaded by HyperFrames) | person matte | Apache-2.0 |
| [Three.js](https://threejs.org) 0.181 (loaded from jsDelivr in the composition) | 3D effects | MIT |
| [GSAP](https://gsap.com) 3.15 (loaded from jsDelivr in the composition) | animation timeline | GSAP "Standard No Charge" licence: free, including commercial use, but not OSI open source; not bundled here |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) + OpenAI Whisper weights | word-level transcription | MIT / MIT |
| [mflux](https://github.com/filipstrand/mflux) + FLUX.1 [schnell] | world-swap backgrounds | MIT / Apache-2.0 |
| [FFmpeg](https://ffmpeg.org) | cutting, encoding | LGPL/GPL (invoked as an external program) |
| [NumPy](https://numpy.org) | matte alignment, SFX synthesis | BSD-3-Clause |
| Anton, Montserrat, Unbounded, Playfair Display, JetBrains Mono (Google Fonts, bundled in `reelfx/assets/fonts`) | giant words, captions, studio type, serif headlines, HUD | SIL OFL 1.1 (licence files included) |

The look and timing logic was ported from hand-built HyperFrames reels made by the author.
