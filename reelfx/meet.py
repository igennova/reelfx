"""Meet me: a paper-sticker intro reel from one photo and a few filled-in blanks. No video, no AI, nothing leaves this computer.

  reelfx meet BLANKS.json -o out.mp4        BLANKS.json: {"name": "Riya", "role": "designer", "faces": ["me.jpg"], ...}; anything left out
                                            comes from the role (reelfx/trending/meet/roles.json). `reelfx meet --roles` lists them.

The app's Trending section fills in the same blanks with a form. The head is cut out of the photo by macOS itself (fx/head.js), on other
computers by the cutout model and our own face finder (faces.py); when that fails, or when you want it your way, you draw round it once ("outline": points from 0 to 1). The page in trending/meet draws everything."""
import base64, json, os, re, shutil, subprocess, sys
import numpy as np
from .faces import face
from .util import FPS, PKG, log, npx_hf, tool

HERE = f'{PKG}/trending/meet'
SR = 48000
MOST = {'faces': 4, 'posts': 3}
LONG = {'name': 16, 'title': 30, 'line': 34, 'made': 14, 'about': 34, 'work': 20, 'question': 32, 'answer': 20, 'bye': 34, 'tags': 14, 'madeTags': 14, 'ideas': 24, 'habit': 28, 'chat': 24, 'ends': 18}
COUNT = {'tags': 4, 'madeTags': 3, 'ideas': 8, 'habit': 2, 'chat': 5, 'ends': 3}
WEAR = {'top': ('hoodie', 'flannel', 'tee', 'stripes'), 'bottom': ('trousers', 'skirt')}


def roles():
    with open(f'{HERE}/roles.json', encoding='utf-8') as f:
        return json.load(f)


def _text(v, n):
    return re.sub(r'\s+', ' ', str(v if v is not None else '').translate({0x2018: "'", 0x2019: "'", 0x201c: '"', 0x201d: '"'})).strip()[:n]


def _color(v, other):
    return v if re.fullmatch(r'#[0-9a-fA-F]{6}', str(v or '')) else other


def filled(o):
    """What was typed -> every blank, clean: what is missing comes from the role, what is too long is cut."""
    o = o if isinstance(o, dict) else {}; all_ = roles(); role = o.get('role') if o.get('role') in all_ else 'creator'; r = all_[role]
    out = {'role': role, 'who': o.get('who') if o.get('who') in ('he', 'she', 'they') else 'they', 'seed': max(0, min(int(o.get('seed') or 0), 9999))}
    base = dict(r, name='Your name', made='', question='', answer='absolutely not.', bye='follow for more chaos')
    pick = lambda v, own, n: '' if _text(v, n) == '-' else _text(v, n) or own              # empty: the role's line; "-": nothing there
    for k, n in LONG.items():
        v = o.get(k)
        if k in COUNT:
            v = ([x for x in v] if isinstance(v, list) else []) + [''] * COUNT[k]
            out[k] = [pick(x, own, n) for x, own in zip(v, base[k])]
        else:
            out[k] = pick(v, base[k], n)
    out['name'] = out['name'] or base['name']
    w = o['wear'] if isinstance(o.get('wear'), dict) else {}
    out['wear'] = {'top': w.get('top') if w.get('top') in WEAR['top'] else 'hoodie', 'bottom': w.get('bottom') if w.get('bottom') in WEAR['bottom'] else 'trousers',
                   'color': _color(w.get('color'), '#e2574c'), 'legs': _color(w.get('legs'), '#46648f')}
    m = o.get('music'); out['music'] = 'none' if m is False else m if m in ('tune', 'own', 'none') else 'tune'      # own: the song or voice you added
    out['sounds'] = o.get('sounds') is not False
    try:
        out['from'] = min(max(float(o.get('from') or 0), 0), 3600)                 # where in your own sound it starts
    except (TypeError, ValueError):
        out['from'] = 0.0
    return out


# ---------------------------------------------------------------- the head

def pixels(f, most=1600):
    """A picture -> RGB array, its long side at most `most`."""
    r = subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', f, '-frames:v', '1', '-vf', f"scale='min(iw,{most})':'min(ih,{most})':force_original_aspect_ratio=decrease,format=rgb24", '-f', 'image2pipe', '-c:v', 'ppm', '-'], capture_output=True)
    m = re.match(rb'P6\s+(\d+)\s+(\d+)\s+255\s', r.stdout)
    if not m:
        raise ValueError('That picture cannot be read. Try a JPG or a PNG.')
    w, h = int(m[1]), int(m[2])
    return np.frombuffer(r.stdout, np.uint8, w * h * 3, m.end()).reshape(h, w, 3).copy()


