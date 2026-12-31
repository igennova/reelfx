"""Hooks: a crazy first two seconds in front of any template. The template carries on when the hook ends.

A hook is one of your effects (over.py): {"type": "hook", "style": "appear", "t0", "t1", "text", "color", "sound"}. It always sits at the
start of the edit. It is drawn once into a clip of its own (assets/hook_*.mp4) that lies over the finished page, so every template takes it.

appear: your own room, dark and empty. A glow starts at your face and burns outwards until you are there. Your first strong words land behind
your head and in front of you in 3D metal, and the rest of the line is said small below them.
invisible: your room, empty, while your voice already talks. Something like glass moves in it; on a strong word you fill in from the ground up.
flash: a dark room and you as a white shape, two flashes, and on the next one you are there. Never more than three flashes in a second."""
import hashlib, html, json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from . import project
from .util import FPS, HF, PKG, fresh, log, npx_hf, probe, tool

STYLES = {'appear': 'Appear', 'invisible': 'Invisible', 'flash': 'White flash'}
COLORS = {'red': (255, 31, 26), 'orange': (255, 122, 20), 'gold': (255, 190, 40), 'green': (40, 225, 90), 'blue': (30, 130, 255), 'violet': (138, 70, 255), 'pink': (255, 50, 150)}
SOUNDS = ('glitch', 'whoosh', 'boom', 'none')
WANT = {}                                 # --hook-style: a hook from the command line
SHORTEST, LONGEST, USUAL = 1.4, 3.5, 2.2
VERSION = hashlib.sha1(b''.join(open(f, 'rb').read() for f in (__file__, f'{PKG}/fx/hook_appear.html', f'{PKG}/fx/person.js'))).hexdigest()[:10]      # an update draws them anew
VERSION += f'-{FPS}fps'
EFFECT_SOUND = re.compile(r'<audio\b[^>]*></audio>')
VOICE = re.compile(r'src="[^"]*/(cam|voice|src|cutout)\.')


def tidy(e):
    """A hook with only values we know, whatever the app, an AI or a hand-written file sent."""
    text = re.sub(r'\s+', ' ', str(e.get('text') or '')).strip()[:40]
    try:
        long = float(e['t1']) - float(e.get('t0') or 0)
    except (KeyError, TypeError, ValueError):
        long = 0
    long = long if long > 0.3 else USUAL                   # (times from before a trim)
    return dict(style=e.get('style') if e.get('style') in STYLES else 'appear', text=text, color=e.get('color') if e.get('color') in COLORS else 'red',
                sound=e.get('sound') if e.get('sound') in SOUNDS else 'glitch', len=min(max(long, SHORTEST), LONGEST), captions=e.get('captions') is not False)


def length(want, words, dur):
    """How long the hook runs: what was asked, moved a little so it never ends in the middle of a word."""
    end = min(want, dur - 0.3)
    for w in words:
        if w['t0'] + 0.04 < end < w['t1']:
            end = w['t1'] + 0.03 if w['t1'] - want < 0.4 or w['t0'] < SHORTEST else w['t0']
    return round(min(max(end, min(SHORTEST, dur)), dur) * FPS) / FPS


def _split(text):
    """Your own text on two lines: the first goes behind your head, the second in front."""
    ws = text.split()
    if len(ws) < 2:
        return ws
    k = min(range(1, len(ws)), key=lambda i: max(len(' '.join(ws[:i])), len(' '.join(ws[i:]))))
    return [' '.join(ws[:k]), ' '.join(ws[k:])]


def reveal(h, words, L):
    """When you become visible (s): on a strong word near the middle. appear: from the start (None)."""
    from .looks.common import STOP, clean
    if h['style'] == 'appear':
        return None
    if h['style'] == 'flash':                             # two flashes come first, at least 0.4 s apart: on the very first frame and halfway
        lo, hi, best = 0.80, min(1.15, L - 0.55), 0.85
    else:
        lo, hi, best = 0.75, L - 0.70, 0.52 * L
    hi = max(hi, lo)
    on = [w['t0'] for w in words if lo <= w['t0'] <= hi and clean(w['w']).lower() not in STOP and len(clean(w['w'])) > 2]
    return round(min(max(min(on, key=lambda t: abs(t - best)) if on else best, lo), hi, max(L - 0.5, 0.3)) * FPS) / FPS


