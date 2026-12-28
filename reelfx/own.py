"""Pro's whole edit: no template. The AI hears and sees the raw clip, proposes three ideas (`ideas`), and builds the one you pick as one page
of its own code (`run`): your clip, you cut out of it, your empty room, 3D, type and sounds. It looks at frames of it and fixes them, up to
ROUNDS times, and the result is a finished MP4. The page is kept in the work folder, so "make the text smaller" changes that edit.

Like maker.py: the code never runs inside the app's page, only in the renderer's browser, without the internet (CSP), after the same check."""
import json, os, re, shutil, subprocess, tempfile
import numpy as np
from . import maker, pictures, project
from .util import FPS, PKG, SELF, log, npx_hf, probe, tool

ROUNDS, LONGEST = 3, 60
THREE = 'https://cdn.jsdelivr.net/npm/three@0.181.2/'
CSP = maker.CSP.replace("script-src 'self'", f"script-src 'self' {THREE}")
KEYS = ('css', 'body', 'js')

# ---------------------------------------------------------------- three ideas

IDEAS = """You are a top short-form video director. A creator gives you a raw talking-head clip and a request. You think of the edit; a motion designer who codes builds it.

First decide what they want. "part": the request names a look or template of the app, or asks for one concrete thing or a small change (balls flying round me, add captions,
a glitch on this word). Then answer {"kind": "part"} and nothing more. "whole": they leave the edit to you (edit this, make it crazy, make it good, surprise me), or describe
how the whole video should feel.

For "whole", give three ideas, the one you would make yourself first, that are truly different from each other: another world, another palette, another kind of type, another way of using the person. Not three
versions of one idea. Take them from what THIS person says, how they say it, and what is in their room. Rules for a good idea:
- It has one clear concept that can be said in a sentence, and every strong line gets a scene of its own that shows what is meant, as a thing, a place or an action, instead of
  only the word in big letters.
- The staging changes: the person large, small, at the side, cut out in another world, in their real room. Whole scenes can do without them while the voice goes on: one real object on a
  plain background, a photo filling the frame, a piece of motion graphics, or only a few words on an empty colour. They come back often enough that it stays their video.
- At least one of the three is made of real photos: one scene for each phrase, each with one real thing or place that stands for it, plain backgrounds, two or three colours, little text.
- One visual language holds it together: two or three colours, one or two typefaces, one kind of light or texture.
- At least one of the three leaves the person's room behind for most of the video. At least one stays in the room and changes it.
- "Crazy" is not one look. A dark room with neon purple and chrome letters is what everybody's AI makes: use it only if this clip really asks for it.
- Fit the feeling: a sincere story is not edited like a hype reel, also when they say crazy.
- It is built from code (drawn and 3D objects, type, light, texture), the person cut out, and photos: the creator's own ones if there are any (named own1, own2 ...), and up to six free ones of
  things and places, which are searched for and, if you like, cut out of their background. No stock video, no logos or brands, no other recognisable people, no numbers or claims they do not say.

Answer with one JSON object:
{"kind": "whole", "ideas": [{"name": "2-3 words", "line": "what it is, for the creator, one plain sentence, at most 18 words",
 "moments": ["three moments people will remember, each at most 12 words, with the words said there"], "colors": ["#101010", "#ffffff", "#ff0000"],
 "pictures": [{"name": "ball", "search": "2-3 plain English words for one common thing or place, never a name of a person or a brand", "cut": true}],
 "plan": "for the designer, at most 230 words, saying where each picture is used: type, colours, light, then beat by beat (name the words said, not seconds: the pauses are cut out later) what the camera does, what is behind and in front of the person, how the words show, the sounds"}]}
"pictures" is empty when an idea needs none. Write name, line and moments simply, for somebody who has never edited."""


def _brief(prompt, words, dur, history=(), ref=None):
    from . import ai_editor
    out = f'<clip>{dur:.1f} s, a person talking to the camera</clip>\n<transcript>\n{words}\n</transcript>\n'
    if ref:
        from . import reference
        out += reference.told(ref) + '\nThis is a video they like. All ideas are in its spirit, only its style, never its footage or words.\n'
    if ai_editor.taste():
        out += '<what_this_creator_likes>\n' + '\n'.join(f'- {x}' for x in ai_editor.taste()) + '\n</what_this_creator_likes>\n'
    if history:
        out += '<earlier_requests>\n' + '\n'.join(f'- {h}' for h in list(history)[-6:]) + '\n</earlier_requests>\n'
    return out + f'<request>\n{(prompt or "").strip() or "Edit this video."}\n</request>'


def said(words):
    return ' '.join(f'[{w["t0"]:.2f}] {w["w"].strip()}' for w in words)[:14000]


