"""Shared pipeline: transcribe -> cut silences -> reframe/normalise -> person cutout (aligned to the cam frames).

Every step caches its output in <work>/build so re-running a look (or trying a new theme) is fast.
All times after cutting are in OUTPUT seconds (the cut timeline)."""
import json, math, os, re, subprocess, wave, array
from .util import FPS, log, run, npx_hf, probe, whisper_model, fresh

PRE, POST, MAXGAP = 0.08, 0.14, 0.32   # padding kept around speech; gaps longer than MAXGAP are cut
FORMATS = {'9:16': (1080, 1920), '16:9': (1920, 1080)}


# ---------------------------------------------------------------- transcription
def transcribe(src, b):
    wav, out = f'{b}/src.wav', f'{b}/words_src.json'
    if not fresh(wav, src):
        run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', '16000', wav])
    if not fresh(out, wav):
        run(['whisper-cli', '-m', whisper_model(), '-f', wav, '-ml', '1', '-sow', '-oj', '-of', f'{b}/whisper', '-np'],
            heavy=True, stdout=subprocess.DEVNULL)
        raw = json.load(open(f'{b}/whisper.json'))['transcription']
        words = []
        for seg in raw:
            txt = seg['text'].strip()
            if not txt or txt.startswith('['):
                continue
            t0, t1 = seg['offsets']['from'] / 1000, seg['offsets']['to'] / 1000
            if not re.search(r'[A-Za-z0-9]', txt) and words:        # bare punctuation -> glue to previous word
                words[-1]['w'] += txt
                continue
            words.append(dict(w=txt, t0=round(t0, 3), t1=round(max(t1, t0 + 0.05), 3)))
        refine(words, loudness(wav))
        json.dump(words, open(out, 'w'), indent=0)
    return json.load(open(out))


def loudness(wav, hop=0.01):
    """RMS in dBFS every 10 ms of a 16 kHz mono wav."""
    w = wave.open(wav)
    x = array.array('h', w.readframes(w.getnframes()))
    n = int(w.getframerate() * hop)
    out = []
    for i in range(0, len(x), n):
        seg = x[i:i + n]
        r = math.sqrt(sum(v * v for v in seg) / max(len(seg), 1)) / 32768
        out.append(20 * math.log10(r + 1e-6))
    return out


def refine(words, db, hop=0.01):
    """Whisper word starts are often early: slide each start to where speech energy actually begins, and store loudness."""
    if not db:
        return
    thr = max(-48, sorted(db)[int(len(db) * 0.9)] - 26)
    for k, w in enumerate(words):
        i = int(w['t0'] / hop)
        lim = min(int((w['t0'] + 0.18) / hop), int(w['t1'] / hop) - 2)
        while i < lim and i < len(db) and db[i] < thr:
            i += 1
        w['t0'] = round(max(i * hop, words[k - 1]['t0'] + 0.04) if k else i * hop, 3)
        span = db[int(w['t0'] / hop):max(int(w['t1'] / hop), int(w['t0'] / hop) + 1)]
        w['db'] = round(max(span) if span else -60, 1)


# ---------------------------------------------------------------- silence cut
def segments(words, dur, cut=True):
    if not cut or not words:
        return [(0.0, round(dur, 3))]
    spans = []
    for w in words:
        a, b = max(0, w['t0'] - PRE), min(dur, w['t1'] + POST)
        if spans and a - spans[-1][1] < MAXGAP - PRE - POST:      # word gap shorter than MAXGAP -> keep it
            spans[-1][1] = max(spans[-1][1], b)
        else:
            spans.append([a, b])
    return [(round(a, 3), round(b, 3)) for a, b in spans if b - a > 0.12]


def cutmap(segs):
    m, o = [], 0.0
    for a, b in segs:
        m.append((a, b, round(o, 3)))
        o += b - a
    return m, round(o, 3)