def save(rgba, f):
    h, w = rgba.shape[:2]
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{w}x{h}', '-i', '-', '-frames:v', '1', '-update', '1', f], input=np.clip(rgba, 0, 255).astype(np.uint8).tobytes(), check=True)


def alpha(f):
    r = subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', f, '-frames:v', '1', '-vf', 'format=rgba,extractplanes=a', '-f', 'image2pipe', '-c:v', 'pgm', '-'], capture_output=True).stdout
    m = re.match(rb'P5\s+(\d+)\s+(\d+)\s+255\s', r); w, h = int(m[1]), int(m[2])
    return np.frombuffer(r, np.uint8, w * h, m.end()).reshape(h, w).astype(np.float32) / 255


def blur(a, r):
    """Three box blurs: close to a soft one."""
    r = max(int(r), 1); n = 2 * r + 1
    for _ in range(3):
        for ax in (0, 1):
            p = np.pad(a, [(r + 1, r) if x == ax else (0, 0) for x in (0, 1)], 'edge').cumsum(ax, dtype=np.float64)
            a = (p[n:] - p[:-n] if ax == 0 else p[:, n:] - p[:, :-n]) / n
    return a.astype(np.float32)


def inside(points, w, h):
    """A polygon -> 1 inside, 0 outside."""
    x = np.arange(w) + .5; out = np.zeros((h, w), bool); p = np.asarray(points, float)
    for (x0, y0), (x1, y1) in zip(p, np.roll(p, -1, 0)):
        if y0 == y1:
            continue
        a, b = sorted((y0, y1)); rows = np.arange(max(int(np.ceil(a - .5)), 0), min(int(np.ceil(b - .5)), h))
        if len(rows):
            out[rows] ^= x[None] > (x0 + (rows + .5 - y0) * (x1 - x0) / (y1 - y0))[:, None]
    return out.astype(np.float32)


def rounder(p, n=2):
    p = np.asarray(p, float)
    for _ in range(n):
        q = np.roll(p, -1, 0); p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
    return p


def look(photo, tmp):
    """macOS finds the person and the jaw -> (cutout.png, jaw points 0..1), or None on another computer or without a face."""
    if sys.platform != 'darwin' or os.environ.get('REELFX_NO_VISION') == '1':
        return None
    out = os.path.join(tmp, 'person.png')
    try:
        r = subprocess.run(['osascript', '-l', 'JavaScript', f'{PKG}/fx/head.js', photo, out], check=True, capture_output=True, text=True, timeout=60)
        f = json.loads(r.stdout); x, y, w, h = f['box']; j = np.frombuffer(base64.b64decode(f['jaw']), '<f8').reshape(-1, 2)
        return out, np.c_[x + j[:, 0] * w, 1 - y - j[:, 1] * h]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        return None


def cut(photo, im, tmp):
    """The same without macOS: the cutout model (HyperFrames gets it once) for the person, faces.py for where the face is. None when either finds nothing sure."""
    at = face(im)
    if not at:
        return None
    out = os.path.join(tmp, 'person.png')
    try:
        npx_hf('remove-background', photo, '-o', out, heavy=True, stdout=subprocess.DEVNULL); a = alpha(out)
    except (OSError, subprocess.SubprocessError, SystemExit, TypeError):
        return None
    H, W = im.shape[:2]; x, y, n = at
    if a.shape != (H, W):
        return None
    rows = a[int(y + n * .55):int(y + n * .85), max(int(x - n * .3), 0):int(x + n * 1.3)] > .5; wide = rows.sum(1)
    if not len(wide) or not wide.min():
        return None
    k = wide.argmin(); xs = np.where(rows[k])[0]; mid, w = x + n * .52, n * .83                 # the face is a little wider than the square's middle; its outline says how much
    if n * .7 < wide[k] < n * 1.02:
        mid, w = max(int(x - n * .3), 0) + xs.mean(), float(np.clip(wide[k], n * .74, n * .92))
    eye = y + n * .41; chin = min(eye + w * .9, H - 1); t = np.linspace(0, np.pi, 25)
    hair = a[:int(eye), max(int(mid - w * 1.5), 0):int(mid + w * 1.5)] > .5
    beside = [b for b in (a[int(eye - n * .25):int(eye), :max(int(mid - w * 1.05), 0)], a[int(eye - n * .25):int(eye), int(mid + w * 1.05):]) if b.shape[1] > 4]
    if (chin - np.where(hair.any(1))[0].min(initial=int(eye))) > w * 2.35 or (a[:int(eye)] > .5).sum(1).max(initial=0) > w * 2.5 or any(b.mean() > .5 for b in beside) or a[:int(eye)].mean() > .92:
        return None                                                         # far too tall or wide for a head, or no background left above the eyes: it took the wall for you
    return out, np.c_[mid - w / 2 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .9, eye + (chin - eye) * np.sin(t) ** .9] / [W, H]