def _raw(src, a, z, out):
    """Eight frames of the video on one picture."""
    n = 8; at = [a + (z - a) * (k + .5) / n for k in range(n)]
    args = [x for t in at for x in ('-ss', f'{t:.2f}', '-i', src)]
    fc = ''.join(f'[{k}:v]trim=end_frame=1,setpts=0,scale=300:534:force_original_aspect_ratio=decrease,pad=300:534:-1:-1,setsar=1[v{k}];' for k in range(n))
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', *args, '-filter_complex', fc + ''.join(f'[v{k}]' for k in range(n)) + f'xstack=inputs={n}:layout=' +
                    '|'.join(f'{k % 4 * 300}_{k // 4 * 534}' for k in range(n)) + '[x]', '-map', '[x]', '-frames:v', '1', '-q:v', '4', out], check=True)
    return [round(t - a, 1) for t in at]


def ideas(src, words, a, z, prompt, tmp, not_these=(), history=(), ref=None, own=()):
    """-> {kind: 'part'} or {kind: 'whole', ideas: [{name, line, moments, colors, plan}], tokens}."""
    from . import ai_editor
    at = _raw(src, a, z, tmp)
    text = _brief(prompt, said(words), z - a, history, ref)
    if not_these:
        text += '\n<ideas_they_did_not_want>\n' + '\n'.join(f'- {x}' for x in not_these) + '\n</ideas_they_did_not_want>\nThe answer is "whole": give three new ones.'
    pics = [(f'The clip, at {", ".join(map(str, at))} s:', tmp)]
    if own:                                                # (the pictures you added to the project)
        with tempfile.TemporaryDirectory(prefix='reelfx-own-') as d:
            mine = pictures.yours(own, d)
            if mine:
                pics.append((f'The creator\'s own pictures, {", ".join(x["name"] for x in mine)} from the left:', pictures.sheet([[f'{d}/{x["file"]}' for x in mine]], tmp + '.own.jpg')))
    got, n = ai_editor.ask(IDEAS, text, pics, timeout=240)
    return dict(tidy_ideas(got), tokens=n)


def tidy_ideas(got):
    out = []
    for x in got.get('ideas') or []:
        if isinstance(x, dict) and str(x.get('name') or '').strip() and str(x.get('plan') or '').strip():
            out.append(dict(pictures=pictures.wanted(x.get('pictures')), name=str(x['name']).strip()[:40], line=str(x.get('line') or '').strip()[:200], plan=str(x['plan']).strip()[:4000],
                            moments=[str(m).strip()[:120] for m in x.get('moments') or [] if str(m).strip()][:3] if isinstance(x.get('moments') or [], list) else [],
                            colors=[c for c in x.get('colors') or [] if isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c)][:4] if isinstance(x.get('colors') or [], list) else []))
    return dict(kind='whole', ideas=out[:3]) if out and got.get('kind') != 'part' else dict(kind='part')


# ---------------------------------------------------------------- the parts it builds with

def _box(x, n):
    """The mean of the (2n+1) x (2n+1) pixels round every pixel."""
    for k in (0, 1):
        c = np.cumsum(np.pad(x, [(n + 1, n) if j == k else (0, 0) for j in (0, 1)], mode='edge'), axis=k, dtype=np.float32)
        x = (c[2 * n + 1:] - c[:-2 * n - 1] if k == 0 else c[:, 2 * n + 1:] - c[:, :-2 * n - 1]) / (2 * n + 1)
    return x


def _unstick(A, room, known, W, H):
    """Bits of the wall that came along with the person (a poster behind the hair): what looks just like the empty room, over a whole patch, is not them."""
    h, w = known.shape
    read = lambda pre, src, vf, fmt: subprocess.Popen([tool('ffmpeg'), '-v', 'error', *pre, '-i', src, '-vf', f'fps={FPS},{vf}scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', fmt, '-'], stdout=subprocess.PIPE)
    a, b = read([], f'{A}/cam.mp4', '', 'rgb24'), read(['-c:v', 'libvpx-vp9'], f'{A}/you.webm', 'alphaextract,', 'gray')
    c = subprocess.Popen([tool('ffmpeg'), '-v', 'error', '-y', '-i', f'{A}/cam.mp4', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-', '-filter_complex',
                          f'[1:v]scale={W}:{H}[m];[0:v][m]alphamerge,format=yuva420p[x]', '-map', '[x]', '-an', '-c:v', 'libvpx-vp9', '-crf', '20', '-b:v', '0', '-deadline', 'realtime', '-cpu-used', '6',
                          '-row-mt', '1', '-auto-alt-ref', '0', f'{A}/you.tidy.webm'], stdin=subprocess.PIPE)
    try:
        while True:
            x, m = a.stdout.read(w * h * 3), b.stdout.read(w * h)
            if len(x) < w * h * 3 or len(m) < w * h:
                break
            x, m = np.frombuffer(x, np.uint8).reshape(h, w, 3), np.frombuffer(m, np.uint8).reshape(h, w)
            same = (np.abs(x.astype(np.float32) - room).mean(2) < 16) & known
            patch = _box((_box(same.astype(np.float32), 5) > .75).astype(np.float32), 6)
            c.stdin.write((m * np.clip(1 - patch * 2.5, 0, 1)).astype(np.uint8).tobytes())
    finally:
        c.stdin.close(); a.stdout.close(); b.stdout.close(); a.wait(); b.wait()
    if c.wait() == 0:
        os.replace(f'{A}/you.tidy.webm', f'{A}/you.webm')