def to_cut(t, m, total):
    for a, b, o in m:
        if t < a:
            return round(o, 3)
        if t <= b:
            return round(o + t - a, 3)
    return total


# ---------------------------------------------------------------- reframe
def speaker_x(src, b, info):
    """Fraction (0-1) of frame width where the speaker's head/shoulders are, from a 6-frame person-matte probe."""
    out = f'{b}/speaker_x.json'
    if fresh(out, src):
        return json.load(open(out))['x']
    n = 6
    ts = [info['dur'] * (k + 0.5) / n for k in range(n)]
    sel = '+'.join(f'between(t,{t:.2f},{t + 0.04:.2f})' for t in ts)
    run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', f"select='{sel}',scale=-2:360,setpts=N/1/TB", '-r', '1',
         '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', f'{b}/probe.mp4'])
    npx_hf('remove-background', f'{b}/probe.mp4', '-o', f'{b}/probe.webm', heavy=True, stdout=subprocess.DEVNULL)
    import numpy as np
    w = round(360 * info['w'] / info['h'] / 2) * 2
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-c:v', 'libvpx-vp9', '-i', f'{b}/probe.webm', '-vf', f'scale={w}:360,format=rgba',
                          '-f', 'rawvideo', '-'], capture_output=True).stdout
    A = np.frombuffer(raw, np.uint8).reshape(-1, 360, w, 4)[..., 3].astype(np.float32) / 255
    xs = []
    for a in A:
        rows = np.where(a.sum(axis=1) > 3)[0]
        if len(rows) == 0:
            continue
        top = a[rows[0]:rows[0] + max(8, int((rows[-1] - rows[0]) * 0.35))]   # head + shoulders
        col = top.sum(axis=0)
        xs.append(float((col * np.arange(w)).sum() / col.sum()) / w)
    x = float(np.median(xs)) if xs else 0.5
    json.dump({'x': x, 'samples': xs}, open(out, 'w'))
    log(f'speaker centred at {x:.2f} of frame width')
    return x


# ---------------------------------------------------------------- cam render
def render_cam(src, b, assets, info, segs, W, H, cx):
    out = f'{assets}/cam.mp4'
    key = f'{b}/cam.key'
    sig = json.dumps([segs, W, H, round(cx, 3)])
    if os.path.exists(out) and os.path.exists(key) and open(key).read() == sig and fresh(out, src):
        return out
    sw, sh = info['w'], info['h']
    full = f'{b}/cam_full.mp4'
    if sw / sh > W / H + 0.01:                       # source wider than target -> crop around the speaker
        fh = min(sh, 1080) // 2 * 2; fw = int(sw * fh / sh) // 2 * 2
        cw = int(fh * W / H) // 2 * 2
        x = int(min(max(cx * fw - cw / 2, 0), fw - cw)) // 2 * 2
        geo = f'crop={cw}:{fh}:{x}:0,scale={W}:{H}:flags=lanczos'
        pre = f'scale={fw}:{fh}:flags=lanczos,fps={FPS},setsar=1,format=yuv420p,split[vf][vs];[vs]'
        # the person matte is cut on this full frame (segmentation is much cleaner with the whole scene in view)
        open(f'{b}/matte_geo.txt', 'w').write(geo)
    else:
        geo = f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}'
        pre = None
        if os.path.exists(f'{b}/matte_geo.txt'):
            os.remove(f'{b}/matte_geo.txt')
    fc, cat = [], ''
    for i, (a, bb) in enumerate(segs):
        d = bb - a
        fc.append(f'[0:v]trim={a}:{bb},setpts=PTS-STARTPTS[v{i}]')
        fc.append(f'[0:a]atrim={a}:{bb},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(d - 0.015, 0):.3f}:d=0.015[a{i}]')
        cat += f'[v{i}][a{i}]'
    fc.append(f'{cat}concat=n={len(segs)}:v=1:a=1[vc][a]')
    if pre:
        fc.append(f'[vc]{pre}{geo},setsar=1,format=yuv420p[v]')
    else:
        fc.append(f'[vc]{geo},fps={FPS},setsar=1,format=yuv420p[v]')
    enc = ['-c:v', 'libx264', '-crf', '15', '-preset', 'medium']
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]',
           *enc, '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', out]
    if pre:
        cmd += ['-map', '[vf]', *enc, '-an', full]
    run(cmd)
    open(key, 'w').write(sig)
    return out


