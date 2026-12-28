"""Editing one span of a timeline. The source stays intact for undo and redo."""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .merge import frame_size
from .util import FPS, probe, run, tool

REVERSE_BUFFER_BYTES = 320_000_000


def number(value, low, high):
    n = float(value)
    if not math.isfinite(n) or not low <= n <= high:
        raise ValueError(f'Expected a number between {low} and {high}.')
    return n


def settings(o, duration):
    """Only numeric values and fixed filter choices reach ffmpeg."""
    a = number(o['start'], 0, duration)
    freeze = number(o.get('freeze', 0), 0, 30)
    b = a if freeze else number(o['end'], a, duration)
    if not freeze and b - a < 0.099:
        raise ValueError('Select at least 0.1 seconds of video.')
    if freeze and freeze < 0.1:
        raise ValueError('Hold the frame for at least 0.1 seconds.')
    speed = number(o.get('speed', 1), 0.25, 4)
    end = number(o.get('endSpeed', speed), 0.25, 4)
    l, t, r, bottom = [number(o.get(k, 0), 0, 90) for k in ('left', 'top', 'right', 'bottom')]
    if l + r > 90 or t + bottom > 90:
        raise ValueError('Keep at least 10% of each dimension when cropping.')
    rotation = o.get('rotate', 0)
    if rotation not in (0, 90, 180, 270):
        raise ValueError('Use quarter turns to rotate the video.')
    return dict(start=a, end=b, freeze=freeze, speed=speed, endSpeed=end,
                crop=[l, t, r, bottom], scale=number(o.get('scale', 100), 10, 300),
                rotate=rotation, blur=number(o.get('blur', 0), 0, 30),
                **{key: bool(o.get(key)) for key in ('flipX', 'flipY', 'reverse', 'stabilize')})


def elapsed(t, length, speed, end):
    """Integrate 1/speed for a linear ramp across the input frames."""
    if speed == end:
        return t / speed
    slope = (end - speed) / length
    return math.log1p(slope * t / speed) / slope


def timing(cfg):
    a, b = cfg['start'], cfg['end']
    length = b - a
    new = cfg['freeze'] or elapsed(length, length, cfg['speed'], cfg['endSpeed'])
    if new < 0.095:
        raise ValueError('At that speed the clip is too short. Choose a longer range.')
    return dict(start=a, end=b, length=new, speed=cfg['speed'], endSpeed=cfg['endSpeed'], reverse=cfg['reverse'])


def remap(cues, clock):
    """Map subtitles and transcript corrections. A reversed portion changes cue order."""
    a, b, d = clock['start'], clock['end'], clock['length']
    out = []
    def at(t):
        u = b - t if clock['reverse'] else t - a
        return a + elapsed(u, b - a, clock['speed'], clock['endSpeed'])

    for cue in cues:
        l, r = cue['t0'], cue['t1']
        if not clock['reverse'] or a == b:
            # A cue spanning the edit boundary is still one cue. Extend it across a hold.
            left = l if l < a else l + a + d - b if l >= b else at(l)
            right = r if r <= a else r + a + d - b if r > b else at(r)
            out.append(dict(cue, t0=left, t1=right))
            continue
        if l < a:
            out.append(dict(cue, t1=min(a, r)))
        if max(l, a) < min(r, b):
            x, y = sorted((at(max(l, a)), at(min(r, b))))
            out.append(dict(cue, t0=x, t1=y))
        if r > b:
            out.append(dict(cue, t0=max(b, l) + a + d - b, t1=r + a + d - b))
    return sorted((dict(c, t0=round(c['t0'], 3), t1=round(c['t1'], 3))
                   for c in out if c['t1'] - c['t0'] >= 0.01), key=lambda c: c['t0'])


def geometry(cfg, w, h):
    filters = []
    if cfg:
        l, t, r, b = cfg['crop']
        if cfg['stabilize']:
            filters.append('deshake=edge=mirror')
        if any(cfg['crop']):
            filters.append(f'crop=iw*{1-(l+r)/100}:ih*{1-(t+b)/100}:iw*{l/100}:ih*{t/100}')
        filters.extend({0: [], 90: ['transpose=clock'], 180: ['hflip', 'vflip'], 270: ['transpose=cclock']}[cfg['rotate']])
        if cfg['flipX']:
            filters.append('hflip')
        if cfg['flipY']:
            filters.append('vflip')
    scale = cfg['scale'] / 100 if cfg else 1
    # Fit the crop within the existing canvas, then zoom around its centre.
    filters += [f'scale={max(2, round(w*scale/2)*2)}:{max(2, round(h*scale/2)*2)}:force_original_aspect_ratio=decrease:force_divisible_by=2',
                f'crop=min(iw\\,{w}):min(ih\\,{h})', f'pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black', 'setsar=1']
    if cfg and cfg['blur']:
        filters.append(f'gblur=sigma={cfg["blur"]}')
    return filters