def _parts(work, W, H, dur):
    """assets/: you.webm (only the person), room.jpg (the room without them), voice.m4a -> {where: the person at 15 fps, still: does the camera stand still}."""
    from . import hooks
    A, cam = f'{work}/assets', f'{work}/assets/cam.mp4'
    st = os.stat(cam); key = f'2|{st.st_size}|{st.st_mtime_ns}'; f = f'{work}/build/parts.json'
    if os.path.exists(f):
        with open(f) as fh:
            got = json.load(fh)
        if got['key'] == key:
            return got
    log('own: cutting you out')
    part = f'{A}/you.part.webm'
    if not hooks._mac(cam, part):
        npx_hf('remove-background', cam, '-o', part, '--quality', 'balanced', heavy=True)
    os.replace(part, f'{A}/you.webm')
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', cam, '-vn', '-c:a', 'aac', '-b:a', '256k', f'{A}/voice.m4a'], check=True)
    w, h = W // 2, H // 2; rate = min(5, 90 / dur)
    get = lambda pre, src, vf, fmt: np.frombuffer(subprocess.run([tool('ffmpeg'), '-v', 'error', *pre, '-i', src, '-vf', f'fps={rate:.3f},{vf}scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', fmt, '-'],
                                                                 capture_output=True, check=True).stdout, np.uint8)
    v, a = get([], cam, '', 'rgb24').reshape(-1, h, w, 3), get(['-c:v', 'libvpx-vp9'], f'{A}/you.webm', 'alphaextract,', 'gray').reshape(-1, h, w)
    n = min(len(v), len(a)); v = v[:n]
    def empty(margin):                                     # the room, from the moments when the person is not in front of it
        free = np.stack([~hooks._grow(x > 6, margin) for x in a[:n]]); room = np.zeros((h, w, 3), np.float32)
        for y in range(0, h, 60):                          # (in strips: a minute of frames at once is a lot of memory)
            room[y:y + 60] = np.ma.median(np.ma.masked_array(v[:, y:y + 60], np.repeat(~free[:, y:y + 60, :, None], 3, 3)), 0).filled(0)
        return room, free, free.sum(0)
    room, free, seen = empty(20)
    off = np.abs(v.astype(np.int16) - room.astype(np.int16)).mean(3)[free & (seen > 1)]
    still = bool(len(off) and np.percentile(off, 80) < 14)
    m = (seen > 1).astype(np.float32)
    full = np.clip(hooks._fill(room * m[..., None], m), 0, 255).astype(np.uint8)
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-i', '-', '-vf', f'scale={W}:{H}:flags=lanczos', '-q:v', '2', f'{A}/room.jpg'], input=full.tobytes(), check=True)
    if still:
        near, _, often = empty(3)
        _unstick(A, near, often > max(.12 * n, 2), W, H)
    got = dict(key=key, where=maker._where(f'{A}/you.webm', W, H), still=still)
    with open(f, 'w') as fh:
        json.dump(got, fh)
    return got


# ---------------------------------------------------------------- the page

def problem(e):
    """Why this page cannot be used, in words the AI can act on, or None."""
    if len(e.get('js') or '') > 120000:
        return 'js is too long'
    why = maker.problem(dict(back=e.get('body'), css=e.get('css'), js=''))
    if why:
        return why.replace('back uses', 'body uses')
    why = maker.problem(dict(js=(e.get('js') or '')[:60000])) if len(e.get('js') or '') <= 60000 else None
    if not why and len(e.get('js') or '') > 60000:
        m = maker.BAD.search(e['js']); why = f'js uses {m[0]!r}, which is not allowed' if m else None
    return why or ('body does not show the person: use="you" or use="cam" is missing' if not re.search(r'use\s*=\s*["\'](you|cam)["\']', e.get('body') or '') else None)