# ---------------------------------------------------------------- cutout + frame alignment
def cutout(b, assets, W, H):
    cam, raw, out = f'{assets}/cam.mp4', f'{b}/cutout_raw.webm', f'{assets}/cutout.webm'
    geo = f'scale={W}:{H}'
    if os.path.exists(f'{b}/matte_geo.txt'):          # reframed: matte the full frame, then crop it like the cam
        cam, geo = f'{b}/cam_full.mp4', open(f'{b}/matte_geo.txt').read()
    if not fresh(raw, cam):
        npx_hf('remove-background', cam, '-o', raw, '--quality', 'balanced', heavy=True)
    if not fresh(out, raw):
        align(cam, raw, out, W, H, geo)
    return out


def align(cam, raw, out, W, H, geo):
    """remove-background can drop/duplicate frames, so the matte drifts behind the cam (looks like a shaky head).
    Pair every cam frame with its best-matching cutout frame (smoothed, monotonic) and re-encode at constant 30 fps."""
    import numpy as np
    pi = probe(cam)
    sw, sh = (68, 120) if pi['h'] > pi['w'] else (120, 68)

    def dec(pre, f):
        r = subprocess.run(['ffmpeg', '-v', 'error'] + pre + ['-i', f, '-vsync', 'passthrough', '-vf', f'scale={sw}:{sh},format=rgba',
                            '-f', 'rawvideo', '-'], capture_output=True).stdout
        return np.frombuffer(r, np.uint8).reshape(-1, sh, sw, 4)
    camf, cutf = dec([], cam), dec(['-c:v', 'libvpx-vp9'], raw)
    mp = []
    for i in range(len(camf)):
        best = None
        c = camf[i][..., :3].astype(np.float32)
        for j in range(max(0, i - 3), min(len(cutf), i + 9)):
            a = cutf[j][..., 3:].astype(np.float32) / 255
            e = float((np.abs(cutf[j][..., :3].astype(np.float32) - c) * a).sum() / (a.sum() + 1))
            if best is None or e < best[0]:
                best = (e, j)
        mp.append(best[1] if best else min(i, len(cutf) - 1))
    off = np.array([j - i for i, j in enumerate(mp)])
    sm = np.maximum.accumulate(np.array([int(np.median(off[max(0, i - 6):i + 7])) for i in range(len(off))]))
    src = [min(i + o, len(cutf) - 1) for i, o in enumerate(sm)]
    log(f'cutout alignment: {len(camf)} cam frames, {len(cutf)} matte frames, max offset {int(sm.max()) if len(sm) else 0}')
    fs = W * H * 4
    d = subprocess.Popen(['ffmpeg', '-v', 'error', '-c:v', 'libvpx-vp9', '-i', raw, '-vsync', 'passthrough', '-vf', geo,
                          '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], stdout=subprocess.PIPE)
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '8M', '-auto-alt-ref', '0', '-row-mt', '1',
                          '-deadline', 'good', '-cpu-used', '5', out], stdin=subprocess.PIPE)
    k, cur = -1, None
    for want in src:
        while k < want:
            fr = d.stdout.read(fs)
            if len(fr) < fs:
                break
            cur, k = keep_body(fr, W, H), k + 1
        e.stdin.write(cur)
    e.stdin.close(); e.wait(); d.kill()