def script(h, words, L, after=None):
    """What is written when -> (big: [{text, t}], small: [[[word, t], ...], ...]). Without a text of your own: the first strong words you say."""
    from .looks.common import STOP, clean
    said = [dict(w=w['w'].strip(), t0=w['t0'], t1=w['t1']) for w in words if w['t0'] < L - 0.12 and clean(w['w'])]
    big, used = [], set()
    late = lambda w: after is None or h['style'] != 'invisible' or w['t0'] >= after - 0.12        # said while nobody is there yet: that stays in the small words
    if h['text']:
        for line in _split(h['text']):                    # said as well? Then it lands when you say it
            first = clean(line.split()[0]).lower()
            i = next((i for i, w in enumerate(said) if i not in used and clean(w['w']).lower() == first and all(b['said'] for b in big)), None)      # (one line is not said: none of them waits for the voice)
            big.append(dict(text=line, t=said[i]['t0'] if i is not None else 0, said=i is not None))
            mine = [clean(x).lower() for x in line.split()]
            for j in range(i, len(said)) if i is not None else ():
                if mine and clean(said[j]['w']).lower() == mine[0]:
                    mine.pop(0)
                    if late(said[j]):
                        used.add(j)
                else:
                    break
    else:
        strong = [i for i, w in enumerate(said) if clean(w['w']).lower() not in STOP and len(clean(w['w'])) > 2 and w['t0'] < L - 0.6]
        strong = [i for i in strong if late(said[i])] or strong[:2]
        pair = next((i for i in strong if i + 1 in strong and said[i + 1]['t0'] - said[i]['t1'] < 0.4), None)      # two said together beat two far apart
        strong = strong[:2] if pair is None else [pair, pair + 1]
        for i in strong or ([0] if said else []):
            big.append(dict(text=clean(said[i]['w']), t=said[i]['t0']))
            if late(said[i]):
                used.add(i)
    for k, b in enumerate(big):
        b.pop('said', None); b['t'] = round(min(max(b['t'] - 0.03, (0.30, 0.62)[k], (after or 0) + 0.2 * k), L - (0.7 if after is None else 0.45)), 3)
    if len(big) == 2:
        big[1]['t'] = round(max(big[1]['t'], big[0]['t'] + 0.2), 3)
    small, rest = [], [w for i, w in enumerate(said) if i not in used] if h['captions'] else []
    for w in rest:
        if not small or len(small[-1]) >= 4 or sum(len(x[0]) + 1 for x in small[-1]) + len(w['w']) > 24 or w['t0'] - small[-1][-1][1] > 0.9:
            small.append([])
        small[-1].append([w['w'], round(w['t0'], 3)])
    return big, small


# ---------------------------------------------------------------- you, cut out of the first seconds
def _frames(cmd, shape):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = int(np.prod(shape))
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                return
            yield np.frombuffer(b, np.uint8).reshape(shape)
    finally:
        p.stdout.close(); p.kill(); p.wait()


def _hold(d):
    """A glitch or a flash can hide someone from the finder for some frames: those get the nearest good mask instead."""
    fs = sorted(os.listdir(d))
    raw = subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', f'{d}/%05d.png', '-vf', 'scale=36:64:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True).stdout
    size = np.frombuffer(raw, np.uint8)[:len(raw) // 2304 * 2304].reshape(-1, 2304).mean(1)
    if len(size) != len(fs):
        return
    good = [k for k in range(len(fs)) if size[k] >= 0.75 * np.median(size[max(k - 45, 0):k + 46])]
    for k in sorted(set(range(len(fs))) - set(good)) if good else []:
        shutil.copyfile(f'{d}/{fs[min(good, key=lambda g: abs(g - k))]}', f'{d}/{fs[k]}')


def _mac(cam, out, hold=False):
    """The Mac's own person finder: nothing to install, quick, and it does not take a poster for a person. False when it does not run here."""
    if sys.platform != 'darwin' or os.environ.get('REELFX_NO_VISION') == '1':
        return False
    with tempfile.TemporaryDirectory(prefix='reelfx-hook-') as tmp:
        os.makedirs(f'{tmp}/in'); os.makedirs(f'{tmp}/out')
        try:
            subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', cam, '-q:v', '3', f'{tmp}/in/%05d.jpg'], check=True)
            subprocess.run(['osascript', '-l', 'JavaScript', f'{PKG}/fx/person.js', f'{tmp}/in', f'{tmp}/out'], check=True, capture_output=True, timeout=180)
            if len(os.listdir(f'{tmp}/out')) != len(os.listdir(f'{tmp}/in')):
                return False
            if hold:
                _hold(f'{tmp}/out')
            i = probe(cam)
            subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', cam, '-framerate', str(FPS), '-i', f'{tmp}/out/%05d.png', '-filter_complex', f'[1:v]scale={i["w"]}:{i["h"]},format=gray[a];[0:v][a]alphamerge,format=yuva420p',
                            '-an', '-c:v', 'libvpx-vp9', '-crf', '20', '-b:v', '0', '-deadline', 'realtime', '-cpu-used', '6', '-row-mt', '1', '-auto-alt-ref', '0', out], check=True)
        except (OSError, subprocess.SubprocessError):
            return False
    return True