def html(e, W, H, dur, words, where, tags='', pics=()):
    faces = ''.join(f'@font-face{{font-family:"{n}";src:url("assets/fonts/{f}");font-weight:100 900}}' for n, f in maker.FONTS.items())
    n = [0]
    full = 'position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover'
    files = {x['name']: x['file'] for x in pics}
    def media(m):
        n[0] += 1
        what = m[2]
        if what.startswith('pic:'):
            return m[0] + (f'<img src="assets/pics/{files[what[4:]]}" alt="" style="{full.replace("cover", "inherit")}">' if what[4:] in files else '')
        if what == 'room':
            return m[0] + f'<img src="assets/room.jpg" alt="" style="{full}">'
        return m[0] + (f'<video id="media{n[0]}" class="clip" src="assets/{"cam.mp4" if what == "cam" else "you.webm"}" muted playsinline data-start="0" data-media-start="0" '
                       f'data-duration="{dur:.3f}" data-track-index="{n[0]}" data-layout-allow-occlusion style="{full}"></video>')
    body = re.sub(r'<(\w+)\b[^>]*?\buse\s*=\s*(["\'])(cam|you|room|pic:[a-z][a-z0-9_-]*)\2[^>]*>', lambda m: media((m[0], m[1], m[3])), e.get('body') or '')
    hide = 'window, self, globalThis, parent, top, frames, navigator'
    js = lambda o: json.dumps(o, ensure_ascii=False).replace('</', '<\\/')
    code = e.get('js') or ''
    three = '' if not re.search(r'\bTHREE\b|\bfx\s*\.\s*(font|text)\b', code) else f'''
const THREE = await import("{THREE}+esm"), {{ TTFLoader }} = await import("{THREE}examples/jsm/loaders/TTFLoader.js/+esm"), {{ Font }} = await import("{THREE}examples/jsm/loaders/FontLoader.js/+esm"),
  {{ TextGeometry }} = await import("{THREE}examples/jsm/geometries/TextGeometry.js/+esm"), fonts = {{}};
for (const [n, f] of [["Anton", "Anton-Regular.ttf"], ["Unbounded", "Unbounded.ttf"], ["Montserrat", "Montserrat.ttf"]]) if (n === 'Anton' || code.includes(n)) fonts[n] = new Font(await new TTFLoader().loadAsync("assets/fonts/" + f));
fx.text = (s, o = {{}}) => {{ const g = new TextGeometry(String(s), {{ size: 100, depth: 20, curveSegments: 8, bevelEnabled: true, bevelThickness: 2, bevelSize: 1.5, bevelSegments: 4, ...o, font: fonts[o.font] || fonts.Anton }}); g.center(); return g; }};
lib.THREE = THREE;'''
    return f'''<!doctype html>
<html lang="en" data-resolution="{'portrait' if H > W else 'landscape'}"><head><meta charset="UTF-8"><meta http-equiv="Content-Security-Policy" content="{CSP}">
<script src="{project.GSAP}"></script>
<style>{faces}
*{{box-sizing:border-box}} html,body{{margin:0;background:#000}} #root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;font-family:Montserrat}} [use^=pic]{{object-fit:contain}}
{e.get('css') or ''}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur:.3f}" data-width="{W}" data-height="{H}">
{body}
<audio id="voice" class="clip" src="assets/voice.m4a" data-start="0" data-duration="{dur:.3f}" data-track-index="30" data-volume="1"></audio>
{tags}
</div>
<script type="module">
const tl = gsap.timeline({{paused: true}}), D = {js(dict(W=W, H=H, dur=dur, words=words, where=where))}, each = [], clock = {{t: 0}}, lib = {{}}, code = {js(code)};
let seed = 7;
const bad = (e) => {{ console.error('OWN-ERROR ' + (e && e.message || e)); document.documentElement.dataset.bad = '1'; }};
const fx = {{ W: D.W, H: D.H, dur: D.dur, words: D.words, root: document.getElementById('root'),
  rand: () => {{ seed = (seed * 16807) % 2147483647; return seed / 2147483647; }},
  frame: (f) => {{ each.push(f); }},
  at: (t) => {{ const w = D.where, k = Math.min(Math.max(t, 0) * 15, w.length - 1), i = Math.floor(k), a = w[i], b = w[Math.min(i + 1, w.length - 1)], m = k - i;
    const v = a.map((x, n) => x + (b[n] - x) * m); return {{ x: v[0], top: v[1], neck: v[2], width: v[3], head: {{ x: v[0], y: (v[1] + v[2]) / 2, r: (v[2] - v[1]) / 2 }} }}; }} }};
const paint = () => {{ for (const f of each) try {{ f(clock.t); }} catch (e) {{ bad(e); }} }};
try {{{three}
  await Promise.all({js([f'700 40px "{n}"' for n in maker.FONTS])}.map(f => document.fonts.load(f)));
  new Function('tl', 'fx', 'gsap', 'THREE', '{hide}', '"use strict";' + code)(tl, fx, gsap, lib.THREE);
}} catch (e) {{ bad(e); }}
tl.to(clock, {{t: D.dur, duration: D.dur, ease: 'none', onUpdate: paint}}, 0);
paint();
window.__timelines = window.__timelines || {{}}; window.__timelines.main = tl;
</script></body></html>
'''