def keep_body(frame, W, H, s=8):
    """Drop matte blobs not connected to the bottom edge (posters, people in artwork, lamps the model grabbed)."""
    import numpy as np
    f = np.frombuffer(frame, np.uint8).reshape(H, W, 4)
    a = f[..., 3].reshape(H // s, s, W // s, s).max(axis=(1, 3)) > 40
    seed = np.zeros_like(a); seed[-1] = a[-1]
    if not seed.any():
        return frame
    while True:
        g = seed.copy()
        g[1:] |= seed[:-1]; g[:-1] |= seed[1:]; g[:, 1:] |= seed[:, :-1]; g[:, :-1] |= seed[:, 1:]
        g &= a
        if (g == seed).all():
            break
        seed = g
    if seed.sum() == a.sum():
        return frame
    for _ in range(2):                                  # small margin so hair edges survive
        g = seed.copy(); g[1:] |= seed[:-1]; g[:-1] |= seed[1:]; g[:, 1:] |= seed[:, :-1]; g[:, :-1] |= seed[:, 1:]; seed = g
    m = np.repeat(np.repeat(seed, s, axis=0), s, axis=1)
    out = f.copy(); out[..., 3] = out[..., 3] * m
    return out.tobytes()


def alpha_at(path, t, W, H, scale=8):
    """Person matte at time t (low-res numpy array 0-1), used to place effects next to the head."""
    import numpy as np
    w, h = W // scale, H // scale
    r = subprocess.run(['ffmpeg', '-v', 'error', '-c:v', 'libvpx-vp9', '-ss', f'{t:.3f}', '-i', path, '-frames:v', '1',
                        '-vf', f'scale={w}:{h},format=rgba', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(h, w, 4)[..., 3].astype(np.float32) / 255, scale


# ---------------------------------------------------------------- entry point
def prepare(src, work, fmt='9:16', cut=True, cut_person=True, start=None, end=None):
    src = os.path.abspath(src)
    b, assets = f'{work}/build', f'{work}/assets'
    os.makedirs(b, exist_ok=True); os.makedirs(assets, exist_ok=True)
    if start is not None or end is not None:            # work on a sub-range of the source
        trimmed, key = f'{b}/src_trim.mp4', f'{b}/src_trim.key'
        sig = json.dumps([src, start, end])
        if not (fresh(trimmed, src) and os.path.exists(key) and open(key).read() == sig):
            a = ['-ss', str(start or 0)] + (['-to', str(end)] if end is not None else [])
            run(['ffmpeg', '-v', 'error', '-y', *a, '-i', src, '-c:v', 'libx264', '-crf', '12', '-preset', 'fast',
                 '-c:a', 'aac', '-b:a', '256k', trimmed])
            open(key, 'w').write(sig)
        src = trimmed
    info = probe(src)
    if fmt == 'source':
        fmt = '9:16' if info['h'] >= info['w'] else '16:9'
    W, H = FORMATS[fmt]
    words = transcribe(src, b) if info['audio'] else []
    segs = segments(words, info['dur'], cut)
    m, dur = cutmap(segs)
    cx = speaker_x(src, b, info) if info['w'] / info['h'] > W / H + 0.01 else 0.5
    render_cam(src, b, assets, info, segs, W, H, cx)
    cw = []
    for w in words:
        t0, t1 = to_cut(w['t0'], m, dur), to_cut(w['t1'], m, dur)
        if t1 - t0 > 0.02:
            cw.append(dict(w=w['w'], t0=t0, t1=t1, db=w.get('db', -30)))
    json.dump(dict(segments=m, duration=dur, W=W, H=H, words=cw), open(f'{b}/timeline.json', 'w'), indent=0)
    log(f'{fmt} {W}x{H}: {info["dur"]:.1f}s -> {dur:.1f}s after silence cut, {len(cw)} words')
    if cut_person:
        cutout(b, assets, W, H)
    return dict(W=W, H=H, dur=dur, words=cw, work=work, assets=assets, build=b)
