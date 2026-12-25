"""BURSTS: the picture breaks apart and the next shot is behind it. On any template, drawn by code.

  brush    the picture turns into brush strokes that fly off: first the room, then you, so the eye stays on your face
  blocks   white boxes flash over a grid, and every box opens on the next shot

{"type": "brush", "t0": 2.0, "t1": 4.5, "look": "dark"}: at t0 the edit breaks into a closer shot of you (dark | close | mono), and at t1 it breaks back again. Where two clips
meet near t0, it breaks from the one into the other instead, once.

What breaks is a picture of the finished edit (captions, titles and all), taken from the page itself, so it fits every template. It
becomes a short see-through clip (assets/burst_*.webm) over the page. A burst that did not change is never made twice."""
import hashlib, json, os, subprocess, sys, tempfile
import numpy as np
from .util import log, npx_hf, probe, tool

FPS, VERSION = 30, 1
NAMES = {'brush': 'Particle brush', 'blocks': 'White blocks'}
LONG = {'brush': 0.8, 'blocks': 0.6}                    # seconds one burst takes
MOVES = 0.44                                            # that long the picture that breaks keeps moving; after it, it is all strokes
NEAR = 1.32                                             # how much closer the shot behind it is
SHORTEST = 1.5                                          # a closer shot shorter than this is only a flicker
LOOK = {'dark': 'brightness(.55) contrast(1.12) saturate(1.1) hue-rotate(-6deg)', 'close': None, 'mono': 'grayscale(1) contrast(1.2) brightness(.9)'}   # the shot behind; first = default
MARK, TL_MARK = '<!-- data-reelfx-burst -->', '/* reelfx-burst */'
VIDEOS = ('cam.mp4', 'cutout.webm', 'phonk.mp4')        # you, in every template

smooth = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def _noise(rng, rows, cols, H, W):
    """Soft random hills, about 0 to 1."""
    g = rng.random((rows + 2, cols + 2), dtype=np.float32)
    y, x = np.linspace(0, rows, H, dtype=np.float32), np.linspace(0, cols, W, dtype=np.float32)
    yi, xi = y.astype(int), x.astype(int)
    fy, fx = smooth(y - yi)[:, None], smooth(x - xi)[None]
    return (g[yi][:, xi] * (1 - fy) + g[yi + 1][:, xi] * fy) * (1 - fx) + (g[yi][:, xi + 1] * (1 - fy) + g[yi + 1][:, xi + 1] * fy) * fx


def when(mask, rng):
    """When every spot lets go (seconds): the room in torn patches first, then the person. mask: 0..1; only what is surely you waits, or a rim of wall stays round you."""
    H, W = mask.shape
    k = max(H, W) / 960
    cells = lambda px: (max(round(H / (px * k)), 2), max(round(W / (px * k)), 2))
    n = 0.50 * _noise(rng, *cells(210), H, W) + 0.27 * _noise(rng, *cells(60), H, W) + 0.15 * _noise(rng, *cells(16), H, W) + 0.08 * rng.random((H, W), dtype=np.float32)
    n = smooth((n - 0.24) / 0.52)
    return np.where(mask > 0.8, 0.24 + 0.22 * n, 0.01 + 0.25 * n).astype(np.float32)