def write(work, page, W, H, dur, words, where, lib, pics=()):
    """The page as a project of its own in work/own, next to nothing it does not need."""
    d = f'{work}/own'; os.makedirs(f'{d}/assets/fonts', exist_ok=True); os.makedirs(f'{d}/assets/sfx', exist_ok=True)
    for f in ('cam.mp4', 'you.webm', 'room.jpg', 'voice.m4a'):
        a, b = f'{work}/assets/{f}', f'{d}/assets/{f}'
        if not os.path.exists(b) or os.stat(a).st_mtime_ns != os.stat(b).st_mtime_ns:
            shutil.copy2(a, b)
    for f in maker.FONTS.values():
        if os.path.exists(f'{PKG}/assets/fonts/{f}') and not os.path.exists(f'{d}/assets/fonts/{f}'):
            shutil.copy(f'{PKG}/assets/fonts/{f}', f'{d}/assets/fonts/{f}')
    tags = []
    for i, s in enumerate(page.get('sounds') or []):
        src = lib[s['key']]['path']; name = s['key'] + os.path.splitext(src)[1]
        if not os.path.exists(f'{d}/assets/sfx/{name}'):
            shutil.copy(src, f'{d}/assets/sfx/{name}')
        tags.append(f'<audio id="snd{i}" class="clip" src="assets/sfx/{name}" data-start="{s["t"]:.3f}" data-duration="{min(s["len"], dur - s["t"]):.3f}" data-track-index="{40 + i}" data-volume="{s["vol"]}"></audio>')
    with open(f'{d}/index.html', 'w', encoding='utf-8') as fh:
        fh.write(html(page, W, H, dur, words, where, '\n'.join(tags), pics))
    with open(f'{d}/package.json', 'w') as fh:
        fh.write('{"name": "own", "private": true}')
    return d


def _sounds(got, keys, dur):
    out = []
    for s in got or []:
        try:
            if s['key'] in keys and 0 <= float(s['t']) < dur - 0.1:
                out.append(dict(key=s['key'], t=round(float(s['t']), 3), len=min(max(float(s.get('len') or 1), 0.2), 6), vol=round(min(max(float(s.get('vol') or 0.35), 0.05), 0.7), 2)))
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out, key=lambda s: s['t'])[:40]


def change(page, got):
    """The AI's answer put into the page -> (the new page, what could not be done). A change names the exact old text, so a small wish stays small."""
    new, wrong = dict(page), []
    for k in KEYS:
        if isinstance(got.get(k), str) and got[k].strip():
            new[k] = got[k]
    for c in got.get('changes') or []:
        if not isinstance(c, dict) or not all(isinstance(c.get(k), str) for k in ('old', 'new')) or not c['old']:
            continue
        at = [k for k in KEYS if new.get(k, '').count(c['old']) == 1]
        if len(at) == 1 and sum(new.get(k, '').count(c['old']) for k in KEYS) == 1:
            new[at[0]] = new[at[0]].replace(c['old'], c['new'])
        else:
            wrong.append(f'this old text is not in the page exactly once: {c["old"][:120]!r}')
    return new, wrong


# ---------------------------------------------------------------- write, look, fix