def tempo(rate):
    steps = []
    while rate < 0.5:
        steps.append('atempo=0.5')
        rate *= 2
    while rate > 2:
        steps.append('atempo=2')
        rate /= 2
    if abs(rate - 1) > 0.00001:
        steps.append(f'atempo={rate:.9f}')
    return steps


def ramp_chunks(length, speed, end, tolerance=1/120):
    """Source ranges with equal output durations and bounded tempo interpolation error."""
    if speed == end:
        return [(0, length)]
    # For the video clock f, |f''| = |slope| / speed(t)^2. The error of a
    # chord over dx seconds is at most max(|f''|) * dx^2 / 8. Limit the
    # relative speed change per piece, so even the slow end stays in sync.
    slope = (end - speed) / length
    log_ratio = math.log1p((end - speed) / speed)
    count = max(1, math.ceil(abs(log_ratio) / math.log1p(math.sqrt(8 * tolerance * abs(slope)))))
    edges = [0] + [speed * math.expm1(log_ratio * i / count) / slope for i in range(1, count)] + [length]
    return list(zip(edges, edges[1:]))


def audio(fc, i, length, new, cfg):
    speed, end = (cfg['speed'], cfg['endSpeed']) if cfg else (1, 1)
    chain = f'[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad,atrim=duration={length:.8f},asetpts=PTS-STARTPTS'
    if cfg and cfg['reverse']:
        chain += ',areverse'
    if speed != end:
        # Short pitch-preserving tempo changes follow the same clock as the video.
        chunks = ramp_chunks(length, speed, end)
        n = len(chunks)
        fc.append(chain + f',asplit={n}' + ''.join(f'[s{k}]' for k in range(n)))
        for k, (x, y) in enumerate(chunks):
            # atempo can return a few extra or missing samples. Match each
            # boundary to the video clock before concatenating the pieces.
            samples = round(new * (k+1) / n * 48000) - round(new * k / n * 48000)
            part = [f'[s{k}]atrim={x:.8f}:{y:.8f}', 'asetpts=PTS-STARTPTS', *tempo((y-x)*n/new),
                    f'apad=whole_len={samples}', f'atrim=end_sample={samples}', 'asetpts=N/SR/TB']
            fc.append(','.join(part) + f'[p{k}]')
        chain = ''.join(f'[p{k}]' for k in range(n)) + f'concat=n={n}:v=0:a=1'
    else:
        chain = ','.join([chain, *tempo(speed)])
    samples = round(new * 48000)
    fc.append(chain + f',apad=whole_len={samples},atrim=end_sample={samples},asetpts=N/SR/TB[a{i}]')


def reverse_chunks(src, tmp, info, start, length, w, h):
    """Bound reverse's frame buffer for long HD/4K clips by reversing batches on disk."""
    batch = max(0.25, int(REVERSE_BUFFER_BYTES / (w*h*1.5)) / FPS)
    parts = []
    end = length
    while end > 0.0001:
        begin = max(0, end - batch)
        name = f'part{len(parts)}.mkv'
        samples = round(end * 48000) - round(begin * 48000)
        sound = (f'aresample=48000,aformat=channel_layouts=stereo,apad=whole_len={samples},'
                 f'atrim=end_sample={samples},areverse,asetpts=N/SR/TB')
        run(['ffmpeg', '-v', 'error', '-ss', str(start+begin), '-t', str(end-begin), '-i', src,
             '-map', '0:v:0', '-vf', f'scale={w}:{h},fps={FPS},reverse', '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast',
             *(['-map', '0:a:0', '-af', sound, '-c:a', 'pcm_s16le'] if info['audio'] else ['-an']), str(tmp/name)])
        parts.append(f'file {name}\n')
        end = begin
    (tmp/'parts.txt').write_text(''.join(parts))
    dest = str(tmp/'reversed.mkv')
    run(['ffmpeg', '-v', 'error', '-f', 'concat', '-i', str(tmp/'parts.txt'), '-c', 'copy', dest])
    return dest