class Brush:
    """Strokes at half size, the part that still stands at full size."""

    def __init__(s, W, H, mask, seed=5):
        s.W, s.H = W, H
        s.w, s.h = W // 2, H // 2
        rng = np.random.default_rng(seed)
        small = mask[::2, ::2][:s.h, :s.w]
        s.let = when(small, rng)
        n = int(s.w * s.h * 0.13)
        s.y, s.x = rng.integers(0, s.h, n), rng.integers(0, s.w, n)
        s.t0 = s.let[s.y, s.x]
        on = small > 0.5
        cx, cy = (float(np.where(on)[1].mean()), float(np.where(on)[0].mean())) if on.mean() > 0.02 else (s.w / 2, s.h / 2)
        size = max(s.w, s.h)
        # outwards, bent by wind that differs from place to place: neighbours fly together, so they read as one brush
        wind = _noise(rng, 7, 5, s.h, s.w)[s.y, s.x] - 0.5
        ang = np.arctan2(s.y - cy, s.x - cx) + wind * 2.4 + rng.normal(0, 0.07, n)
        far = size * (0.16 + 0.44 * rng.random(n) ** 1.8)
        s.vx, s.vy = (np.cos(ang) * far).astype(np.float32), (np.sin(ang) * far - size * 0.02).astype(np.float32)
        s.bend = ((_noise(rng, 5, 5, s.h, s.w)[s.y, s.x] - 0.5) * 1.5).astype(np.float32)
        s.life = (0.24 + 0.20 * rng.random(n)).astype(np.float32)
        s.gain = (0.55 + 0.6 * rng.random(n)).astype(np.float32)

    def __call__(s, pic, t):
        """pic: H x W x 3 floats, the shot that breaks -> (colour, alpha 0..1) at t seconds into the burst."""
        gone = np.repeat(np.repeat(smooth((t - s.let) / 0.028), 2, 0), 2, 1)
        stand = np.zeros((s.H, s.W), np.float32); stand[:gone.shape[0], :gone.shape[1]] = 1 - gone
        k = np.where((t > s.t0) & (t < s.t0 + s.life))[0]
        if not len(k):
            return pic, stand
        u = (t - s.t0[k]) / s.life[k]
        col = pic[::2, ::2][s.y[k], s.x[k]]
        fade = s.gain[k] * (1 - smooth((u - 0.35) / 0.65))
        go = lambda q: 1 - (1 - np.clip(q, 0, 1)) ** 2.2                    # off fast, then slowing down
        size = s.w * s.h
        acc, wt = [np.zeros(size, np.float64) for _ in range(3)], np.zeros(size, np.float64)
        steps = 30
        for j in range(steps):                                             # the stroke: where it was a moment ago, up to now
            q = go(u - 0.34 * j / steps)
            a = s.bend[k] * q
            x = s.x[k] + (s.vx[k] * np.cos(a) - s.vy[k] * np.sin(a)) * q
            y = s.y[k] + (s.vx[k] * np.sin(a) + s.vy[k] * np.cos(a)) * q
            xi, yi = np.rint(x).astype(int), np.rint(y).astype(int)
            ok = (xi >= 0) & (yi >= 0) & (xi < s.w) & (yi < s.h)
            at, w = (yi * s.w + xi)[ok], (fade * (1 - 0.8 * j / steps))[ok]
            wt += np.bincount(at, w, size)
            for c in range(3):
                acc[c] += np.bincount(at, w * col[ok, c], size)
        def soft(z):                                                       # a hair is three dots wide, not one
            z = z.reshape(s.h, s.w).astype(np.float32); o = z.copy()
            o[1:] += z[:-1] * 0.5; o[:-1] += z[1:] * 0.5; y = o.copy()
            y[:, 1:] += o[:, :-1] * 0.5; y[:, :-1] += o[:, 1:] * 0.5
            return y / 2
        wt = soft(wt)
        ink = np.stack([soft(c) for c in acc], -1) / np.maximum(wt, 1e-6)[..., None]
        up = lambda z: np.repeat(np.repeat(z, 2, 0), 2, 1)
        thick = 1 - np.exp(-1.1 * up(wt))
        full = np.zeros((s.H, s.W), np.float32); full[:thick.shape[0], :thick.shape[1]] = thick
        inks = np.zeros((s.H, s.W, 3), np.float32); inks[:thick.shape[0], :thick.shape[1]] = up(ink)
        # strokes over what still stands
        alpha = full + stand * (1 - full)
        rgb = (inks * full[..., None] + pic * (stand * (1 - full))[..., None]) / np.maximum(alpha, 1e-6)[..., None]
        return rgb, alpha


