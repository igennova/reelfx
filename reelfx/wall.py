"""Memory wall: your clips float round you as cards while the camera slowly moves in; they leave one by one, until only you and your words are left.
No talking, no AI, nothing leaves this computer.

  reelfx wall ME.mp4 CLIPS... --word 2026 --line "THANK YOU" -o out.mp4      ME.mp4: you at a desk (or anywhere), the camera standing still
                                                                             CLIPS: 10 to 30 videos and photos, or a folder of them

The app's Trending section fills in the same things with a form. How it moves: the camera's distance d goes from 1 to END at the same speed all the way, with
a soft stop. A card at depth z (0 = the room's back wall, 1 = the camera) is (1 - z) / (d - z) times as big, and that much further from the point P the camera
moves toward. z is worked out from the moment the card has to be out of the picture. Because z is never under 0, a card moves outward at least as fast as the
room grows: what does not cover you at the start never does."""
import hashlib, json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from . import meet
from .util import FPS, PKG, log, npx_hf, probe, tool

HERE = f'{PKG}/trending/wall'
VIDEO = ('.mp4', '.mov', '.m4v', '.webm', '.mkv', '.avi')
SHAPES = {'4:5': (1080, 1350), '16:9': (1920, 1080), '9:16': (1080, 1920)}
SECONDS = (10, 15, 20)
MOST = 40                                                                   # clips
LONG = {'word': 18, 'line': 30}
SIZES = {'s': .78, 'm': 1, 'l': 1.3}
END, STOP, SOFT = .66, 12.4 / 15, 1.8 / 15                                  # how near the camera gets; when it stands still, and how long it takes to stop (parts of the video)
OUT = (7 / 15, 11.5 / 15)                                                   # the first and the last card leave
ROOM = .2                                                                   # so much may be added on each side of a clip that has no room for cards
CARDS = {'4:5': (.38, .37, .36, .36, .35, .34, .33, .30, .30, .30, .29, .28, .24, .24), '16:9': (.22, .22, .21, .21, .20, .19, .18, .17, .17, .17, .165, .165, .16),
         '9:16': (.46, .44, .42, .42, .40, .40, .38, .36, .36, .34, .34, .32, .30, .30)}
WIDE, TALL = (800, 450), (540, 676)                                         # a card's own pixels
MUTED = "curves=master='0/0.02 0.5/0.47 1/0.84',eq=saturation=0.88,colorbalance=rs=.03:bs=.05:rh=.03:bh=-.02"      # clips from everywhere, one look


def ff(*a, **kw):
    return subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', *map(str, a)], check=True, **kw)


# ---------------------------------------------------------------- what you drop in

def find(picture, tmp):
    """Where the person is -> [x0, y0, x1, y1] from 0 to 1, or None. From the front or from behind: macOS itself, else the cutout model."""
    out = os.path.join(tmp, 'who.png'); a = None
    if sys.platform == 'darwin' and os.environ.get('REELFX_NO_VISION') != '1':
        try:
            subprocess.run(['osascript', '-l', 'JavaScript', f'{PKG}/fx/who.js', picture, out], check=True, capture_output=True, timeout=60); a = meet.pixels(out)[..., 0] / 255
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    at = body(a) if a is not None else None
    if at:
        return at
    try:
        npx_hf('remove-background', picture, '-o', out, heavy=True, stdout=subprocess.DEVNULL); return body(meet.alpha(out))
    except (OSError, subprocess.SubprocessError, SystemExit, TypeError):
        return None


def body(a):
    """The box round what is white, without stray specks; None when that is next to nothing, or everything."""
    m = a > .4; share = m.mean()
    if not .004 < share < .85:
        return None
    out = []
    for line in (m.sum(0), m.sum(1)):
        c = np.cumsum(line) / line.sum(); out.append((float(np.searchsorted(c, .01) / len(c)), float((np.searchsorted(c, .99) + 1) / len(c))))
    (x0, x1), (y0, y1) = out
    if x1 - x0 < .02 or y1 - y0 < .04:
        return None
    side = (x1 - x0) * .15                                                  # a little air on both sides
    return [round(min(max(v, 0), 1), 4) for v in (x0 - side, y0 - .02, x1 + side, y1)]