def filter_args(filters, folder):
    """Use a file for complex ramps that could exceed the OS argument limit."""
    graph = ';'.join(filters)
    if len(graph) < 24000:
        return ['-filter_complex', graph]
    path = Path(folder) / 'filters.txt'
    path.write_text(graph, encoding='utf-8')
    # Older FFmpeg uses a separate option for loading a graph from a file.
    options = subprocess.check_output([tool('ffmpeg'), '-hide_banner', '-h', 'full'], stderr=subprocess.STDOUT)
    return ['-filter_complex_script' if b'-filter_complex_script' in options else '-/filter_complex', str(path)]


def render(src, out, cfg):
    info = probe(src)
    w, h = frame_size(info)
    clock = timing(cfg)
    a, b, duration = cfg['start'], cfg['end'], info['dur']
    spans = [(0, a, None), (a, b, cfg), (b, duration, None)]
    args, fc = [], []
    n = 0
    with tempfile.TemporaryDirectory(dir=os.path.dirname(out)) as folder:
        for x, y, edit in spans:
            if not edit and y-x < 0.5/FPS:
                continue
            freeze = edit and edit['freeze']
            length = y-x
            new = clock['length'] if edit else length
            i = n
            n += 1
            inp = src
            if freeze:
                x = min(x, max(0, duration - 1/max(1, info['fps'])))
            elif edit and edit['reverse'] and length * max(FPS, info['fps']) * info['w'] * info['h'] * 1.5 > 400e6:
                inp = reverse_chunks(src, Path(folder), info, x, length, w, h)
                edit = dict(edit, reverse=False)
                x = 0
            args += ['-ss', f'{x:.8f}', '-t', f'{length if not freeze else 1:.8f}', '-i', inp]
            chain = ['setpts=PTS-STARTPTS', *geometry(edit, w, h), 'format=yuv420p']
            if freeze:
                chain += ['trim=end_frame=1']
            elif edit:
                if edit['reverse']:
                    chain += ['reverse', 'setpts=PTS-STARTPTS']
                speed, end = edit['speed'], edit['endSpeed']
                chain += ['settb=AVTB']
                if end != speed:
                    slope = (end - speed) / length
                    chain += [f'setpts=log(1+T*({slope/speed:.14f}))/({slope:.14f})/TB']
                elif speed != 1:
                    chain += [f'setpts=PTS/{speed}']
            chain += [f'tpad=stop_mode=clone:stop_duration={new:.8f}', f'fps={FPS}', f'trim=duration={new:.8f}', 'setpts=PTS-STARTPTS']
            fc.append(f'[{i}:v]' + ','.join(chain) + f'[v{i}]')
            if not info['audio'] or freeze:
                fc.append(f'anullsrc=r=48000:cl=stereo,atrim=duration={new:.8f},aformat=sample_fmts=fltp[a{i}]')
            else:
                audio(fc, i, length, new, edit)
        fc.append(''.join(f'[v{i}][a{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=1[v][a]')
        run(['ffmpeg', '-v', 'error', '-y', *args, *filter_args(fc, folder), '-map', '[v]', '-map', '[a]',
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', str(FPS),
             '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], heavy=True)
    return clock



def layer_tag(work, clip, index, w, h):
    """Prepare a muted, seekable video layer for Preview and the exported composition."""
    src, offset = clip['src'], max(0, float(clip.get('offset', 0)))
    length = float(clip['t1']) - float(clip['t0'])
    key = (src, os.stat(src).st_mtime_ns, offset, length, FPS)
    name = 'layer-' + hashlib.sha256(repr(key).encode()).hexdigest()[:20] + '.mp4'
    dest = Path(work) / 'assets' / name
    if not dest.exists():
        partial = dest.with_suffix('.part.mp4')
        iw, ih = frame_size(clip)
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(offset), '-i', src, '-t', str(length),
             '-an', '-vf', f'scale={iw}:{ih},fps={FPS},setsar=1', '-c:v', 'libx264', '-crf', '17',
             '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(partial)])
        os.replace(partial, dest)
    scale = min(w / clip['w'], h / clip['h']) * number(clip['size'], 0.05, 1)
    width, height = scale * clip['w'], scale * clip['h']
    x, y = number(clip['x'], 0, 1) * (w - width), number(clip['y'], 0, 1) * (h - height)
    z = 60 + int(number(clip.get('track', 0), 0, 1000))
    return (f'<video id="pip-{index}" class="clip" src="assets/{name}" muted playsinline data-layout-allow-overlap '
            f'data-start="{clip["t0"]:.3f}" data-duration="{length:.3f}" data-media-start="0" data-track-index="{300 + index}" '
            f'style="position:absolute;left:{x:.3f}px;top:{y:.3f}px;width:{width:.3f}px;height:{height:.3f}px;z-index:{z}"></video>')


if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8') as f:
        job = json.load(f)
    render(job['source'], job['output'], job['settings'])