def head(photo, out, tmp, outline=None):
    """Your head as a paper sticker with a white edge. outline: your own line round it, [[x, y], ...] from 0 to 1.
    -> {src, chin, w, size, skin} for the page, or None when it has to be drawn by hand."""
    im = pixels(photo); H, W = im.shape[:2]; seen = None
    if outline:
        p = np.clip(np.asarray(outline, float).reshape(-1, 2), 0, 1); size = np.ptp(p, 0); q = np.roll(p, -1, 0)
        area = abs((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum()) / 2
        if area > .8 or area > .88 * size[0] * size[1] > 0 and size.min() > .04:       # a box, or the whole photo: that is not a head
            raise ValueError('That is a box, not your head. Follow the edge of your hair, face and chin.')
    if not outline:                                                         # (a phone photo can lie on its side: macOS gets the upright one)
        up = os.path.join(tmp, 'upright.png'); save(np.dstack([im, np.full((H, W), 255, np.uint8)]), up); seen = look(up, tmp) or cut(up, im, tmp)
    if outline:
        p = np.clip(np.asarray(outline, float).reshape(-1, 2), 0, 1) * [W, H]
        if len(p) < 8 or np.ptp(p[:, 0]) < W * .04 or np.ptp(p[:, 1]) < H * .04:
            raise ValueError('Draw all the way round your head.')
        mask = blur(inside(rounder(p), W, H), max(W, H) / 900); low = p[p[:, 1] > p[:, 1].max() - np.ptp(p[:, 1]) * .1]
        chin, wide = low[:, 1].max(), np.ptp(p[:, 0]) * .72; cx = np.clip((low[:, 0].min() + low[:, 0].max()) / 2, *(p[:, 0].min() + np.ptp(p[:, 0]) * np.array([.35, .65])));       # (the chin: not one stray point)
        cy = p[:, 1].min() + np.ptp(p[:, 1]) * .68
    elif seen:
        a = alpha(seen[0]); jaw = seen[1] * [W, H]
        if a.shape != (H, W):
            a = a[np.minimum(np.arange(H) * a.shape[0] // H, a.shape[0] - 1)][:, np.minimum(np.arange(W) * a.shape[1] // W, a.shape[1] - 1)]
        if jaw[0, 0] > jaw[-1, 0]:
            jaw = jaw[::-1]
        mid, wide, eye, chin = jaw[:, 0].mean(), jaw[-1, 0] - jaw[0, 0], (jaw[0, 1] + jaw[-1, 1]) / 2, jaw[:, 1].max()
        ear = eye + (chin - eye) * .52
        mask = np.maximum(inside((jaw - [mid, eye]) * [1, 1.03] + [mid, eye], W, H), inside([(mid - wide * .62, eye - 2), (mid + wide * .62, eye - 2), (mid + wide * .5, ear), (mid - wide * .5, ear)], W, H))
        mask[:max(int(eye), 0)] = 1                                       # everything above the eyes is hair
        mask = np.minimum(blur(mask, max(W, H) / 900), a); cx = jaw[jaw[:, 1].argmax(), 0]; cy = eye + (chin - eye) * .45
    else:
        return None
    ys, xs = np.where(mask > .3)
    if len(ys) < 400:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgb = np.clip((im[y0:y1, x0:x1] / 255.) ** .9 * 255 * 1.02, 0, 255); m = mask[y0:y1, x0:x1]
    k = max((y1 - y0) / 760, (x1 - x0) / 700); nh, nw = int((y1 - y0) / k), int((x1 - x0) / k)
    tmpf = os.path.join(tmp, 'head.png'); save(np.dstack([rgb, m * 255]), tmpf)
    r = subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', tmpf, '-vf', f'scale={nw}:{nh}:flags=lanczos,format=rgba', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    q = np.zeros((nh + 52, nw + 52, 4), np.float32); q[26:-26, 26:-26] = np.frombuffer(r, np.uint8).reshape(nh, nw, 4)
    solid = (q[..., 3] > 90).astype(np.float32); edge = solid.copy()          # the white paper round it
    for d in range(48):
        dx, dy = int(round(12 * np.cos(d * np.pi / 24))), int(round(12 * np.sin(d * np.pi / 24))); edge = np.maximum(edge, np.roll(solid, (dy, dx), (0, 1)))
    edge = np.clip((blur(edge, 2) - .4) * 5, 0, 1); a = q[..., 3:] / 255
    save(np.dstack([q[..., :3] * a + 255 * (1 - a), np.maximum(edge, a[..., 0]) * 255]), out)
    s, c = int(wide * .08) + 2, im[max(int(cy) - 200, 0):int(cy) + 200]
    skin = np.median(np.concatenate([im[max(int(cy) - s, 0):int(cy) + s, max(int(cx + sd * wide * .2) - s, 0):int(cx + sd * wide * .2) + s].reshape(-1, 3) for sd in (-1, 1)]), 0)
    skin = np.clip((skin / 255.) ** .85 * 255, 60, 245)
    return {'src': 'assets/' + os.path.basename(out), 'chin': [round(float((cx - x0) / k + 26) / q.shape[1], 4), round(float((chin - y0) / k + 26) / q.shape[0], 4)], 'w': round(float(wide / (x1 - x0)), 3),
            'size': [q.shape[1], q.shape[0]], 'skin': '#%02x%02x%02x' % tuple(int(v) for v in skin)}


# ---------------------------------------------------------------- the sound: a small tune and paper-and-glass sounds, all made here

def note(k):
    return 440 * 2 ** ((k - 69) / 12)


def _t(d):
    return np.arange(int(d * SR)) / SR


def made_sounds():
    """name -> mono sound. Your own go in ~/.reelfx/sounds/meet/<name>.mp3 or .wav and are used instead."""
    g = np.random.default_rng(11); ring = lambda f, d, s: np.sin(2 * np.pi * f * _t(d)) * np.exp(-_t(d) * s); noise = lambda d: g.normal(size=int(d * SR))
    soft = lambda x, n: np.convolve(x, np.ones(n) / n, 'same')
    t = _t(.7); sw = soft(noise(.7), 60) * 5 * np.exp(-((t - .3) / .11) ** 2) + np.sin(2 * np.pi * (60 * t + 160 * t ** 2)) * .8 * np.exp(-((t - .3) / .1) ** 2)
    chime = sum(v * ring(f, .9, s) for f, v, s in ((523.25, 1, 5), (783.99, .7, 6), (1046.5, .45, 8), (2093, .12, 14))); chime[:900] += noise(900 / SR) * np.linspace(.35, 0, 900)
    tick = ring(3600, .16, 45) * .5 + ring(7200, .16, 38) * .5 + np.diff(noise(.16), prepend=0) * np.exp(-_t(.16) * 160) * .35
    t = _t(.3); arrive = np.sin(2 * np.pi * (520 * t + 1500 * t ** 2)) * np.exp(-t * 17) + ring(2768, .3, 24) * .25
    spark = sum(np.pad(ring(f, .35, 13), (int(i * .045 * SR), int((3 - i) * .045 * SR))) * .5 for i, f in enumerate((2793, 3520, 4186, 5588)))
    tap = lambda f, a: np.diff(noise(.03), prepend=0) * np.exp(-_t(.03) * 190) * a + ring(f, .03, 160) * a * .5
    def row(times, f, d):
        o = np.zeros(int(d * SR))
        for i, x in enumerate(times):
            y = tap(f * (1 + g.uniform(-.12, .12)), g.uniform(.6, 1)); a = int(x * SR); o[a:a + len(y)] += y[:len(o) - a]
        return o
    key = np.concatenate([ring(1568, .09, 14), ring(2093, .55, 8)]) + np.pad(ring(3136, .4, 12) * .3, (int(.09 * SR), int(.15 * SR)))[:int(.09 * SR) + int(.55 * SR)]
    t = _t(.26); photo = tap(1900, 1); photo = np.pad(photo, (0, len(t) - len(photo))) + np.roll(np.pad(tap(1300, .8), (0, len(t) - int(.03 * SR))), int(.09 * SR)) + soft(np.pad(noise(.1), (int(.02 * SR), len(t) - int(.12 * SR))), 6) * .12
    return {'swoosh': sw, 'title': chime, 'tick': tick, 'arrive': arrive, 'sparkle': spark, 'type': row(np.cumsum(g.uniform(.07, .13, 9)), 1500, 1.2), 'knob': row([.02, .1, .18, .26, .34], 3600, .5), 'key': key, 'photo': photo}


LOUD = {'swoosh': -22, 'title': -18, 'tick': -25, 'arrive': -23, 'sparkle': -25, 'type': -25, 'knob': -25, 'key': -21, 'photo': -23}      # how loud its loudest moment is, so any file fits in


def sounds():
    out = made_sounds(); mine = os.path.expanduser('~/.reelfx/sounds/meet')
    for k in out:
        f = next((os.path.join(mine, k + e) for e in ('.mp3', '.wav') if os.path.exists(os.path.join(mine, k + e))), None)
        if f:
            x = np.frombuffer(subprocess.run([tool('ffmpeg'), '-v', 'error', '-i', f, '-t', '1.5', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-'], capture_output=True).stdout, '<f4').astype(float)
            if len(x):
                out[k] = x
        x = out[k].copy(); n = min(len(x), 2400); x[-n:] *= np.linspace(1, 0, n); e = np.sqrt(np.convolve(x ** 2, np.ones(2400) / 2400, 'same').max()) + 1e-9
        out[k] = x * min(10 ** (LOUD[k] / 20) / e, .42 / (np.abs(x).max() + 1e-9))
    return out


def tune(sec):
    """Plucked strings, bass, a soft kick and snaps at 112 BPM: C, Am, F, G, and a last chord where the video ends."""
    B = 60 / 112; g = np.random.default_rng(4); o = np.zeros((int((sec + 3) * SR), 2)); have = {}
    def put(x, t, v=1, pan=0):
        i = int(t * SR); x = x[:len(o) - i]; o[i:i + len(x), 0] += x * v * (1 - max(pan, 0)); o[i:i + len(x), 1] += x * v * (1 + min(pan, 0))
    def pluck(k, d=2.2):
        if k not in have:
            n = int(SR / note(k)); buf = np.convolve(g.uniform(-1, 1, n), np.ones(3) / 3, 'same'); x = np.empty(int(d * SR))
            for i in range(0, len(x), n):
                x[i:i + n] = buf[:len(x) - i]; buf = .4985 * (buf + np.roll(buf, 1))
            have[k] = x * np.exp(-_t(d) * 2.2)
        return have[k]
    bass = lambda k, d=.42: (np.sin(2 * np.pi * note(k) * _t(d)) + .25 * np.sin(4 * np.pi * note(k) * _t(d))) * np.exp(-_t(d) * 5) * np.minimum(1, _t(d) * 300)
    t = _t(.22); kick = np.sin(2 * np.pi * (48 * t + 3.4 * (1 - np.exp(-t * 32)))) * np.exp(-t * 17)
    snap = np.diff(np.convolve(g.normal(size=5760), np.ones(5) / 5, 'same'), prepend=0) * np.exp(-_t(.12) * 48) * 2.2; shake = np.diff(g.normal(size=2400), prepend=0) * np.exp(-_t(.05) * 85)
    chords = [([60, 64, 67, 72], 48), ([57, 64, 69, 72], 45), ([57, 60, 65, 69], 41), ([59, 62, 67, 71], 43)]
    tones = [76, 0, 79, 76, 0, 74, 72, 0, 76, 0, 72, 0, 69, 0, 72, 0, 77, 0, 76, 72, 0, 69, 72, 0, 74, 0, 74, 76, 0, 74, 71, 0]
    last = max(int((sec - .95) / B), 4)                         # the beat of the last chord
    for beat in range(last):
        bar, b = divmod(beat, 4); ch, low = chords[bar % 4]; at = beat * B
        for off, v, up in ((0, .3 if b % 2 == 0 else .2, 0), (.54, .2, 1)):
            if b == 2 and not off or beat + off >= last:
                continue
            for j, k in enumerate(ch[::-1] if up else ch):
                put(pluck(k), at + off * B + j * .011, v, (j - 1.5) * .2)
        if bar > 1:
            put(kick, at, .5) if b % 2 == 0 else put(snap, at, .22, .15); put(shake, at, .05, -.3); put(shake, at + .54 * B, .03, -.3)
        if b == 0:
            put(bass(low), at, .42); put(bass(low), at + 2.54 * B, .3)
        if bar and bar % 8 < 6:
            for h in (0, 1):
                k = tones[(bar % 4) * 8 + b * 2 + h]
                if k:
                    put(pluck(k), at + h * B / 2, .26, .2)
    for j, k in enumerate(chords[0][0]):
        put(pluck(k), last * B + j * .03, .35)
    put(bass(48, 1.2), last * B, .5)
    return o[:int(sec * SR)]


def own_sound(f, start, sec):
    """Your song or voice from `start` on, as loud as our tune; silence after its end."""
    r = subprocess.run([tool('ffmpeg'), '-v', 'error', '-ss', f'{start:.2f}', '-i', f, '-t', f'{sec:.3f}', '-vn', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'], capture_output=True).stdout
    x = np.frombuffer(r[:len(r) // 8 * 8], '<f4').reshape(-1, 2).astype(float); n = int(sec * SR)
    if len(x) < SR // 2:
        raise ValueError('Your sound is over before that second. Start it earlier.')
    x = np.pad(x[:n], ((0, max(n - len(x), 0)), (0, 0))); k = min(480, n); x[:k] *= np.linspace(0, 1, k)[:, None]
    return x * .12 / (np.sqrt((x[np.abs(x).max(1) > .003] ** 2).mean()) + 1e-9) if np.abs(x).max() > .003 else x


def sound(sec, cues, music, out, song=None):
    """music: True for our tune. song: your own sound as samples, instead of it."""
    n = int(sec * SR); fx = np.zeros((n, 2)); kit = sounds(); seen = {}
    for t, name in sorted(cues):
        x = kit[name]; k = seen[name] = seen.get(name, -1) + 1
        rise = 1 + .07 * (k % 4) if name in ('tick', 'arrive') else (1, .89, 1.06)[k % 3] if name == 'title' else 1            # not the same sound twice in a row
        x = np.interp(np.arange(0, len(x) - 1, rise), np.arange(len(x)), x)
        i = max(int((t - (.12 if name == 'swoosh' else 0)) * SR), 0); x = x[:n - i]; fx[i:i + len(x)] += x[:, None]
    o = fx * 1.5
    if music or song is not None:
        o += (tune(sec) * .42 if song is None else song) / (1 + np.convolve(np.abs(fx).mean(1), np.ones(3600) / 3600, 'same') * 6)[:, None]
    else:                                                                   # a breath of room, so a pause is not a dead file
        air = np.cumsum(np.random.default_rng(3).normal(size=n)); air -= np.convolve(air, np.ones(2400) / 2400, 'same'); o += (air / air.std() * .0016)[:, None]
    fade = int(.35 * SR); o[-fade:] *= np.linspace(1, 0, fade)[:, None]
    loud = 'loudnorm=I=-14:TP=-1.5:LRA=9' if music or song is not None else 'volume=5dB,alimiter=limit=0.72:level=0'
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', loud, '-ar', str(SR), out], input=o.astype('<f4').tobytes(), check=True)


# ---------------------------------------------------------------- the page and the video

def build(blanks, work):
    """The finished page in `work`, with its sound -> seconds. blanks['faces'] are head() results; 'shot' and 'posts' are files in work/assets."""
    fonts = os.path.join(work, 'assets', 'fonts'); os.makedirs(fonts, exist_ok=True)
    for f in ('LilitaOne-Regular.ttf', 'CaveatBrush-Regular.ttf', 'PlayfairDisplay-Italic.ttf', 'Montserrat.ttf'):
        if not os.path.exists(os.path.join(fonts, f)):
            shutil.copy(f'{PKG}/assets/fonts/{f}', fonts)
    for f in ('engine.js', 'scenes.js'):
        shutil.copy(f'{HERE}/{f}', work)
    b = dict(filled(blanks), faces=blanks.get('faces') or [], shot=blanks.get('shot'), posts=blanks.get('posts') or [])
    b['skin'] = max((_color(f.get('skin'), None) or '' for f in b['faces']), key=lambda c: sum(bytes.fromhex(c[1:])), default='') or None      # the best lit photo
    with open(os.path.join(work, 'blanks.js'), 'w', encoding='utf-8') as f:
        f.write('const BLANKS = ' + json.dumps(b, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', ' ').replace('\u2029', ' ') + ';\n')
    tool('npx')                                                             # (puts a Node that is new enough on the PATH)
    r = subprocess.run([tool('node'), f'{HERE}/cues.js', work], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise RuntimeError('meet: ' + r.stderr.strip()[-300:])
    c = json.loads(r.stdout); own = blanks.get('song') if b['music'] == 'own' else None
    sound(c['length'], c['cues'] if b['sounds'] else [], b['music'] == 'tune', os.path.join(work, 'assets', 'mix.wav'), own_sound(own, b['from'], c['length']) if own else None)
    with open(f'{HERE}/page.html', encoding='utf-8') as f:
        page = f.read().replace('@@LENGTH@@', str(c['length']))
    with open(os.path.join(work, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    with open(os.path.join(work, 'play.html'), 'w', encoding='utf-8') as f:            # the app's preview needs nothing from the internet
        f.write(re.sub(r'<script src="https://[^"]*"></script>\n?', '', page))
    return c['length']


def picture(src, out, most=1200):
    """Your screenshot or photo, at the size the video needs."""
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', src, '-frames:v', '1', '-update', '1', '-vf', f"scale='min(iw,{most})':'min(ih,{most})':force_original_aspect_ratio=decrease", '-q:v', '3', out], check=True)


def render(work, out, draft=False, rate='8M'):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); part = os.path.join(os.path.abspath(work), 'part.mp4')
    npx_hf('render', '.', '-o', part, '--fps', str(FPS), '--quality', 'draft' if draft else 'high', heavy=True, cwd=work)
    big = os.path.join(os.path.abspath(work), 'small.mp4')                                # paper grain makes a big file: the size apps take without squeezing it again
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', part, '-c:v', 'libx264', '-crf', '20', '-preset', 'fast', '-maxrate', rate, '-bufsize', f'{int(rate[:-1]) * 2}M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-c:a', 'aac', '-b:a', '256k', big], check=True)
    os.remove(part); shutil.move(big, out); log('rendered', out)


# ---------------------------------------------------------------- the app's Trending section: one folder per person's video
#   meet.json   what was typed, and the pictures: {"blanks": {...}, "faces": [{"photo": "photos/1.jpg", "head": {...} or null}], "posts": [...], "shot": ...}

BIGGEST = 40 << 20
SOUNDS = ('.mp3', '.m4a', '.wav', '.aac', '.ogg', '.flac', '.mp4', '.mov')      # (a video: its sound)
PICTURES = ('.jpg', '.jpeg', '.png', '.webp', '.heic', '.heif')


def state(d):
    try:
        with open(os.path.join(d, 'meet.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {'blanks': {}, 'faces': [], 'posts': [], 'shot': None}


def keep(d, s):
    os.makedirs(d, exist_ok=True); part = os.path.join(d, 'meet.json.part')
    with open(part, 'w', encoding='utf-8') as f:
        json.dump(s, f, ensure_ascii=False)
    os.replace(part, os.path.join(d, 'meet.json')); return s


def _new(d):
    return str(max([int(m[1]) for x in ('photos', 'meet/assets') if os.path.isdir(os.path.join(d, x)) for f in os.listdir(os.path.join(d, x)) if (m := re.match(r'[a-z]*(\d+)\.', f))] or [0]) + 1)


def add(d, kind, name, data):
    """A picture dropped in the form. A face without a head yet has "head": null: the person draws round it (see trace)."""
    s = state(d); ext = os.path.splitext(name)[1].lower()
    if kind == 'song':
        if ext not in SOUNDS:
            raise ValueError(f'{name} is not a sound reelfx can use. Add an MP3, M4A or WAV.')
        os.makedirs(d, exist_ok=True); raw, out = os.path.join(d, f'song_raw{ext}'), os.path.join(d, 'song.m4a')
        with open(raw, 'wb') as f:
            f.write(data)
        try:
            subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', raw, '-vn', '-t', '3700', '-c:a', 'aac', '-b:a', '256k', out + '.part.m4a'], check=True, capture_output=True); os.replace(out + '.part.m4a', out)
        except subprocess.CalledProcessError:
            raise ValueError(f'There is no sound reelfx can read in {name}.')
        finally:
            for x in (raw, out + '.part.m4a'):
                if os.path.exists(x):
                    os.remove(x)
        s['song'] = name; return keep(d, s)
    if kind not in ('faces', 'posts', 'shot'):
        raise ValueError('unknown kind of picture')
    if ext not in PICTURES:
        raise ValueError(f'{name} is not a picture reelfx can use. Save it as JPG or PNG.')
    if kind in MOST and len(s[kind]) >= MOST[kind]:
        raise ValueError(f'That is the most this video can show ({MOST[kind]}).')
    photos, assets = os.path.join(d, 'photos'), os.path.join(d, 'meet', 'assets')
    os.makedirs(photos, exist_ok=True); os.makedirs(assets, exist_ok=True)
    n = _new(d); raw = os.path.join(photos, f'raw{ext}')
    with open(raw, 'wb') as f:
        f.write(data)
    try:
        if ext in ('.heic', '.heif'):                                       # an iPhone photo: macOS turns it into a JPG
            if not shutil.which('sips'):
                raise ValueError(f'{name} is an iPhone photo this computer cannot open. Save it as JPG.')
            subprocess.run(['sips', '-s', 'format', 'jpeg', raw, '--out', raw + '.jpg'], check=True, capture_output=True); os.replace(raw + '.jpg', raw)
        out = os.path.join(photos, f'{n}.jpg') if kind == 'faces' else os.path.join(assets, f'{kind}{n}.jpg')
        picture(raw, out, 1600 if kind == 'faces' else 1200)
    except subprocess.CalledProcessError:
        raise ValueError(f'{name} is not a picture reelfx can read. Try a JPG or a PNG.')
    finally:
        os.remove(raw)
    if kind == 'faces':
        s['faces'].append({'photo': f'photos/{n}.jpg', 'head': head(out, os.path.join(assets, f'face{n}.png'), photos)})
    elif kind == 'posts':
        s['posts'].append(f'assets/{kind}{n}.jpg')
    else:
        s['shot'] = f'assets/{kind}{n}.jpg'
    return keep(d, s)


def trace(d, i, points):
    """Your own line round the head in photo i."""
    s = state(d); n = _new(d)
    if not 0 <= int(i) < len(s['faces']):
        raise ValueError('That photo is gone. Add it again.')
    f = s['faces'][int(i)]
    if not isinstance(points, list) or len(points) > 5000:
        raise ValueError('Draw all the way round your head.')
    h = head(os.path.join(d, f['photo']), os.path.join(d, 'meet', 'assets', f'face{n}.png'), os.path.join(d, 'photos'), points)
    if not h:
        raise ValueError('Draw all the way round your head.')
    f['head'] = h; return keep(d, s)


def drop(d, kind, i):
    s = state(d)
    if kind in ('shot', 'song'):
        s[kind] = None
    elif kind in MOST and 0 <= int(i) < len(s[kind]):
        s[kind].pop(int(i))
    return keep(d, s)


def page(d, blanks):
    """The preview, made again with what is typed now -> seconds."""
    blanks = blanks if isinstance(blanks, dict) else {}; s = state(d); s['blanks'] = blanks; keep(d, s)
    return build(dict(blanks, faces=[f['head'] for f in s['faces'] if f.get('head')], posts=s['posts'], shot=s['shot'], song=os.path.join(d, 'song.m4a') if s.get('song') else None), os.path.join(d, 'meet'))


def main(a):
    if a.roles:
        for k, v in roles().items():
            print(f'{k:10} {v["label"]}')
        return
    if a.page:                                                              # the app: its page is built, only the video is missing
        return render(a.page, a.output, a.draft)
    if not a.blanks:
        sys.exit('reelfx: which blanks? reelfx meet me.json -o me.mp4  (see reelfx meet --roles)')
    with open(a.blanks, encoding='utf-8') as f:
        o = json.load(f)
    near = lambda p: os.path.join(os.path.dirname(os.path.abspath(a.blanks)), os.path.expanduser(p))
    work = os.path.abspath(a.work or os.path.splitext(a.blanks)[0] + '_meet'); assets = os.path.join(work, 'assets'); os.makedirs(assets, exist_ok=True)
    faces = []
    for i, p in enumerate((o.get('faces') or [])[:MOST['faces']]):
        p = p if isinstance(p, dict) else {'photo': p}
        h = head(near(p['photo']), os.path.join(assets, f'face{i}.png'), assets, p.get('outline'))
        if not h:
            sys.exit(f'reelfx: no head found in {p["photo"]}. Give it as {{"photo": "...", "outline": [[x, y], ...]}} with points round the head from 0 to 1, or use the app.')
        faces.append(h)
    o['faces'] = faces; posts = []
    for i, p in enumerate((o.get('posts') or [])[:MOST['posts']]):
        picture(near(p), os.path.join(assets, f'post{i}.jpg')); posts.append(f'assets/post{i}.jpg')
    o['posts'] = posts
    if o.get('shot'):
        picture(near(o['shot']), os.path.join(assets, 'shot.jpg')); o['shot'] = 'assets/shot.jpg'
    if o.get('song'):
        o['song'] = near(o['song']); o.setdefault('music', 'own')
    log(f'meet: {build(o, work):.1f} s in {work}')
    if not a.no_render:
        render(work, a.output or os.path.splitext(a.blanks)[0] + '.mp4', a.draft)