class Blocks:
    """Three by three: a box goes white, then it is open. The middle first, so you change before the room does."""

    def __init__(s, W, H, mask, seed=5):
        s.W, s.H = W, H
        ys, xs = np.linspace(0, H, 4).astype(int), np.linspace(0, W, 4).astype(int)
        order = [4, 7, 1, 0, 8, 2, 6, 3, 5]
        s.boxes = [(ys[b // 3], ys[b // 3 + 1], xs[b % 3], xs[b % 3 + 1], 0.02 + n * 0.042) for n, b in enumerate(order)]

    def __call__(s, pic, t):
        rgb, alpha = pic.copy(), np.ones((s.H, s.W), np.float32)
        for y0, y1, x0, x1, at in s.boxes:
            if t < at:
                continue
            rgb[y0:y1, x0:x1] = 255
            if t >= at + 0.066:                              # open: the light left behind shrinks away in the middle of the box
                u = (t - at - 0.066) / 0.15
                if u >= 1:
                    alpha[y0:y1, x0:x1] = 0; continue
                yy, xx = np.mgrid[-1:1:(y1 - y0) * 1j, -1:1:(x1 - x0) * 1j]
                alpha[y0:y1, x0:x1] = np.exp(-(yy ** 2 * 5 + xx ** 2 * 2.4) * (1 + 2 * u)) * (1 - u) * 0.75
        return rgb, alpha


LOOKS = {'brush': Brush, 'blocks': Blocks}


def _read(f, W, H, fmt, vf=''):
    raw = subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', f, '-frames:v', '1', '-vf', f'{vf}scale={W}:{H}:flags=bicubic', '-f', 'rawvideo', '-pix_fmt', fmt, '-'], capture_output=True).stdout
    n = 3 if fmt == 'rgb24' else 1
    if len(raw) < W * H * n:
        raise RuntimeError(f'no picture in {os.path.basename(f)}')
    a = np.frombuffer(raw, np.uint8)[:W * H * n].astype(np.float32)
    return a.reshape(H, W, 3) if n == 3 else a.reshape(H, W) / 255


def person(pic, W, H, work=None, t=0):
    """Where you are in a picture of the edit -> 0..1. The Mac's own finder; elsewhere your cutout if the template has one; else a guess: the middle, below."""
    if sys.platform == 'darwin' and os.environ.get('REELFX_NO_VISION') != '1':
        with tempfile.TemporaryDirectory(prefix='reelfx-burst-') as tmp:
            os.makedirs(f'{tmp}/in'); os.makedirs(f'{tmp}/out')
            try:
                subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', pic, '-q:v', '3', f'{tmp}/in/a.jpg'], check=True)
                subprocess.run(['osascript', '-l', 'JavaScript', f'{os.path.dirname(os.path.abspath(__file__))}/fx/person.js', f'{tmp}/in', f'{tmp}/out'], check=True, capture_output=True, timeout=60)
                return _read(f'{tmp}/out/a.png', W, H, 'gray')
            except (OSError, RuntimeError, subprocess.SubprocessError):
                pass
    cut = f'{work}/assets/cutout.webm'
    if work and os.path.exists(cut):
        i = probe(cut)
        s = max(W / i['w'], H / i['h'])
        raw = subprocess.run([tool('ffmpeg'), '-v', 'error', '-c:v', 'libvpx-vp9', '-ss', f'{t:.3f}', '-i', cut, '-frames:v', '1', '-vf', f'alphaextract,scale={round(i["w"] * s) + 1}:{round(i["h"] * s) + 1},crop={W}:{H}',
                              '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
        if len(raw) >= W * H:
            return np.frombuffer(raw, np.uint8)[:W * H].reshape(H, W).astype(np.float32) / 255
    yy, xx = np.mgrid[0:1:H * 1j, -1:1:W * 1j].astype(np.float32)
    return (np.hypot(xx / 0.62, np.minimum(yy - 0.58, 0) / 0.36) < 1).astype(np.float32)


def paint(kind, pics, mask, W, H, out):
    """pics: pictures of the shot that breaks, FPS a second (the last one stays) -> a see-through clip."""
    look, n = LOOKS[kind](W, H, mask), round(LONG[kind] * FPS)
    part = out + '.part.webm'
    enc = subprocess.Popen([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-crf', '20', '-b:v', '0',
                            '-deadline', 'realtime', '-cpu-used', '6', '-row-mt', '1', '-g', '6', '-auto-alt-ref', '0', part], stdin=subprocess.PIPE)
    buf = np.zeros((H, W, 4), np.uint8)
    try:
        for i in range(n):
            rgb, a = look(pics[min(i, len(pics) - 1)], i / FPS)
            buf[..., :3] = np.clip(rgb, 0, 255); buf[..., 3] = np.clip(a * 255, 0, 255)
            enc.stdin.write(buf.tobytes())
    finally:
        enc.stdin.close(); enc.wait()
    if enc.returncode:
        raise RuntimeError('the transition could not be drawn')
    os.replace(part, out)


# ---------------------------------------------------------------- on the page
def join(cam, t, reach=0.35):
    """The moment near t where one clip ends and another begins (not a cut inside one shot), or None."""
    a, w, h = max(t - reach - 0.2, 0), 32, 56
    raw = subprocess.run([tool('ffmpeg'), '-v', 'error', '-ss', f'{a:.3f}', '-i', cam, '-t', f'{2 * reach + 0.4:.3f}', '-vf', f'fps={FPS},scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8)[:len(raw) // (w * h * 3) * (w * h * 3)].reshape(-1, h, w, 3).astype(np.float32)
    if len(f) < 4:
        return None
    d = np.abs(np.diff(f, axis=0)).mean((1, 2, 3))
    k = int(d.argmax()); at = round(a * FPS + k + 1) / FPS
    return at if d[k] > 26 and d[k] > 5 * np.median(d) + 1 and abs(at - t) <= reach else None


def plan(segs, dur, cam=None):
    """Segments (seconds of the edit) -> what happens: {type, look, a, z, join}. z is None when it breaks only once."""
    out, free = [], 0.0
    for s in sorted((s for s in segs if s['type'] in NAMES), key=lambda s: s['t0']):
        long = LONG[s['type']]
        a = max(s['t0'], 0.1)
        at = join(cam, a) if cam and os.path.exists(cam) else None
        if at:
            a = at
        if a < free or a > dur - 0.3:                    # one at a time
            continue
        z = None if at else max(s['t1'], a + SHORTEST)
        if z and z > dur - long:                         # no room to come back: it ends on the closer shot
            z = None
        out.append(dict(type=s['type'], look=s.get('look') if s.get('look') in LOOK else 'dark', a=round(a, 3), z=z and round(z, 3), join=bool(at)))
        free = (z or (a if at else dur)) + long
    return out


def css(bursts):
    """The closer shot: the footage itself comes nearer, captions and titles stay where they are.
    !important: GSAP writes scale:none on whatever it moves, and a graded clip has filter:none."""
    if all(b['join'] for b in bursts):
        return ''
    pick = lambda look: ', '.join(f'#root[data-near="{look}"] video[src="assets/{v}"]' for v in VIDEOS)
    return ''.join(f'      {pick(k)} {{ scale:{NEAR} !important; translate:0 {(NEAR - 1) * 14:.1f}% !important;{f" filter:{f} !important;" if f else ""} }}\n' for k, f in LOOK.items() if any(b['look'] == k and not b['join'] for b in bursts))


def near(bursts, late=0.0):
    """Timeline lines that put the closer shot in and take it out again. late: that much later, for the pictures of what breaks."""
    js = []
    for b in bursts:
        if not b['join']:
            js.append(f'tl.set("#root", {{attr:{{"data-near":"{b["look"]}"}}}}, {b["a"] + late:.3f});')
            if b['z']:
                js.append(f'tl.set("#root", {{attr:{{"data-near":"off"}}}}, {b["z"] + late:.3f});')
    return (['tl.set("#root", {attr:{"data-near":"off"}}, 0);'] if js else []) + js


def sounds(bursts, snd):
    return [(max(t - 0.06, 0), snd['whoosh'], 0.8, 0.45) for b in bursts for t in (b['a'], b['z']) if t]


def _pictures(work, times, d):
    from . import project
    npx_hf('snapshot', work, '--at', ','.join(f'{t:.3f}' for t in times), '--no-end', '-o', d, *(['--no-browser-gpu'] if project.software_gl(work) else []), heavy=True, stdout=subprocess.DEVNULL)
    got = sorted(f for f in os.listdir(d) if f.startswith('frame-') and f.endswith('.png'))
    if len(got) != len(times):
        raise RuntimeError('could not take pictures of the edit')
    return [f'{d}/{f}' for f in got]


def put(work, bursts, W, H):
    """Draw the bursts and put them on the finished page (the last thing that happens to it)."""
    page_f = f'{work}/index.html'
    with open(page_f, encoding='utf-8') as fh:
        page = fh.read()
    write = lambda s: open(page_f, 'w', encoding='utf-8').write(s)
    page = page.replace('    </style>', css(bursts) + '    </style>', 1)
    line = lambda js: ''.join('\n      ' + j for j in js)
    parts = []                                            # (kind, when, the times of its pictures)
    for b in bursts:
        for t in (b['a'], b['z']):
            if t:
                ts = [t - 1 / FPS] if b['join'] else [t + k / FPS for k in range(round(MOVES * FPS) + 1)]
                parts.append((b['type'], t, [round(x, 3) for x in ts]))
    st = os.stat(f'{work}/assets/cam.mp4')
    pose = page.replace(TL_MARK, line(near(bursts, MOVES + 0.05)) + TL_MARK, 1)       # the page while it is photographed: every shot stays until its burst is over
    key = lambda p: hashlib.sha1(json.dumps([VERSION, st.st_size, st.st_mtime_ns, W, H, pose, p]).encode()).hexdigest()[:14]
    clips = [(p, f'assets/burst_{key(p)}.webm') for p in parts]
    todo = [(p, rel) for p, rel in clips if not os.path.exists(f'{work}/{rel}')]
    try:
        if todo:
            log(f'transition: breaking the picture apart ({len(todo)})')
            write(pose)
            with tempfile.TemporaryDirectory(prefix='reelfx-burst-') as tmp:
                files = _pictures(work, [t for p, _ in todo for t in p[2]], tmp)
                for (kind, t, ts), rel in todo:
                    mine, files = files[:len(ts)], files[len(ts):]
                    mask = person(mine[0], W, H, work, t) if kind == 'brush' else np.zeros((H, W), np.float32)
                    paint(kind, [_read(f, W, H, 'rgb24') for f in mine], mask, W, H, f'{work}/{rel}')
    except (RuntimeError, OSError, subprocess.SubprocessError, SystemExit) as x:
        log(f'transition: could not be drawn, so it is a plain cut: {str(x)[:300]}')
    full = f'position:absolute;left:0;top:0;width:{W}px;height:{H}px;pointer-events:none;object-fit:cover;z-index:110'
    html = ''.join(f'      <video id="ovBurst{i}" class="clip" src="{rel}" data-start="{p[1]:.3f}" data-media-start="0" data-duration="{LONG[p[0]]:.3f}" data-track-index="{126 + i % 2}" muted playsinline data-layout-allow-overlap style="{full}"></video>\n'
                   for i, (p, rel) in enumerate(clips) if os.path.exists(f'{work}/{rel}'))
    write(page.replace(MARK, html, 1).replace(TL_MARK, line(near(bursts)), 1))
    used = {rel for _, rel in clips}                       # the newest few stay, so undo is quick
    old = sorted((f'{work}/assets/{f}' for f in os.listdir(f'{work}/assets') if f.startswith('burst_') and f'assets/{f}' not in used), key=os.path.getmtime, reverse=True)
    for f in old[8:]:
        os.remove(f)