def _matte(work, d, n):
    """You without your room, for the first n frames -> a see-through .webm as big as cam.mp4. A template that cuts you out has it already."""
    from . import prep
    A, b, cam = f'{work}/assets', f'{work}/build', f'{work}/assets/cam.mp4'
    info = probe(cam)
    st = os.stat(cam)
    out = f'{d}/you_{hashlib.sha1(f"{VERSION}|{st.st_size}|{st.st_mtime_ns}|{n}".encode()).hexdigest()[:12]}.webm'
    if os.path.exists(out):
        return out
    log('hook: cutting you out of the first seconds')
    with tempfile.TemporaryDirectory(prefix='reelfx-hook-') as tmp:
        subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', cam, '-frames:v', str(n + 8), '-an', '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', f'{tmp}/in.mp4'], check=True)
        if _mac(f'{tmp}/in.mp4', f'{tmp}/out.webm'):
            shutil.move(f'{tmp}/out.webm', out)
            return out
    if fresh(f'{A}/cutout.webm', cam):
        return f'{A}/cutout.webm'
    src, geo = cam, f'scale={info["w"]}:{info["h"]}'
    if os.path.exists(f'{b}/matte_geo.txt') and os.path.exists(f'{b}/cam_full.mp4'):      # a wide clip: found better with the whole room in view
        src = f'{b}/cam_full.mp4'
        with open(f'{b}/matte_geo.txt') as fh:
            geo = fh.read()
    with tempfile.TemporaryDirectory(prefix='reelfx-hook-') as tmp:
        subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', src, '-frames:v', str(n + 8), '-an', '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', f'{tmp}/in.mp4'], check=True)
        npx_hf('remove-background', f'{tmp}/in.mp4', '-o', f'{tmp}/raw.webm', '--quality', 'balanced', heavy=True, stdout=subprocess.DEVNULL)
        prep.align(f'{tmp}/in.mp4', f'{tmp}/raw.webm', f'{tmp}/out.webm', info['w'], info['h'], geo)
        shutil.move(f'{tmp}/out.webm', out)
    return out


def _fill(v, m):
    """The holes of a picture, filled smoothly from what is round them. v: colours already times m."""
    if min(v.shape[:2]) <= 3:
        return np.where(m[..., None] > 0, v / np.maximum(m[..., None], 1e-6), v.sum((0, 1)) / max(m.sum(), 1e-6))
    hh, ww = v.shape[0] // 2 * 2, v.shape[1] // 2 * 2
    half = lambda z: (z[:hh:2, :ww:2] + z[1:hh:2, :ww:2] + z[:hh:2, 1:ww:2] + z[1:hh:2, 1:ww:2]) / 4
    lo = _fill(half(v), half(m))
    y = np.clip((np.arange(v.shape[0]) - .5) / 2, 0, lo.shape[0] - 1); x = np.clip((np.arange(v.shape[1]) - .5) / 2, 0, lo.shape[1] - 1)
    y0, x0 = y.astype(int), x.astype(int); y1, x1 = np.minimum(y0 + 1, lo.shape[0] - 1), np.minimum(x0 + 1, lo.shape[1] - 1)
    fy, fx = (y - y0)[:, None, None], (x - x0)[None, :, None]
    up = lo[y0][:, x0] * (1 - fy) * (1 - fx) + lo[y1][:, x0] * fy * (1 - fx) + lo[y0][:, x1] * (1 - fy) * fx + lo[y1][:, x1] * fy * fx
    return v + up * (1 - m[..., None])


def _grow(on, n):
    for _ in range(n):
        g = on.copy()
        g[1:] |= on[:-1]; g[:-1] |= on[1:]; g[:, 1:] |= on[:, :-1]; g[:, :-1] |= on[:, 1:]
        on = g
    return on