def main_clip(src, d):
    """Your main clip -> d/main.mp4 (upright, 30 a second, long enough for every length) and what the page has to know."""
    i = probe(src); k = min(2560 / max(i['w'], i['h']), 1); w, h = (int(round(v * k / 2) * 2) for v in (i['w'], i['h'])); need = max(SECONDS) + .5
    if min(w, h) < 200 or i['dur'] < 1:
        raise ValueError('Your main clip is too small or too short. Use one of at least a few seconds.')
    part = os.path.join(d, 'main.part.mp4'); enc = ['-an', '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-pix_fmt', 'yuv420p']
    ff('-i', src, '-map', '0:v:0', '-t', need, '-vf', f'fps={FPS},scale={w}:{h},setsar=1', *enc, part)
    if i['dur'] < need:                                                     # shorter than the video: it plays on backwards, then forwards again; the camera stands still, so nobody sees it
        tmp = os.path.join(d, 'frames'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
        try:
            ff('-i', part, '-q:v', '2', os.path.join(tmp, '%05d.jpg')); fs = sorted(os.listdir(tmp)); order = (fs + fs[-2:0:-1]) or fs
            p = subprocess.Popen([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', str(FPS), '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv', *enc, part], stdin=subprocess.PIPE)
            for n in range(int(need * FPS)):
                with open(os.path.join(tmp, order[n % len(order)]), 'rb') as f:
                    p.stdin.write(f.read())
            p.stdin.close()
            if p.wait():
                raise ValueError('Your main clip cannot be read.')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    still = os.path.join(d, 'main.png')
    ff('-i', part, '-frames:v', 1, '-update', 1, '-vf', "scale='min(iw,1280)':-2", still); box = find(still, d)
    ff('-i', still, '-q:v', 3, os.path.join(d, 'main.part.jpg')); v = hashlib.md5()
    with open(part, 'rb') as f:
        while b := f.read(1 << 20):
            v.update(b)
    os.replace(part, os.path.join(d, 'main.mp4')); os.replace(os.path.join(d, 'main.part.jpg'), os.path.join(d, 'main.jpg'))      # (only now: when something went wrong, the clip from before is still there)
    for f in (still, os.path.join(d, 'who.png')):
        if os.path.exists(f):
            os.remove(f)
    return dict(w=w, h=h, box=box, v=v.hexdigest()[:10])


def card_clip(src, out, still):
    """A clip or a photo -> a light card-sized copy at `out` (.mp4, and .jpg to show in the form) -> what the page has to know."""
    if still:
        h, w = meet.pixels(src).shape[:2]; dur = 4
    else:
        i = probe(src); w, h, dur = i['w'], i['h'], min(i['dur'], 60)
    tall = h > w * 1.05; W, H = TALL if tall else WIDE
    ff(*(['-loop', 1, '-framerate', FPS, '-t', 4] if still else ['-t', 60]), '-i', src, '-map', '0:v:0', '-an', '-vf', f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,{MUTED}',
       '-c:v', 'libx264', '-crf', 18, '-preset', 'veryfast', '-g', FPS // 2, '-pix_fmt', 'yuv420p', out)
    ff('-ss', min(dur / 3, 1), '-i', out, '-frames:v', 1, '-update', 1, '-vf', 'scale=240:-2', '-q:v', 4, out[:-4] + '.jpg')
    return dict(tall=tall, dur=round(probe(out)['dur'], 2), still=still)


# ---------------------------------------------------------------- where everything goes. Screen units: 1 = the picture's width, 0, 0 = its middle

def distance(p):
    """How far the camera is at part p of the video: 1 -> END."""
    s = min(p, STOP)
    if s > STOP - SOFT:
        u = (s - STOP + SOFT) / SOFT; s = STOP - SOFT + SOFT * (u - u * u / 2)
    return END ** (s / (STOP - SOFT / 2))


def window(shape, w, h, box):
    """What of the clip (w x h) fills the picture at the start: middle and size in the clip's pixels, reaching past its edges when you would fill too much of it."""
    W, H = SHAPES[shape]; ar = W / H; bw, bh = (box[2] - box[0]) * w, (box[3] - box[1]) * h
    most = min(w * (1 + 2 * ROOM), h * (1 + 2 * ROOM) * ar); inside = min(w, h * ar)
    vw = min(max(bw / .44, bh * ar / .46, inside * .85), most); vh = vw / ar
    def middle(c, v, full):                                                 # you in the middle, as far as the clip goes
        free = max(full - v, 0) / 2; over = max(v - full, 0) / 2
        return float(np.clip(c, full / 2 - free, full / 2 + free)) if not over else float(np.clip(c, full / 2 - (full * ROOM - over), full / 2 + (full * ROOM - over)))
    return middle((box[0] + box[2]) / 2 * w, vw, w), middle((box[1] + box[3]) / 2 * h, vh, h), vw, vh


def growth(x, y, w, h, P, HH):
    """How much bigger a card has to get until it is out of the picture, whichever side is nearest."""
    a = [(e - s * p) / v for q, p, half, e in ((x, P[0], w / 2, .5), (y, P[1], h / 2, HH)) for s in (1, -1) if (v := s * (q - p) - half * 1.12) > 1e-3]
    return max(1.05, min(a)) if a else 99


def layout(shape, main, clips, o):
    """-> dict for the page: the room's window, the point the camera moves toward, the words and the cards (far to near)."""
    W, H = SHAPES[shape]; HH = H / W / 2; rng = np.random.default_rng(o['seed']); box = o['box'] or main['box'] or [.3, .25, .7, 1]
    cx, cy, vw, vh = window(shape, main['w'], main['h'], box); at = lambda x, y: ((x * main['w'] - cx) / vw, (y * main['h'] - cy) / vw)
    free = np.array([*at(box[0], box[1]), *at(box[2], box[3])]); mid = [(free[0] + free[2]) / 2, (free[1] + free[3]) / 2]
    sx, sy = at(*o['spot']) if o['spot'] else (mid[0], free[1] + (min(free[3], HH) - free[1]) * .64)
    fs = {'4:5': .088, '16:9': .054, '9:16': .096}[shape] * SIZES[o['size']]; wide = {'4:5': .6, '16:9': .5, '9:16': .7}[shape]
    ww = min(max(len(o['word']) * .78 * fs, len(o['line']) * .78 * fs * .4), wide); hh = fs * (1 if o['line'] else .55)      # the words keep their place free too
    P = [float(np.clip(mid[0], -.3, .3)), float(np.clip(mid[1], -HH * .6, HH * .6))]
    P = [float(np.clip(P[0], free[0], free[2])), float(np.clip(P[1], free[1], free[3]))]
    # the words: on you, and whole in the picture when the camera is near
    big = 1 + .75 * (1 / END - 1); half = min(ww * big / 2, .46); near = lambda v, p: p + (v - p) / END
    ex = float(np.clip(near(sx, P[0]), -.5 + .04 + half, .5 - .04 - half)); ey = float(np.clip(near(sy, P[1]), -HH * .92 + fs * big / 2, HH * .92 - hh * big))
    sx, sy = P[0] + (ex - P[0]) * END, P[1] + (ey - P[1]) * END
    keep = np.array([min(free[0], sx - ww / 2), min(free[1], sy - fs * .5), max(free[2], sx + ww / 2), min(max(free[3], sy + hh), HH + .2)]) if o['word'] or o['line'] else free
    # the cards: big ones first, each where it covers most of what is still empty, never over you
    gx, gy = np.meshgrid(np.linspace(-.5, .5, 60), np.linspace(-HH, HH, max(int(120 * HH), 8))); empty = ~((gx > keep[0]) & (gx < keep[2]) & (gy > keep[1]) & (gy < keep[3])); cards = []
    share = np.mean([c['tall'] for c in clips]) if clips else 0; n = len(CARDS[shape]); many = int(round(share * n)); many = min(max(many, 1), n - 1) if 0 < share < 1 else many; tall = set(rng.permutation(n)[:many].tolist()); gap = .012
    for i, size in enumerate(CARDS[shape]):
        best = None
        for shrink in (1, .85, .7, .55):
            w = size * shrink * rng.uniform(.95, 1.05) * (.8 if i in tall else 1); h = w * (TALL[1] / TALL[0] if i in tall else WIDE[1] / WIDE[0])
            x = rng.uniform(-.5 - w * .15, .5 + w * .15, 500); y = rng.uniform(-HH - h * .15, HH + h * .15, 500)
            ok = (x + w / 2 + gap < keep[0]) | (x - w / 2 - gap > keep[2]) | (y + h / 2 + gap < keep[1]) | (y - h / 2 - gap > keep[3])
            for c in cards:                                                 # they overlap, but no card hides another
                ox = np.clip(np.minimum(x + w / 2, c['x'] + c['w'] / 2) - np.maximum(x - w / 2, c['x'] - c['w'] / 2), 0, None); oy = np.clip(np.minimum(y + h / 2, c['y'] + c['h'] / 2) - np.maximum(y - h / 2, c['y'] - c['h'] / 2), 0, None)
                ok &= ox * oy < .38 * min(w * h, c['w'] * c['h'])
            for a, b in zip(x[ok], y[ok]):
                s = (empty & (abs(gx - a) < w / 2) & (abs(gy - b) < h / 2)).sum() / empty.size + rng.uniform(0, .004)
                if best is None or s > best[0]:
                    best = s, float(a), float(b), float(w), float(h)
            if best and best[0] > .004:
                break
        if not best or best[0] <= .004:
            continue                                                        # no place left
        _, x, y, w, h = best; empty &= ~((abs(gx - x) < w / 2) & (abs(gy - y) < h / 2)); cards.append(dict(x=x, y=y, w=w, h=h, tall=i in tall, k=growth(x, y, w, h, P, HH)))
    cards.sort(key=lambda c: c['k'])
    for i, c in enumerate(cards):                                           # those at the edge leave first
        d = distance(OUT[0] + (OUT[1] - OUT[0]) * (i / max(len(cards) - 1, 1)) ** .8); c['z'] = float(np.clip((c['k'] * d - 1) / (c['k'] - 1), 0, END - .03))
        c['gone'] = next((p for p in np.arange(0, 1.001, .002) if (1 - c['z']) / (distance(p) - c['z']) >= c['k']), 1.)
    cards.sort(key=lambda c: c['z'])
    return dict(shape=shape, W=W, H=H, sec=o['seconds'], room=dict(cx=cx, cy=cy, vw=vw, vh=vh), P=P, keep=[float(v) for v in keep], cards=cards, end=END, stop=STOP, soft=SOFT,
                text=dict(word=o['word'], line=o['line'], x0=sx, y0=sy, x1=ex, y1=ey, fs=fs, ex=ex, wide=min(wide, .92 / big)))


def deal(cards, clips, sec, seed):
    """Which clip each card shows when: a new one every 2 to 3 s, all of them used, the same one never on two cards at once if there are enough. Adds 'film': [[clip, from second, frames], ...]"""
    rng = np.random.default_rng(seed + 77); used = {c['n']: 0 for c in clips}; busy = {}; last = {}
    todo = [[0., i] for i in range(len(cards))]
    for c in cards:
        c['film'] = []
    while todo:
        todo.sort(); t, i = todo.pop(0); c = cards[i]; end = min(c['gone'] * sec + .3, sec)
        fits = [k for k in clips if k['tall'] == c['tall']] or clips
        now = lambda k: busy.get(k['n'], -1) > t + .01
        k = min(fits, key=lambda k: (now(k), last.get(i) == k['n'], used[k['n']], rng.random()))
        long = float(rng.uniform(1.4, 3.2) if not t else rng.uniform(2, 3)); long = min(long, max(k['dur'], .8)); left = end - t
        if left - long < .7:
            long = left
        n = max(int(round(long * FPS)), 1); spare = max(k['dur'] - long, 0); turn = used[k['n']]
        c['film'].append([k['n'], round(spare * ((turn * .381966 + .08) % 1), 2), n]); used[k['n']] += 1; busy[k['n']] = t + n / FPS; last[i] = k['n']
        if t + n / FPS < end - .02:
            todo.append([t + n / FPS, i])
    return cards


# ---------------------------------------------------------------- the videos the page plays

def room_film(d, lay, out):
    """The part of the main clip the picture needs, with a soft dark continuation where it reaches past the clip's edges."""
    m = probe(os.path.join(d, 'main.mp4')); r = lay['room']; k = min(1.5 * lay['W'] / r['vw'], 1); W, H = (int(round(r[v] * k / 2) * 2) for v in ('vw', 'vh'))
    x0, y0, x1, y1 = r['cx'] - r['vw'] / 2, r['cy'] - r['vh'] / 2, r['cx'] + r['vw'] / 2, r['cy'] + r['vh'] / 2
    a, b, c, e = (int(round(v)) for v in (max(x0, 0), max(y0, 0), min(x1, m['w']), min(y1, m['h'])))
    l, t = int(round((a - x0) * k)), int(round((b - y0) * k)); w, h = min(int(round((c - a) * k)), W - l), min(int(round((e - b) * k)), H - t); right, low = W - l - w, H - t - h
    enc = ['-t', lay['sec'], '-an', '-c:v', 'libx264', '-crf', 17, '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-g', FPS, out]; vf = f'crop={c - a}:{e - b}:{a}:{b},scale={w}:{h}:flags=bicubic,setsar=1'
    if max(l, t, right, low) < 3:
        return ff('-i', os.path.join(d, 'main.mp4'), '-vf', f'{vf},scale={W}:{H}', *enc)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); s = min(W, H); far = np.max([v for v, there in ((l - x, l), (x - (l + w - 1), right), (t - y, t), (y - (t + h - 1), low)) if there > 2], 0)      # pixels past the nearest edge, under 0 inside
    dark = 1 - np.exp(-(np.clip(far, 0, None) / s / .09) ** 1.6); fade = np.clip(far / (s * .012) + 1, 0, 1); im = np.zeros((H, W, 4), np.float32)
    f1, f2 = out + '.dark.png', out + '.fade.png'; im[..., 3] = dark * 255; meet.save(im, f1); meet.save(np.dstack([np.repeat((fade * 255)[..., None], 3, 2), np.full((H, W), 255)]), f2)
    try:                                                                    # mirrored, blurred, then into the dark
        ff('-i', os.path.join(d, 'main.mp4'), '-loop', 1, '-i', f1, '-loop', 1, '-i', f2, '-filter_complex',
           f'[0:v]{vf},pad={W}:{H}:{l}:{t},fillborders=left={l}:right={right}:top={t}:bottom={low}:mode=mirror,split[a][b];[b]scale=iw/8:ih/8,gblur=sigma=5,scale={W}:{H},format=gbrp[soft];[a]format=gbrp[sharp];[2:v]format=gbrp[m];'
           f'[sharp][soft][m]maskedmerge,format=yuv420p[r];[r][1:v]overlay=shortest=1[v]', '-map', '[v]', *enc)
    finally:
        for f in (f1, f2):
            if os.path.exists(f):
                os.remove(f)


def card_film(d, c, out):
    W, H = TALL if c['tall'] else WIDE; a, f = [], ''
    for i, (n, t, k) in enumerate(c['film']):
        a += ['-ss', t, '-t', k / FPS + .2, '-i', os.path.join(d, 'clips', f'{n}.mp4')]
        f += f'[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration={k / FPS:.3f},trim=end_frame={k},setpts=PTS-STARTPTS[v{i}];'
    ff(*a, '-filter_complex', f + ''.join(f'[v{i}]' for i in range(len(c['film']))) + f'concat=n={len(c["film"])}:v=1[v]', '-map', '[v]', '-r', FPS, '-c:v', 'libx264', '-crf', 18, '-preset', 'veryfast', '-g', FPS // 2, '-pix_fmt', 'yuv420p', out)


def filled(o):
    """What was typed, made safe."""
    o = o if isinstance(o, dict) else {}
    def nums(v, n):
        try:
            v = [float(x) for x in v]; return [min(max(x, 0), 1) for x in v] if len(v) == n and all(np.isfinite(v)) else None
        except (TypeError, ValueError):
            return None
    def num(v, other, low, high):
        try:
            return min(max(float(v), low), high) if np.isfinite(float(v)) else other
        except (TypeError, ValueError):
            return other
    box = nums(o.get('box'), 4)
    if box:
        box = [min(box[0], box[2]), min(box[1], box[3]), max(box[0], box[2]), max(box[1], box[3])]; box = box if box[2] - box[0] > .03 and box[3] - box[1] > .03 else None
    sec = num(o.get('seconds'), 15, 1, 60)
    return dict(word=meet._text(o.get('word'), LONG['word']), line=meet._text(o.get('line'), LONG['line']), shape=o.get('shape') if o.get('shape') in SHAPES else '4:5', seconds=int(min(SECONDS, key=lambda s: abs(s - sec))),
                seed=int(num(o.get('seed'), 0, 0, 1e6)), size=o.get('size') if o.get('size') in SIZES else 'm', box=box, spot=nums(o.get('spot'), 2), music='own' if o.get('music') == 'own' else 'none', **{'from': num(o.get('from'), 0, 0, 3600)})


def build(d, blanks):
    """The finished page in d/wall -> its layout. Only what changed is made again."""
    s = state(d)
    if not s['main']:
        raise ValueError('Add your main clip first: you at your desk, with the camera standing still.')
    if not s['clips']:
        raise ValueError('Add some clips or photos for the cards.')
    o = filled(blanks); lay = layout(o['shape'], s['main'], s['clips'], o); deal(lay['cards'], s['clips'], o['seconds'], o['seed'])
    work = os.path.join(d, 'wall'); assets = os.path.join(work, 'assets'); os.makedirs(assets, exist_ok=True); jobs = []
    name = lambda kind, *what: f'{kind}_{hashlib.md5(json.dumps(what).encode()).hexdigest()[:14]}'
    lay['src'] = 'assets/' + name('room', s['main']['v'], lay['room'], o['shape'], o['seconds']) + '.mp4'; jobs.append((lay['src'], lambda f: room_film(d, lay, f)))
    for c in lay['cards']:
        c['src'] = 'assets/' + name('card', c['film'], c['tall']) + '.mp4'; c['sec'] = round(sum(k for *_, k in c['film']) / FPS, 3); jobs.append((c['src'], lambda f, c=c: card_film(d, c, f)))
    song = os.path.join(d, 'song.m4a') if s.get('song') and o['music'] == 'own' else None
    mix = 'assets/' + name('mix', song and os.path.getmtime(song), o['from'], o['seconds']) + '.wav'
    jobs.append((mix, lambda f: meet.sound(o['seconds'], [], False, f, meet.own_sound(song, o['from'], o['seconds']) if song else None)))
    def make(job):
        out = os.path.join(work, job[0]); base, ext = os.path.splitext(out)
        if not os.path.exists(out):
            job[1](base + '.part' + ext); os.replace(base + '.part' + ext, out)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(make, {j[0]: j for j in jobs}.values()))
    now = {os.path.basename(j[0]) for j in jobs} | {'Montserrat.ttf'}
    for f in sorted((os.path.join(assets, f) for f in os.listdir(assets) if f not in now), key=os.path.getmtime)[:-60]:      # (going back to an earlier shape or shuffle stays quick)
        try:
            os.remove(f)
        except OSError:
            pass
    if not os.path.exists(os.path.join(assets, 'Montserrat.ttf')):
        shutil.copy(f'{PKG}/assets/fonts/Montserrat.ttf', assets)
    shutil.copy(f'{HERE}/wall.js', work)
    with open(os.path.join(work, 'layout.js'), 'w', encoding='utf-8') as f:
        f.write('const WALL = ' + json.dumps({k: v for k, v in lay.items()}, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', ' ').replace('\u2029', ' ') + ';\n')
    clip = lambda i, src, sec, extra='': f'<video id="{i}" class="clip" src="{src}" data-start="0" data-media-start="0" data-duration="{sec}" data-track-index="{extra}" muted playsinline preload="auto"></video>'
    html = f'<div id="room">{clip("roomV", lay["src"], o["seconds"], 1)}</div><div id="dim"></div>\n' + '\n'.join(f'<div class="card" id="c{i}">{clip(f"v{i}", c["src"], min(c["sec"], o["seconds"]), i + 2)}</div>' for i, c in enumerate(lay['cards']))
    with open(f'{HERE}/page.html', encoding='utf-8') as f:
        page = f.read()
    for k, v in {'@@W@@': lay['W'], '@@H@@': lay['H'], '@@LENGTH@@': o['seconds'], '@@FILMS@@': html, '@@MIX@@': mix}.items():
        page = page.replace(k, str(v))
    with open(os.path.join(work, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    with open(os.path.join(work, 'play.html'), 'w', encoding='utf-8') as f:            # the app's preview needs nothing from the internet
        f.write(re.sub(r'<script src="https://[^"]*"></script>\n?', '', page))
    return lay


def copy_for_export(d, to):
    """Only what this video uses: the preview's folder also keeps earlier shuffles."""
    work = os.path.join(d, 'wall'); shutil.copytree(work, to, ignore=shutil.ignore_patterns('assets', 'play.html')); os.makedirs(os.path.join(to, 'assets'))
    with open(os.path.join(work, 'index.html'), encoding='utf-8') as f:
        for a in {*re.findall(r'src="(assets/[^"]+)"', f.read()), 'assets/Montserrat.ttf'}:
            shutil.copy(os.path.join(work, a), os.path.join(to, a))


# ---------------------------------------------------------------- one folder per video
#   wall.json   {"main": {w, h, box, v} or null, "clips": [{n, name, tall, dur, still}], "song": name or null, "blanks": {...}}

def state(d):
    try:
        with open(os.path.join(d, 'wall.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {'main': None, 'clips': [], 'song': None, 'blanks': {}}


def keep(d, s):
    os.makedirs(d, exist_ok=True); part = os.path.join(d, 'wall.json.part')
    with open(part, 'w', encoding='utf-8') as f:
        json.dump(s, f, ensure_ascii=False)
    os.replace(part, os.path.join(d, 'wall.json')); return s


def add(d, kind, name, raw):
    """A file dropped in the form (raw: where it is now; it stays there). kind: main, clip or song."""
    s = state(d); ext = os.path.splitext(name)[1].lower(); os.makedirs(os.path.join(d, 'clips'), exist_ok=True)
    if kind == 'song':
        if ext not in meet.SOUNDS:
            raise ValueError(f'{name} is not a sound reelfx can use. Add an MP3, M4A or WAV.')
        out = os.path.join(d, 'song.m4a')
        try:
            ff('-i', raw, '-vn', '-t', 3700, '-c:a', 'aac', '-b:a', '256k', out + '.part.m4a', capture_output=True); os.replace(out + '.part.m4a', out)
        except subprocess.CalledProcessError:
            raise ValueError(f'There is no sound reelfx can read in {name}.')
        s['song'] = name; return keep(d, s)
    if kind not in ('main', 'clip'):
        raise ValueError('unknown kind of file')
    still = ext in meet.PICTURES
    if kind == 'main' and ext not in VIDEO:
        raise ValueError('The main clip has to be a video (MP4 or MOV): you at your desk, with the camera standing still.')
    if not still and ext not in VIDEO:
        raise ValueError(f'{name} is not a video or a photo reelfx can use.')
    if kind == 'clip' and len(s['clips']) >= MOST:
        raise ValueError(f'That is the most clips one wall can hold ({MOST}).')
    jpg = None
    try:
        if kind == 'main':
            s['main'] = dict(main_clip(raw, d), name=name); s['blanks'] = dict(s.get('blanks') or {}, box=None, spot=None); return keep(d, s)
        if ext in ('.heic', '.heif'):                                       # an iPhone photo: macOS turns it into a JPG
            if not shutil.which('sips'):
                raise ValueError(f'{name} is an iPhone photo this computer cannot open. Save it as JPG.')
            jpg = os.path.join(d, 'heic.jpg'); subprocess.run(['sips', '-s', 'format', 'jpeg', raw, '--out', jpg], check=True, capture_output=True)
        n = s['next'] = s.get('next', 0) + 1; out = os.path.join(d, 'clips', f'{n}.mp4')
        s['clips'].append(dict(n=n, name=name, **card_clip(jpg or raw, out, still))); return keep(d, s)
    except (subprocess.CalledProcessError, StopIteration, KeyError):
        raise ValueError(f'{name} is not a {"photo" if still else "video"} reelfx can read.')
    finally:
        if jpg and os.path.exists(jpg):
            os.remove(jpg)


def drop(d, kind, n):
    s = state(d)
    if kind == 'song':
        s['song'] = None
    elif kind == 'main':
        s['main'] = None
    elif kind == 'clip':
        s['clips'] = [c for c in s['clips'] if c['n'] != n]
        for e in ('.mp4', '.jpg'):
            f = os.path.join(d, 'clips', f'{int(n)}{e}')
            if os.path.exists(f):
                try:
                    os.remove(f)
                except OSError:                                             # (Windows: the form is still showing it)
                    pass
    return keep(d, s)


def page(d, blanks):
    """The preview, made again with what is typed now -> its layout."""
    s = state(d); s['blanks'] = blanks if isinstance(blanks, dict) else {}; keep(d, s); return build(d, s['blanks'])


def main(a):
    if a.page:                                                              # the app: its page is built, only the video is missing
        return meet.render(a.page, a.output, a.draft, '14M')
    files = []
    for f in a.clips:
        f = os.path.expanduser(f); files += [os.path.join(f, x) for x in sorted(os.listdir(f)) if x.lower().endswith(VIDEO + meet.PICTURES)] if os.path.isdir(f) else [f]
    if not a.main or not files:
        sys.exit('reelfx: which clips? reelfx wall ME.mp4 CLIP1.mp4 PHOTO.jpg ... --word 2026 --line "THANK YOU" -o wall.mp4')
    d = os.path.abspath(a.work or os.path.splitext(a.main)[0] + '_wall')
    if os.path.isdir(d) and os.listdir(d):                                  # only a folder this command made is ever emptied, and never one your own files are in
        if not os.path.exists(os.path.join(d, 'wall.json')):
            sys.exit(f'reelfx: {d} has other files in it. Give --work a new folder.')
        inside = os.path.realpath(d) + os.sep
        if any(os.path.realpath(os.path.expanduser(f)).startswith(inside) for f in [a.main, *files, *([a.song] if a.song else [])]):
            sys.exit(f'reelfx: one of your clips is inside the work folder {d}. Give --work another folder.')
        for x in ('clips', 'wall'):
            shutil.rmtree(os.path.join(d, x), ignore_errors=True)
        os.remove(os.path.join(d, 'wall.json'))
    os.makedirs(d, exist_ok=True)
    try:
        for kind, l in (('main', [a.main]), ('clip', files[:MOST]), ('song', [a.song] if a.song else [])):
            for f in l:
                log(f'wall: {kind} {os.path.basename(f)}'); s = add(d, kind, os.path.basename(f), os.path.expanduser(f))
        box = [float(v) for v in a.clear.split(',')] if a.clear else None; spot = [float(v) for v in a.at.split(',')] if a.at else None
        if not s['main']['box'] and not box:
            log('wall: no person found in the main clip. Say where you are with --clear X0,Y0,X1,Y1 (0 to 1)')
        lay = page(d, dict(word=a.word, line=a.line, shape=a.shape, seconds=a.seconds, seed=a.seed, size=a.size, box=box, spot=spot, music='own' if a.song else 'none', **{'from': a.song_from}))
    except ValueError as e:
        sys.exit(f'reelfx: {e}')
    log(f'wall: {len(lay["cards"])} cards, {lay["sec"]} s in {d}')
    if not a.no_render:
        meet.render(os.path.join(d, 'wall'), a.output or os.path.splitext(a.main)[0] + '_wall.mp4', a.draft, '14M')