RULES = """You are a world-class short-form video editor and motion designer who edits by writing code. You get one raw talking-head clip and build the WHOLE edit: pacing, camera,
type, light, objects, sounds. There is no template and it must not look like one. Someone scrolling should stop, and feel that a person with taste made this for exactly this clip.

THE PAGE is drawn frame by frame from one paused GSAP timeline. You write three parts:
- "body": the HTML inside the frame (W x H pixels, origin top left). Put the video in with an element that has a use attribute; it is filled with the media at full frame size, in sync:
  <div class="full" use="cam"></div> the clip; use="you" only the person, see-through round them, same size and place as in the clip; use="room" a still of their empty room. It is only guessed and
  blurry where they sat, so it goes behind them or behind something, and is never shown bare.
  use="pic:NAME" one of the pictures in <pictures>, filling its element (set object-fit: contain or cover on that element; make the element the shape of the picture). Any number of these.
  You may use cam, you and room several times (at most five in all), in wrappers that you move, scale, crop, tint, mask or blur. An element with use has nothing else in it.
- "css": your styles. Do not style html, body or #root. No position:fixed, no vw or vh.
- "js": the body of a function (tl, fx, gsap, THREE). tl is the paused timeline of the whole video, time 0 is its start. All movement is on tl or in fx.frame.
  fx.W, fx.H, fx.dur, fx.root; fx.rand() is a repeatable random number 0-1; fx.words is [{w, t0, t1}].
  fx.at(t) says where the person is in the clip at time t, in pixels: {x, top (of the head), neck, width (of the shoulders), head: {x, y, r}}.
  fx.frame(fn) calls fn(t) for every frame: for canvas, particles, three.js and following the person. fn works everything out from t alone: frames come in any order.
  three.js is loaded when your js mentions THREE. fx.text("WORD", {font: "Anton", size: 100, depth: 20}) gives a centred, bevelled geometry for real 3D letters (Anton, Unbounded or
  Montserrat). Make your own <canvas> in the body, a WebGLRenderer with {canvas, antialias: true, alpha: true, preserveDrawingBuffer: true}, setSize(W, H, false), and render it in fx.frame.
  Reflections: a matcap or environment you draw on a canvas. At most two WebGL canvases.
- Fonts: Anton, Montserrat, Unbounded, JetBrains Mono, Playfair Display (italic). Emoji work. Canvas 2D, SVG, CSS 3D, masks, blend modes and filters all work. No files or pictures from the web.
- Refused: network, Math.random, dates, timers, requestAnimationFrame, location, storage, eval, <script>, <video>, <audio>, links, repeat:-1. The check also
  reads your strings: when a spoken word is refused (cookie, worker), take it from fx.words.
- Animate wrappers with x, y, scale, rotation. Never put a CSS transform on an element GSAP also moves. Use tl.fromTo or tl.set for the start state, so that any frame can be drawn on its own.
- "sounds": [{"key": from the sound list, "t": 1.2, "len": 1.0, "vol": 0.35}]. The voice is 1; 0.2-0.5 is normal. Spread them over the whole video, at most about one a second.

TASTE
- Every strong line gets its own scene: show the thing, the place or the action that is meant. A big word alone is a caption, not a scene.
- Whole scenes may be without the person while the voice goes on: one object on a plain colour, a photo, motion graphics, or only a few words with a lot of empty space. Follow the idea in
  how often. They are still seen in the first two seconds and for a good part of the video.
- A picture is a real thing in the scene: it has a shadow or stands on something, it is lit and coloured like the rest, and it moves like what it is (a ball bounces, a door opens).
- Change the staging: the person large, small, at the side, cut out in another world, in the real room, or gone. They must not sit in the same
  place at the same size all through. When the person is moved or scaled, they still look placed: the bottom of the cutout below the frame or behind something. The clip ends at its
  own edges, so arms and shoulders are cut off straight there: when you move the person sideways or make them small, hide that edge (a panel, a mask, an object, a soft fade).
  The cutout can carry bits of the wall round the head; where you see that, mask them away with a shape that follows fx.at(t).
- One visual language: two or three colours, at most two typefaces, one kind of light or texture. Rich, not flat: depth, shading, layers, grain where it fits. Drawn objects are detailed and finished.
- Something changes every 1-2 seconds, from what is said, and cuts land on words. Leave moments where only the person is seen, so that the big ones hit.
- The first half second already has something to look at, and no black or empty frame anywhere.
- The eyes and mouth stay clear while they talk, except for a quick pass. A strong look (black and white, high contrast, a tint) still leaves the face bright and the eyes readable. Nothing is cut off by the frame by accident. Two texts never overlap by accident.
- Words land when they are said (the times are the start of each word). People watch without sound, so what is said can be read all the way through: plain captions are white and calm, and
  a word that is already big in the picture is not in the caption too.
- On 9:16 keep text off the top 11%, the bottom 20% and the right 11% (Instagram's own buttons). Backgrounds fill everything.
- Sounds only where something really moves or lands, quiet under the voice. Never music, a record scratch or a vine boom.
- Never show a number, name, logo, quote or claim that is not in the transcript or the request."""

STEP = """
Answer with one JSON object and nothing else:
{"message": "one or two short plain sentences to the creator, at most 40 words: what you made", "body": "...", "css": "...", "js": "...", "sounds": [...]}"""

LOOK = """The pictures show your page at many moments, in time order, left to right and top to bottom. Look like a strict art director who has to put their name on it. Is it striking? Is
every frame good looking and finished? Does the staging really change, or is it one shot with words round it? Is anything hidden, cropped, overlapping, too small, empty, ugly, badly cut out,
or off the word? Is it what the plan promised? Does it show any claim they never made?
If you would proudly post it: {"ok": true, "message": "..."}. Otherwise {"ok": false, "wrong": "what is wrong, short", "message": "...", "changes": [{"old": "exact text that is in the page once",
"new": "what comes in its place"}], "sounds": [all of them again, if they change]}. Send "body", "css" or "js" complete only when most of it changes. The message is for the creator, who has not seen any earlier version: at most 40 words, plain sentences, no lists. Say what the video is, not what you fixed, and only what is really in it."""

AGAIN = """The page is a finished edit the creator has seen, and the request is what they want different. Change that, and leave the rest as it is. Answer like after a look: {"ok": false,
"message": "what you changed, at most 30 words, plain, no lists; never say something is gone unless you see that in the pictures", "changes": [{"old": "exact text that is in the page once", "new": "..."}], "sounds": [all of them again, if they change]}.
If the request needs photos that are not in <pictures>, answer first with only {"pictures": [{"name": "ball", "search": "2-3 plain English words for one common thing or place", "cut": true}]}: you get them and are
asked again."""


