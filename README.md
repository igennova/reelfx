# reelfx

**A free video editor that runs on your laptop.** Drop in a talking-head clip, pick a template, and get a finished reel: captions, cuts, words behind your head, 3D effects, sound effects.

Edit with AI or without it. If you have Claude or another AI agent, it does the whole edit for you. If you don't, the app does it. No subscription, no token limit, no upload, no watermark.

> 🚧 **Building in public.** reelfx works today and gets better every day. Try it, break it, open an issue, or add your own template.
>
> ☕ reelfx is free. If it saves you time, you can [buy me a coffee](https://buymeacoffee.com/igennova).

## Watch the launch video

https://github.com/user-attachments/assets/9f226822-6abb-4426-ab24-d3e97cd168fc

<sub>Made with reelfx and HyperFrames. Voice: ElevenLabs. Music: "Product Launch" by Viacheslav Starostin (Pixabay).</sub>

## Showcase

Raw podcast clip in, finished vertical edit out. Every clip below was made by reelfx on a laptop, with one command each.

<p align="center"><img src="docs/showcase/before-after.webp" width="720" alt="Before: the raw 16:9 podcast clip. After: the same moment edited with the Hype template"><br><sub><b>Before → After</b> (Hype template)</sub></p>

<table>
<tr>
<td align="center"><img src="docs/showcase/float-mkbhd.webp" width="240" alt="Float template"><br><b>Float</b><br><sub>glass frame over a moving gradient, 3D glass words</sub></td>
<td align="center"><img src="docs/showcase/keynote.webp" width="240" alt="Keynote template"><br><b>Keynote</b><br><sub>product-film edit, 3D word spiral</sub></td>
<td align="center"><img src="docs/showcase/doodle.webp" width="240" alt="Doodle template"><br><b>Doodle</b><br><sub>marker doodles, moving camera</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/showcase/glass.webp" width="240" alt="Glass template"><br><b>Glass</b><br><sub>frosted glass, shatter transition</sub></td>
<td align="center"><img src="docs/showcase/papercut.webp" width="240" alt="Paper Cut template"><br><b>Paper Cut</b><br><sub>paper collage, scissor cuts</sub></td>
<td align="center"><img src="docs/showcase/grid-mkbhd.webp" width="240" alt="Grid template"><br><b>Grid</b><br><sub>the room swaps to animated grid sets</sub></td>
</tr>
<tr>
<td align="center" colspan="3"><img src="docs/showcase/studio-mkbhd.webp" width="720" alt="Studio template in 16:9"><br><b>Studio</b> (16:9: every template also exports 16:9 and 4:5)<br><sub>giant words behind the head with a camera push, clean subtitles, lower thirds</sub></td>
</tr>
</table>

<sub>Showcase clips use short excerpts of public videos (The Joe Rogan Experience, Mark Zuckerberg, Marques Brownlee) to demonstrate the editing styles. All rights to the original footage belong to their owners.</sub>

## Install: one command

**macOS**, in Terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/igennova/reelfx/main/install.sh | sh
```

**Windows**, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/igennova/reelfx/main/install.ps1 | iex
```

Then start the editor (on Windows, in a new terminal):

```bash
reelfx app
```

<sub>It installs what's missing (FFmpeg, whisper.cpp, Node; on Windows also Git and Python) with Homebrew or winget, and downloads a Whisper model once (~1.1 GB). When a new version is out, the app shows **Update available**: one click gets it. Windows support is new: tell us what breaks. Details: [install by hand](docs/GUIDE.md#install-macos-and-windows).</sub>

## Three ways to edit

**1. In the app.** `reelfx app` opens the editor in your browser. Two modes, one switch at the top:
- **✦ AI:** type what you want (*"make it hype, AI and MONEY behind my head, confetti at the end"*). The AI fills in the editor; change anything, then export. Use the Claude or ChatGPT plan you already have, or a Claude, OpenAI, Gemini or OpenRouter key.
- **Long video in, short one out:** drop one long video and type *"make it 40 seconds"*. The AI keeps the best lines from anywhere in it and cuts the rest. Every cut is on the timeline, and one click brings a part back.
  - **Quick** picks from reelfx's own effects, in seconds.
  - **Pro, the whole edit:** say *"edit this crazy"* and the AI listens to your clip, shows you three different ideas, and builds the one you pick from nothing: no template, its own scenes, 3D, type and sounds. It looks at every scene and fixes it, and you can ask for changes after. It can use real photos too: yours, free public-domain ones, and Pixabay or Pexels if you paste their free key. For clips up to 60 seconds; it takes 10 to 20 minutes and uses a good part of your plan or key.
  - **Pro, one thing:** it also makes single effects: ask for *"balls flying around me and a laser"* and the AI writes the animation for your video, picks the sounds, looks at the result and fixes it. It takes minutes and uses more of your plan or key. What it makes stays in your effects list, to use again without AI. The code it writes runs apart from the app, with no internet access.
- **Manual:** pick a template on the left, drag effects from the right onto the timeline, and export. No AI needed.
- **Video format** — Choose YouTube / Instagram Video (1920 × 1080) or YouTube Shorts / Instagram Reels (1080 × 1920) before importing. Click the aspect ratio in the top bar to switch during editing. The editor rebuilds the preview while keeping timeline positions and layers. **Other sizes** keeps the existing 4:5 option.
- **Framing and export** — **Fit** keeps the entire picture. **Background blur** fills the bars with a softened copy. **Fill** crops to the canvas, with optional **AI smart crop** to follow people. Toggle **Safe zones** to see where the platform may cover your content. The guides stay out of the MP4. H.264 export defaults to 30 fps and also supports 24 and 60 fps.
- **Cut and move video** — Place the playhead and click **Split** or press **S**. Drag numbered labels to reorder pieces, drag the white edges to trim, or select a label and click **Merge** to join adjacent pieces. Use **+ video** to append another file.
- **Remove a range** — Drag across the filmstrip below the labels. **Cut this out** leaves a striped region you can bring back. **Ripple delete** (`Shift+Delete`) closes the gap immediately. Selecting a numbered clip and clicking **Delete** also closes the gap.
- **Fine cuts** — Press `,` or `.` to step one frame backward or forward. **Snap** aligns blocks and handles with nearby edits. Hold Alt to bypass it. Use **Cmd/Ctrl+Z** to undo and **Cmd/Ctrl+Shift+Z** to redo. History lasts for the current editing session.
- **Video tools** — Select a range, a numbered clip or a video layer. Set speed from 0.25× to 4×, enable **Ramp** to choose an ending speed, or reverse playback. Rotate, flip, resize, crop, blur or stabilize, then apply the changes. **Insert hold** adds a silent freeze frame at the playhead. These operations create a new working video and leave the original intact.
- **Picture-in-picture** — Click **+ Layer** or drop a video on the layer row. Drag the inset in **Live**, use the size slider and click **Front** to change stacking order. Move or trim the purple block on the timeline. Select a layer and press **S** to split it. Video layers play muted. The main video and audio tracks provide the sound.
- **Place text** — Use **+ Text** to add a title at the playhead or over a selection. Drag the title, opening text or a caption in **Preview**. You can also select text on the timeline and click **Position**. Use arrow keys to fine-tune, **All captions** to apply the same shift, or **Reset** to restore the default position. Export keeps the placement.
- **Template library** — Open the library on the right. Hover to preview, search by name, filter by category or star favourites. **Captions** has 41 styles, including 12 from the built-in pack. Apply one to the whole video or select a range first. Import subtitles or analyze speech to see the words.
  - **VFX** has 50 overlays. Click to add one at the playhead or drag it onto the timeline. **My VFX files** opens the video overlays in your registered folders.
  - **Transitions** has 30 animated overlays that cover the cut without changing clip length or audio timing. Click to centre one on the closest clip boundary, or at the playhead in a single clip. A selected range takes priority. Drag to place it anywhere. Select a VFX or transition block to change colour and strength, or drag its edges to change duration.
- **AI Motion** — Select a time range or place the playhead, then click **AI Motion**. Try “When I say launch, show a mint badge reading LIVE and slide a white arrow to the right.” Click **Generate layers**, drag elements in the preview, then **Add to timeline**. Double-click a block to change its colour, text, timing, entrance, exit or start and end positions. **Revise layers** applies a follow-up prompt to the open draft. **Undo AI** restores the previous draft. Each element stays independently movable and trimmable on the timeline.
  - Choose text, badges, counters, bars, panels, circles, rings or arrows, up to 12 layers per graphic. Three presets and manual layers work offline.
  - Generation uses the AI connected in Settings. It receives the prompt, canvas settings, duration and open graphic layers. Spoken phrases are matched locally against the transcript within the chosen range. Analyze speech or import subtitles first for word timing.
- **Music and voiceovers** — Click **+ Audio** at the playhead or drop an MP3, WAV, M4A, AAC, FLAC or OGG file on the timeline. Drag the waveform to move it and its edges to trim it. Select a clip to set its volume (initially 25%), loop it to the end of the selection or video, or fade both ends over half a second. You can layer tracks. Preview and Export mix them with the original sound.
- **Live preview:** what you pick plays live in the Preview tab and updates as you change things; Export is the only render.
- **Hooks:** drag *Appear* onto your video and you burn into your own dark room while your first words land around you in 3D metal. With *Invisible* your voice talks in an empty room before you show up; with *White flash* a white shape of you flashes in the dark. They work in front of any template.
- **Captions your way:** 29 styles (a huge gradient, 3D, chrome or glowing word with small lines round it, curve, neon, handwritten ...), your own colours and size, drag them anywhere on the video, and use different ones in different parts.
- **Subtitles in and out:** save the captions as `.srt` for YouTube or LinkedIn, or drop in your own `.srt` / `.vtt` and every template uses it.
- **Clean voice:** one switch takes fan noise and hiss out of your voice and evens out its loudness.
- **Several clips?** Drop them together, put them in order, press **Join clips**, then edit them as one video.
- **Paste a link, get shorts:** paste a YouTube, podcast or talk link. reelfx downloads it on your computer, finds the best clips (what viewers replayed most, strong first lines, questions with their answer, big reactions) and exports each one as its own 9:16 short, framed on the speaker, with a template that suits it. About 5 shorts from 10 minutes, 12 from an hour. With or without AI. Only use your own videos or videos you have permission to clip.

**2. One command.**

```bash
reelfx hype my-clip.mp4        # or studio, grid, float, keynote, doodle, glass, papercut, creator…
reelfx shorts https://youtu.be/…    # a link or long video -> its best clips, each edited as a short
```

**3. With your AI agent.** In Claude Code, Cursor or any agent that speaks MCP, just say:

> edit ~/Downloads/clip.mp4 for reels

The agent reads the transcript, picks the template and the words, looks at the frames, fixes them and renders. In Claude Code, add reelfx as a plugin (after the install above):

```
/plugin marketplace add igennova/reelfx
/plugin install reelfx@reelfx
```

[Other agents and Claude Desktop](docs/GUIDE.md#edit-with-claude-or-any-ai-agent-optional).

### Match a demo video

Open your footage, choose **Match style**, and add one to three demo files you have permission to use. Choose one for timing, one for caption placement and grade, and one for motion. A single file can supply all three. Select a timeline range before opening the tool to limit the new blocks. Colour grading applies to the whole project.

- **Same seconds** keeps the demo clock. **Fit to my video** scales cut times to the target range and rounds them to output frames. Disable alternate punch-ins to retain existing framing.
- **Review edit** shows the proposed splits, captions, effects and animated layers. **Apply to timeline** adds editable blocks. Undo restores the previous edit. A split alone keeps the same footage, voice and music. The tool does not discard speech to imitate a jump cut.
- The local pass examines up to three minutes per demo. It estimates cuts, dips, directional wipes, caption bands, colours and simple moving shapes. Complex graphics, fonts and hidden keyframes in a flattened video can only be approximated. The original demo files are discarded after local analysis. A report and sample sheet stay in the project. Removing a demo deletes its stored samples.
- Enable **AI animation & style analysis** to send sample sheets, timing, instructions and target transcript to the configured AI. In **AI Motion**, use **AI animation** for movement, **Motion explainer** for diagrams and **From speech** for timed callouts. From speech shares the selected transcript. The [style matching guide](skills/reelfx-style-match/SKILL.md) also covers the command-line planner.

### Motion graphics timed to speech

The [reelfx Motion Editor skill](skills/reelfx-motion/SKILL.md) turns spoken phrases or time ranges into editable cues. It can emphasize words, time a screenshot, or animate a two-bar comparison while keeping an existing template. For example, in Codex with the skill installed, try this request.

> Use $reelfx-motion on my demo. Keep the Studio look, zoom on the first mention of editing time, and compare the old and new times when I say the second number.

## Templates

A template is the whole edit in one go. Effects (transitions where the picture breaks into brush strokes, glitch, flash, confetti, balls that orbit you, glowing cards that turn round you, a laser scan, glitch titles, text styles, overlays, zooms, and shaders that turn you into ink dots, heat colours, silver, a paper cutout, a galaxy or echo lines) go on top, on any part you choose.

| Template | Look | Speed |
|---|---|---|
| **Hype** | phrase slams, neon tunnel, glitch cuts | Pro |
| **Studio** | giant words behind your head, camera push, lower thirds, question headings | Pro |
| **Grid** | the room swaps to animated grid sets behind you | Pro |
| **Keynote** | product-film edit, 3D word spiral, letterbox | Pro |
| **Doodle** | marker doodles drawn around you, moving camera | Pro |
| **Glass** | frosted glass panes, shatter transition | Pro |
| **Paper Cut** | paper collage, scissor cuts, ransom letters | Pro |
| **Float** | your clip in a glass frame floating over a moving gradient, 3D glass words | ⚡ Fast |
| **Halo** | no subtitles: words hang in your room and the camera flies to them, dives through your first line, big words stand behind you | New |
| **Spiral** | your own room stays; you flicker in like a hologram, 3D words land behind your head with a flash, glowing spiral lines wind round a few of them | New |
| **Phonk** | hard fan edit: crushed picture, glowing typed caps, red flash on shouts, a blur that snaps into a slow-motion reaction with the punchline on the beat drop | ⚡ Fast, new |
| **Gallery** | your own pictures, screenshots or clips stand up in 3D behind you, in your real room, and turn past as you talk | New |
| **Room** | the camera pulls out of your video into a dark 3D room: the line types itself in glowing letters, 3D tiles light up as you say them | ⚡ Fast, new |
| **Clone** | you two or three times in the same shot: clones from your other takes glitch in, Studio-style captions, a call-to-action end card | Claude / CLI |
| **Creator** | outlined captions, white-box hero words, emoji | ⚡ Fast |
| **Signature** | Anton captions, red title cards | ⚡ Fast |
| **Story** | floating card, typed captions, receipts | ⚡ Fast |
| **Captions & Effects** | your full video plus the effects you pick | ⚡ Fast |

**⚡ Fast** templates never cut you out of the background, so they export in a fraction of the time. **Pro** ones cut you out for words behind your head and 3D scenes.
Every template exports 9:16, 4:5 and 16:9. All of them, with every option: [the guide](docs/GUIDE.md#templates).

**Trending: Meet me.** The paper-sticker "this is me" reel, made from one photo and a short form. No video and no AI needed: open the app, go to **Trending** and pick **Meet me**, or run `reelfx meet me.json`.

**Trending: Memory wall.** Your clips and photos float round you while the camera slowly moves in, until only you and your words are left. For a year, a trip or a launch. Add one still clip of you and 10 or more clips; no talking and no AI needed. In the app under **Trending**, or `reelfx wall me.mp4 clips/ --word 2026 --line "THANK YOU"`.

### Add a local preset pack

Copy an array of presets from [the built-in packs](reelfx/template_packs) into a JSON file in `~/.reelfx/template-packs/captions/`, `~/.reelfx/template-packs/vfx/` or `~/.reelfx/template-packs/transitions/`. Give every preset a unique lowercase ID. Choose an existing effect from the same category and adjust the colours, font, size or timing. For example, save this as `~/.reelfx/template-packs/vfx/winter.json` and reload the editor.

```json
[{"id":"pink-snow","name":"Pink snow","group":"Winter","effect":"snow","color":"#ffbbcc","alt":"#ffffff","seconds":3}]
```

Keep the pack installed while editing projects that use its IDs. Packs contain data only. The editor lists errors for files that fail validation. Personal preset files stay local. The connected AI editor can choose from the built-in presets.

## Make your own template

Each template is one Python file that writes HTML + GSAP, rendered with [HyperFrames](https://github.com/heygen-com/hyperframes). If you can build it in a web page, you can make it a video look. Or ask your AI agent to write one. [How](docs/GUIDE.md#make-your-own-template).

## Contributing

Issues and pull requests are welcome: new templates, bug reports with the clip that broke it, Windows and Linux fixes, faster renders. Please only share footage you have the right to use.

**Next up:** Linux, faster 3D renders, more templates.

## Support reelfx

reelfx is free and open source. If you want to help it grow, [buy me a coffee ☕](https://buymeacoffee.com/igennova). Starring the repo and sharing a reel you made with it help too.

## More

- [Feature list and build checks](docs/FEATURES.md) covers the app templates, CLI commands, optional dependencies and local test results.
- [The guide](docs/GUIDE.md): the app in detail, every template and 3D effect, AI agents and MCP, the editor brain, colour grading, how it works, known limits.
- [AGENTS.md](AGENTS.md): instructions for AI agents.
- MIT licence. reelfx runs HyperFrames, whisper.cpp, FFmpeg, GSAP and Three.js as separate tools: [credits and licences](docs/GUIDE.md#credits-and-licences).