def _head(a):
    """Where the head is in a matte (rows x cols, 0..1) -> (middle x, top, chin), parts of the frame, or None without a person."""
    h, w = a.shape
    on = a > 0.5
    if on.mean() < 0.04:
        return None
    rows = np.where(on.sum(1) > w * 0.05)[0]
    if not len(rows):
        return None
    top, wide = int(rows[0]), on[int(rows[0]):].sum(1).astype(float)
    band = max(int(h * 0.05), 2)
    head = float(np.median(wide[band // 2:band * 2]) or 1)
    past = np.where(wide[band:] > head * 1.75)[0]          # the shoulders
    neck = min(top + band + (int(past[0]) if len(past) else int(head * 1.3)), top + int(h * 0.5))
    cols = on[top:max(top + 2, neck)].sum(0)
    return float((cols * np.arange(w)).sum() / max(cols.sum(), 1) / w), top / h, neck / h


def _noise(rng, a, b, W, H):
    g = rng.random((a + 2, b + 2))
    y, x = np.linspace(0, a, H), np.linspace(0, b, W); yi, xi = y.astype(int), x.astype(int)
    s = lambda f: f * f * (3 - 2 * f)
    fy, fx = s(y - yi)[:, None], s(x - xi)[None]
    return (g[yi][:, xi] * (1 - fy) * (1 - fx) + g[yi + 1][:, xi] * fy * (1 - fx) + g[yi][:, xi + 1] * (1 - fy) * fx + g[yi + 1][:, xi + 1] * fy * fx).astype(np.float32)


def _wall(work, you, n, w=120):
    """Parts of the wall the cutout model takes for a person now and then (a poster): they never move, and they are not there in every frame."""
    i = probe(f'{work}/assets/cam.mp4'); h = round(w * i['h'] / i['w'])
    raw = lambda pre, f, vf, fmt: subprocess.run([tool('ffmpeg'), '-v', 'error', *pre, '-i', f, '-frames:v', str(n), '-vf', f'{vf}scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', fmt, '-'], capture_output=True).stdout
    a = np.frombuffer(raw(['-c:v', 'libvpx-vp9'], you, 'alphaextract,', 'gray'), np.uint8).reshape(-1, h, w)
    c = np.frombuffer(raw([], f'{work}/assets/cam.mp4', '', 'gray'), np.uint8).reshape(-1, h, w).astype(np.float32)
    if len(a) < 5 or len(c) < 5:
        return np.zeros((h, w), bool)
    return (a.min(0) < 90) & (c.std(0) < 5)


def _open(work, you, W, H, n, out):
    """The first n frames, as big as the page, as out/cam.mp4 -> (pictures, masks of you), frame by frame."""
    cam = f'{work}/assets/cam.mp4'; info = probe(cam)
    s = max(W / info['w'], H / info['h']); sw, sh = round(info['w'] * s / 2) * 2, round(info['h'] * s / 2) * 2
    dec = ['-c:v', 'libvpx-vp9', '-i', you, '-frames:v', '1', '-vf', f'alphaextract,scale={sw // 8}:{sh // 8}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-']
    raw = subprocess.run([tool('ffmpeg'), '-v', 'error', *dec], capture_output=True).stdout
    small = np.frombuffer(raw, np.uint8)[:(sw // 8) * (sh // 8)].reshape(sh // 8, sw // 8) / 255 if len(raw) >= (sw // 8) * (sh // 8) else np.zeros((sh // 8, sw // 8))
    found = _head(small)                                   # a template may show the clip in another shape than the page: keep the head in view
    x0 = round(min(max((found[0] if found else .5) * sw - W / 2, 0), sw - W) / 2) * 2
    y0 = round(min(max((found[1] if found else .2) * sh - H * 0.2, 0), sh - H) / 2) * 2
    crop = f'scale={sw}:{sh}:flags=lanczos,crop={W}:{H}:{x0}:{y0}'
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', cam, '-frames:v', str(n + 2), '-an', '-vf', crop, '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-g', '15', '-pix_fmt', 'yuv420p', f'{out}/cam.mp4'], check=True)
    pics = _frames([tool('ffmpeg'), '-v', 'error', '-i', f'{out}/cam.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], (H, W, 3))
    alphas = _frames([tool('ffmpeg'), '-v', 'error', '-c:v', 'libvpx-vp9', '-i', you, '-frames:v', str(n + 2), '-vf', f'alphaextract,{crop}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], (H, W))
    wall = _wall(work, you, n)
    if wall.any():
        gone = subprocess.run([tool('ffmpeg'), '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{wall.shape[1]}x{wall.shape[0]}', '-i', '-', '-vf', f'{crop},gblur=sigma=3', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                              input=(wall * 255).astype(np.uint8).tobytes(), capture_output=True, check=True).stdout
        keep = 1 - np.frombuffer(gone, np.uint8)[:W * H].reshape(H, W).astype(np.float32) / 255
        alphas = ((a * keep).astype(np.uint8) for a in alphas)
    return pics, alphas


def _writer(out, W, H, alpha):
    code = ['-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-crf', '18', '-b:v', '0', '-deadline', 'realtime', '-cpu-used', '6', '-row-mt', '1', '-g', '15', '-auto-alt-ref', '0'] if alpha else \
           ['-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-g', '15', '-pix_fmt', 'yuv420p']
    return subprocess.Popen([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba' if alpha else 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *code, out], stdin=subprocess.PIPE)


def _burn(work, you, d, W, H, n, color, out):
    """The empty room (room.jpg), the video (cam.mp4) and you, burning in (you.webm), into `out` -> where your head is, or None without a person."""
    pics, alphas = _open(work, you, W, H, n, out)
    rng = np.random.default_rng(4)
    N = .5 * _noise(rng, 26, 14, W, H) + .3 * _noise(rng, 80, 44, W, H) + .2 * _noise(rng, 320, 30, W, H) - .5      # the last one: thin sideways streaks
    ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    tone = np.array(color, np.float32) / 255; glow = tone * 1.05 + .02; white = np.array([.5, .42, .32], np.float32)
    enc = subprocess.Popen([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-crf', '18', '-b:v', '0',
                            '-deadline', 'realtime', '-cpu-used', '6', '-row-mt', '1', '-g', '15', '-auto-alt-ref', '0', f'{out}/you.webm'], stdin=subprocess.PIPE)
    head = dist = None; buf = np.zeros((H, W, 4), np.uint8)
    for i, (c, a) in enumerate(zip(pics, alphas)):
        if i == 0:
            head = _head(a[::8, ::8] / 255)
            hole = _grow(a[::2, ::2] > 6, 12) if head else np.zeros((H // 2, W // 2), bool)
            if head:                                       # nobody floats: what is below you goes too (a chair, the legs of the matte)
                hole[-1] |= hole[-8]
            m = (~hole).astype(np.float32); room = c[::2, ::2].astype(np.float32)[:H // 2, :W // 2]
            room = np.clip(_fill(room * m[..., None], m), 0, 255).astype(np.uint8)
            subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W // 2}x{H // 2}', '-i', '-', '-vf', f'scale={W}:{H},gblur=sigma={W / 216:.1f}', '-q:v', '2', f'{out}/room.jpg'], input=room.tobytes(), check=True)
            hx, hy = (head[0], (head[1] + head[2]) / 2) if head else (.5, .43)
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dy = yy - hy * H
            dist = np.hypot((xx - hx * W) * 1.28, np.where(dy > 0, dy, dy * 1.16))
            on = a > 128 if head else np.ones_like(a, bool)
            dist /= max(float(np.percentile(dist[on], 97)), 1.0)
        if not head:
            a = np.full_like(a, 255)                       # nobody in the picture: the whole picture burns in
        t = i / FPS; buf[..., :3] = c; buf[..., 3] = a
        if t < .86:
            u = np.clip((t - .03) / .74, 0, 1); e = -.06 + 1.42 * u ** 1.75 - (dist + N * .16)      # how far it has burned: a slow spark, then a rush
            m = ease(e / .035); e = np.maximum(e, 0)
            hot, core, tint = np.exp(-e / .055) * m, np.exp(-e / .014) * m, np.exp(-e / .20) * m * (1 - ease((t - .55) / .3))
            f = c.astype(np.float32) / 255; k = (tint * .85)[..., None]; fade = 1 - ease((t - .72) / .14)
            f = f * (1 - k) + f.mean(2, keepdims=True) * (tone * 1.5 + .05) * k + (hot * fade)[..., None] * glow + (core * fade)[..., None] * white
            buf[..., :3] = np.clip(f * 255, 0, 255); buf[..., 3] = a * m
        enc.stdin.write(buf.tobytes())
    enc.stdin.close()
    if enc.wait() or dist is None:
        raise RuntimeError('it could not be drawn')
    return head


def _arrive(work, you, W, H, n, color, out, style, at):
    """invisible and flash: what is behind the letters (cam.mp4) and you in front of them (you.webm), all effects drawn in; you are there from `at` on."""
    from .shaders import blur, grow
    pics, alphas = _open(work, you, W, H, n, out)
    ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    k = min(W, H) / 1080; tone = np.array(color, np.float32); h2, w2 = H // 2, W // 2
    rng = np.random.default_rng(4)
    N = .6 * _noise(rng, 30, 16, W, H) + .4 * _noise(rng, 110, 60, W, H) - .5
    yy = (np.arange(H, dtype=np.float32) / H)[:, None]
    iy, ix = np.mgrid[0:h2, 0:w2]
    up = lambda z: grow(z, H, W)
    back, front, head, room, buf = None, None, None, None, np.zeros((H, W, 4), np.uint8)
    try:
        for i, (c, a) in enumerate(zip(pics, alphas)):
            t, c = i / FPS, c.astype(np.float32)
            if i == 0:
                head = _head(a[::8, ::8] / 255)
                if not head:
                    break
                hole = _grow(a[::2, ::2] > 6, round(14 * k) + 2)[:h2, :w2]; hole[-1] |= hole[-min(8, h2)]
                m = (~hole).astype(np.float32); small = c[::2, ::2][:h2, :w2]
                fill = np.clip(_fill(small * m[..., None], m), 0, 255)
                soft = np.clip(blur(hole.astype(np.float32), max(round(5 * k), 1)) * 1.6, 0, 1)
                fill = np.stack([blur(fill[..., q], max(round(3 * k), 1)) for q in range(3)], -1) * soft[..., None] + small * (1 - soft[..., None])
                gone = up(soft)[..., None]                 # the room itself stays sharp; only where you were it is made up
                room = np.stack([up(fill[..., q]) for q in range(3)], -1) * gone + c * (1 - gone)
                room += rng.normal(0, 2.2, (H, W, 1)).astype(np.float32) * gone
                back, front = _writer(f'{out}/back.mp4', W, H, False), _writer(f'{out}/you.webm', W, H, True)
            A = a.astype(np.float32) / 255
            A *= up(ease((blur(A[::2, ::2][:h2, :w2], max(round(7 * k), 1)) - .12) / .22))      # crumbs of a poster the finder took for hair
            u = t - at
            if style == 'flash':
                flash = max([np.exp(-max(t - s - .10, 0) / .045) for s in (0, at / 2) if t >= s - 1e-3] or [0]) if u < 0 else 1
                halo = up(np.clip(blur(A[::2, ::2][:h2, :w2], max(round(34 * k), 2)) * 1.1, 0, 1))[..., None]
                grey = c.mean(2, keepdims=True) * .94 + c * .06
                light = float(flash) if u < 0 else float(np.exp(-u / .13))
                bg = (room.mean(2, keepdims=True) * .10 if u < 0 else grey * (.10 + .20 * ease(u / .25))) + halo * (tone * .55 + 40) * light
                w = 1 - ease(u / .22) if u >= 0 else 1
                rgb, alpha = c * (1 - w) + 255 * w, A * (float(flash) if u < 0 else 1)
            else:
                dim = .70 + .10 * float(ease(u / .4))
                bg = room * dim; glass = None
                g = float(ease((t - .16) / .40)) * (1 - float(ease((u - .30) / .12)))
                if g > .01:                                # glass: the room bent by your shape, light on its edges, a little of your face
                    s = A[::2, ::2][:h2, :w2]; lum = c[::2, ::2][:h2, :w2].mean(2) / 255
                    body = blur(s, max(round(9 * k), 1)) + .35 * blur(lum, max(round(4 * k), 1)) * s
                    gy, gx = np.gradient(body)
                    q = 1 / max(k, .2)
                    bend = 520 * k
                    sy = np.clip(iy + gy * q * bend * .5 + 5 * k * np.sin(iy / (26 * k) + t * 7) * s, 0, h2 - 1).astype(int)
                    sx = np.clip(ix + gx * q * bend * .5, 0, w2 - 1).astype(int)
                    lit = np.clip((gx * .55 + gy * .83) * q * 17, -1, 1)
                    rim = np.clip(s - blur(s, max(round(5 * k), 1)), 0, 1) * 2
                    fine = (lum - blur(lum, max(round(7 * k), 1))) * 120
                    glass = fill[sy, sx] * dim * 1.06 + (np.clip(lit, 0, 1) * 150 - np.clip(-lit, 0, 1) * 45 + fine)[..., None] + rim[..., None] * (tone * .45 + 120)
                    glass = np.stack([up(glass[..., z]) for z in range(3)], -1)
                edge = yy - (1.12 - 1.32 * float(ease(u / .34))) + N * .13      # you fill in from the ground up
                e = ease(edge / .03) if u >= 0 else np.zeros_like(A)
                hot = np.exp(-np.maximum(edge, 0) / .035)[..., None] * (1 - float(ease((u - .26) / .12)))
                rgb, alpha = c + hot * (tone * .8 + 110), A * e
                if glass is not None:                      # in front of the letters, like you
                    e = e[..., None] if u >= 0 else 0
                    rgb, alpha = rgb * e + glass * (1 - e), A * np.maximum(e[..., 0], g) if u >= 0 else A * g
            back.stdin.write(np.clip(bg, 0, 255).astype(np.uint8).tobytes())
            buf[..., :3] = np.clip(rgb, 0, 255); buf[..., 3] = np.clip(alpha * 255, 0, 255); front.stdin.write(buf.tobytes())
    finally:
        for p in (back, front):
            if p:
                p.stdin.close(); p.wait()
        pics.close(); alphas.close()
    if not head:
        return _burn(work, you, None, W, H, n, color, out)
    if back.returncode or front.returncode:
        raise RuntimeError('it could not be drawn')
    os.replace(f'{out}/back.mp4', f'{out}/cam.mp4')
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=16x16', '-frames:v', '1', f'{out}/room.jpg'], check=True)
    return head


# ---------------------------------------------------------------- the clip
def bake(work, h, words, W, H, dur):
    """-> (assets/hook_*.mp4, its length, when its big words land)."""
    L = length(h['len'], words, dur); n = round(L * FPS)
    r = reveal(h, words, L)
    big, small = script(h, words, L, r)
    st = os.stat(f'{work}/assets/cam.mp4')
    key = hashlib.sha1(json.dumps([VERSION, st.st_size, st.st_mtime_ns, W, H, n, h['style'], r, h['color'], big, small]).encode()).hexdigest()[:14]
    rel, d = f'assets/hook_{key}.mp4', f'{work}/build/hook'
    if not os.path.exists(f'{work}/{rel}'):
        os.makedirs(d, exist_ok=True)
        you = _matte(work, d, n)
        burnt = f'{d}/{hashlib.sha1(json.dumps([VERSION, you, st.st_size, st.st_mtime_ns, W, H, n, h["style"], r, h["color"]]).encode()).hexdigest()[:14]}'
        if not os.path.exists(f'{burnt}/head.json'):       # (another text uses the same one: only the letters are drawn again)
            shutil.rmtree(burnt, ignore_errors=True); os.makedirs(burnt)
            head = _burn(work, you, d, W, H, n, COLORS[h['color']], burnt) if r is None else _arrive(work, you, W, H, n, COLORS[h['color']], burnt, h['style'], r)
            with open(f'{burnt}/head.json', 'w') as fh:
                json.dump(head, fh)
        with open(f'{burnt}/head.json') as fh:
            head = json.load(fh)
        if not head:
            log('hook: nobody found in the first seconds, so the whole picture appears')
            r = None
        with open(f'{PKG}/fx/hook_appear.html', encoding='utf-8') as fh:
            page = fh.read()
        data = json.dumps(dict(W=W, H=H, dur=L, head=head or [.5, .2, .5], person=bool(head), big=big, small=small, style=h['style'] if r is not None else 'appear', at=r or 0, color=COLORS[h['color']]), ensure_ascii=False).replace('</', '<\\/')
        page = page.replace('__W__', str(W)).replace('__H__', str(H)).replace('__DUR__', f'{L:.4f}').replace('__SHAPE__', 'portrait' if H > W else 'landscape').replace('__GSAP__', project.GSAP).replace('__DATA__', data)
        log('hook: drawing it')
        with tempfile.TemporaryDirectory(prefix='reelfx-hook-') as tmp:
            os.makedirs(f'{tmp}/assets/fonts')
            for f in ('Anton-Regular.ttf', 'Unbounded.ttf'):
                shutil.copy(f'{PKG}/assets/fonts/{f}', f'{tmp}/assets/fonts/{f}')
            for f in ('cam.mp4', 'you.webm', 'room.jpg'):
                shutil.copy(f'{burnt}/{f}', f'{tmp}/assets/{f}')
            with open(f'{tmp}/index.html', 'w', encoding='utf-8') as fh:
                fh.write(page)
            with open(f'{tmp}/package.json', 'w') as fh:
                fh.write('{"name": "hook", "private": true}')
            for _ in range(2):                                # (its 3D letters come from the internet: one bad moment must not lose the hook)
                made = subprocess.run([tool('npx'), '--yes', HF, 'render', tmp, '-o', f'{tmp}/o.mp4', '--fps', str(FPS), '-q', 'looks', '--quiet'],
                                   capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
                if not made.returncode and os.path.exists(f'{tmp}/o.mp4'):
                    break
            if made.returncode or not os.path.exists(f'{tmp}/o.mp4'):
                raise RuntimeError('it could not be drawn (' + ' '.join((made.stdout + made.stderr).split())[-140:] + ')')
            subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', f'{tmp}/o.mp4', '-an', '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-g', '6', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f'{tmp}/g.mp4'], check=True)
            shutil.move(f'{tmp}/g.mp4', f'{work}/{rel}')      # (a picture to jump to every few frames, or the preview lags when you drag the playhead)
        for folder, own in ((f'{work}/assets', lambda f: f.startswith('hook_')), (d, lambda f: True)):      # the newest few stay, so undo is quick
            fs = sorted((os.path.join(folder, f) for f in os.listdir(folder) if own(f)), key=os.path.getmtime, reverse=True)
            for f in fs[6:]:
                shutil.rmtree(f) if os.path.isdir(f) else os.remove(f)
    return rel, L, [b['t'] for b in big], r


def put(work, page, effects, words, W, H, dur, snd):
    """The hook among `effects`, over the start of the page -> (page, html, timeline lines, sounds). What the template plays under it is taken out."""
    e = next((e for e in reversed(effects) if e.get('type') == 'hook'), None)
    if not e:
        return page, [], [], []
    h = tidy(e)
    try:
        src, L, lands, at = bake(work, h, words, W, H, dur)
    except (RuntimeError, OSError, subprocess.SubprocessError, SystemExit) as x:
        why = f'{os.path.basename(str(x.cmd[0]))} stopped' if isinstance(x, subprocess.SubprocessError) else ' '.join(str(x).split())
        log(f'effects: left out the hook: {why[:300]}')          # (the app reads this line and says it: server.left_out)
        return page, [], [], []

    def quiet(m):
        a = re.search(r'data-start="([\d.]+)"', m[0])
        return m[0] if VOICE.search(m[0]) or not a or float(a[1]) >= L - 0.1 else ''
    page = EFFECT_SOUND.sub(quiet, page)
    full = f'position:absolute;left:0;top:0;width:{W}px;height:{H}px;pointer-events:none'
    body = [f'      <video id="ovHook" class="clip" src="{html.escape(src)}" data-start="0" data-media-start="0" data-duration="{L:.3f}" data-track-index="130" muted playsinline data-layout-allow-overlap style="{full};object-fit:cover;z-index:120"></video>',
            f'      <div id="ovHookOut" class="clip" data-start="{L:.3f}" data-duration="0.3" data-track-index="131" data-layout-allow-overlap style="{full};z-index:121"><div id="ovHookFl" style="position:absolute;inset:0;background:#fff"></div></div>']
    js = [f'tl.fromTo("#ovHookFl", {{opacity:0.75}}, {{opacity:0, duration:0.26, ease:"power2.out", immediateRender:false}}, {L:.3f});']
    if h['sound'] == 'none':
        return page, body, js, []
    hit = 'assets/sfx/cinematic-impact.mp3'
    if not os.path.exists(f'{work}/{hit}'):
        os.makedirs(f'{work}/assets/sfx', exist_ok=True); shutil.copy(f'{PKG}/sounds/cinematic-impact.mp3', f'{work}/{hit}')
    loud = dict(glitch=2.2, whoosh=2.0, boom=1.2)[h['sound']]      # measured: well under a normal voice, or nobody hears them
    sounds = [(max(at - 0.10, 0) if h['style'] == 'invisible' and at else 0.06, snd[h['sound']], 0.68, loud)] + [(t + .1, hit, 1.2, 0.6) for t in lands[-1:]]
    return page, body, js, sounds