def _look(d, times, out, W, H):
    """Frames of the page on sheets of 15 -> ([(name, jpeg)], what the page complained about)."""
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    r = subprocess.run([tool('npx'), '--yes', maker.HF, 'snapshot', d, '--at', ','.join(f'{t:.2f}' for t in times), '--no-end', '-o', out], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
    fs = sorted(f for f in os.listdir(out) if f.startswith('frame-') and f.endswith('.png'))
    err = '; '.join(dict.fromkeys(m.strip()[:240] for m in re.findall(r'OWN-ERROR (.*)', r.stdout + r.stderr)))[:800]
    if len(fs) < len(times):
        raise RuntimeError('the page could not be drawn: ' + (err or ' '.join((r.stdout + r.stderr).split())[-300:]))
    sheets = []
    for k in range(0, len(times), 15):
        part = list(zip(times, fs))[k:k + 15]
        sheets.append((f'At {", ".join(f"{t:.2f}" for t, _ in part)} s:', maker._sheet([(f'{out}/{f}', None, 0, t) for t, f in part], f'{out}/sheet{k // 15}.jpg', W, H, 5 if H >= W else 3)))
    return sheets, err


def _render_saved(job, words):
    work = job['work']
    log('own: rendering')
    part = f'{work}/build/own.part.mp4'
    project.render(f'{work}/own', part)
    os.replace(part, job['video'])
    if words:
        from . import srt
        srt.save(words, os.path.splitext(job['video'])[0] + '.srt')


def run(job):
    """job: {args (cuts the clip, no look), work, prompt, idea (one of `ideas`) or None to change the edit that is there, history, ref, video, out}.
    Writes {message, tokens, rounds} to job['out'] and the finished video to job['video']."""
    from . import ai_editor, library
    work, spent, saved = job['work'], 0, f'{job["work"]}/own.json'
    before = None
    if not job.get('idea'):
        with open(saved, encoding='utf-8') as fh:
            before = json.load(fh)
    subprocess.run(SELF + job['args'], check=True, env=dict(os.environ, REELFX_LIVE='1'))
    os.environ['REELFX_LIVE'] = '1'
    tl = maker._timeline(work); cam = probe(f'{work}/assets/cam.mp4'); W, H, dur = cam['w'], cam['h'], tl['duration']
    if dur > LONGEST:
        raise RuntimeError(f'A whole edit works for up to {LONGEST} seconds, and this is {dur:.0f}. Trim it, or pick one of its best clips first.')
    parts = _parts(work, W, H, dur)
    words = [dict(w=w['w'].strip(), t0=round(w['t0'], 2), t1=round(w['t1'], 2)) for w in tl.get('words') or []]
    lib = library.by_key()
    if before and job.get('reframe'):
        # Reuse the source code, layer assets and audio cues. The animation gets
        # the new canvas and the positions measured in the reframed footage.
        write(work, before['page'], W, H, dur, words, parts['where'], lib, before.get('pics') or [])
        _render_saved(job, words)
        with open(job['out'], 'w', encoding='utf-8') as fh:
            json.dump(dict(message='Video format updated.', tokens=0, rounds=0, idea=before['idea']['name']), fh)
        return
    listed = maker.sounds(); keys = {x['key'] for x in listed if x['key'] in lib}
    ref = None
    if job.get('ref'):
        from . import reference
        ref = reference.load(job['ref'])
    idea = job.get('idea') or before['idea']
    cuts = [round(s[2], 2) for s in tl.get('segments') or []][1:]
    who = [[round(k / 15, 1), *map(round, parts['where'][k])] for k in range(0, len(parts['where']), max(len(parts['where']) // 20, 1))]
    user = (f'<frame>W {W}, H {H}, {dur:.2f} s</frame>\n' + _brief(job.get('prompt'), said(words), dur, job.get('history') or (), ref) +
            f'\n<cuts>The pauses are cut out already; the picture jumps a little at {cuts} s.</cuts>\n<person>[time, middle x, top of the head, neck, shoulder width] in pixels: {json.dumps(who)}</person>\n'
            + ('' if parts['still'] else '<camera>The camera moves in this clip: use="room" does not line up with it, so do not put the person back into it.</camera>\n')
            + f'<sound_list>\n{json.dumps(listed, ensure_ascii=False)}\n</sound_list>\n<the_idea>\n{idea["name"]}. {idea.get("line", "")}\n{idea["plan"]}\n</the_idea>')
    tmp = f'{work}/build/own'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    n = 8; _raw(f'{work}/assets/cam.mp4', 0, dur, f'{tmp}/raw.jpg')
    raw = [('The raw clip, evenly spread over its length:', f'{tmp}/raw.jpg'), ('use="room":', f'{work}/assets/room.jpg')]
    if ref:
        raw.append(('The reference, only for its style:', f'{job["ref"]}/ref0.jpg'))

    def ask(system, text, pics):
        nonlocal spent
        for k in range(2):
            try:
                got, t = ai_editor.ask(system, text, pics, timeout=1500)
                spent += t
                return got
            except ai_editor.Unreadable:
                if k:
                    raise

    folder = f'{work}/own/assets/pics'; pics = list(before.get('pics') or []) if before else []
    def fetch(wants):
        wants = [x for x in wants if x['name'] not in {p['name'] for p in pics}]
        if wants:
            log('own: finding pictures')
            pics.extend(pictures.find(wants, folder, f'{tmp}/found', ask))
    if not before:
        shutil.rmtree(folder, ignore_errors=True)
    mine = pictures.yours(job.get('pictures') or [], folder)
    pics = [p for p in pics if not re.fullmatch(r'own\d+', p['name'])] + mine
    if not before:
        fetch(pictures.wanted(idea.get('pictures')))
    def have():                                            # what the AI can use, as text and as a sheet
        if not pics:
            return '\n<pictures>none: draw what you need</pictures>', []
        return ('\n<pictures>\n' + '\n'.join(f'use="pic:{p["name"]}" {p["w"]}x{p["h"]}: {p["about"]}' for p in pics) + '\n</pictures>',
                [(f'The pictures, from the left: {", ".join(p["name"] for p in pics)}', pictures.sheet([[f'{folder}/{p["file"]}' for p in pics]], f'{tmp}/pics.jpg'))])

    show = lambda p: '\n<page>\n' + '\n'.join(f'<{k}>\n{p.get(k, "")}\n</{k}>' for k in KEYS) + f'\n<sounds>{json.dumps(p.get("sounds") or [])}</sounds>\n</page>'
    count = min(max(round(dur * 2.6), 15), 45)
    times = [round(0.1 + k * (dur - 0.2) / (count - 1), 2) for k in range(count)]
    if before:
        log('own: writing')
        page = before['page']; write(work, page, W, H, dur, words, parts['where'], lib, pics)
        sheets, _ = _look(f'{work}/own', times, f'{tmp}/r0', W, H)
        text, few = have(); got = ask(RULES + '\n\n' + AGAIN, user + text + show(page), sheets + few)
        more = pictures.wanted(got.get('pictures'))
        if more and not got.get('changes') and not any(got.get(k) for k in KEYS):
            fetch(more); log('own: writing')
            text, few = have(); got = ask(RULES + '\n\n' + AGAIN, user + text + show(page) + '\n(These are all the pictures there are. Make the change now.)', sheets + few)
    else:
        text, few = have(); log('own: writing')
        page = {}; got = ask(RULES + STEP, user + text, raw + few)
    message, good, rounds, wrong = '', None, 0, []
    while True:
        new, wrong = change(page, got)
        if 'sounds' in got:
            new['sounds'] = _sounds(got['sounds'], keys, dur)
        message = str(got.get('message') or message).strip()
        rounds += 1; page = new
        why = problem(page); err, sheets = '', []
        log(f'own: drawing, try {rounds}')
        if not why:
            try:
                write(work, page, W, H, dur, words, parts['where'], lib, pics)
                sheets, err = _look(f'{work}/own', times, f'{tmp}/r{rounds}', W, H)
            except (RuntimeError, OSError, subprocess.SubprocessError) as x:
                why = str(x)[:400]
        if not why and not err:
            good = dict(page)
        notes = [x for x in (why, err and f'it throws an error: {err}', *wrong) if x]
        if rounds > (1 if before else ROUNDS) and good or rounds > ROUNDS + 1:
            break
        log(f'own: checking, try {rounds}')
        got = ask(RULES + '\n\n' + LOOK, user + have()[0] + show(page) + ('\n<errors>\n' + '\n'.join(notes) + '\nThese must be fixed.\n</errors>' if notes else ''), sheets)
        if got.get('ok') and not notes:
            message = str(got.get('message') or message).strip(); break
    message = ' '.join(re.sub(r'(?m)^\s*[-*]\s+|\*\*|`', '', message).split())
    if len(message) > 420:
        message = message[:420].rsplit('. ', 1)[0].rstrip('.') + '.'
    if not good:
        raise RuntimeError('The AI could not get this idea to work. Try again, or pick another idea.')
    write(work, good, W, H, dur, words, parts['where'], lib, pics)
    _render_saved(job, words)
    with open(saved, 'w', encoding='utf-8') as fh:
        json.dump(dict(idea=idea, page=good, pics=pics), fh, ensure_ascii=False)
    with open(job['out'], 'w', encoding='utf-8') as fh:
        json.dump(dict(message=message or 'Your edit is ready.', tokens=spent, rounds=rounds, idea=idea['name'],
                       photos=[dict(title=p['title'], page=p['page']) for p in pics if p.get('page') and f'pic:{p["name"]}' in good['body']]), fh, ensure_ascii=False)
    log(f'own: done in {rounds} tries, {spent} tokens')


def main(f):
    maker.main(f, run)
