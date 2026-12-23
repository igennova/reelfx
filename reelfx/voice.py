"""CLEAN VOICE: less room noise, and the same loudness from start to end. Runs here with numpy and ffmpeg: no AI, nothing to download.

  1. the noise is learned from your own pauses (the quietest tenth of the clip) and taken out of every moment, frequency by frequency
     (log-MMSE, the classic method: what is well above the noise stays as it is)
  2. rumble under the voice goes, quiet and loud words come closer together
  3. the loudness is set to -14 LUFS, what Instagram, YouTube and TikTok play at

A steady noise (fan, hiss, hum, traffic far away) goes; other people talking, music and echo stay. The sound keeps its exact length and
place, so the lips still match."""
import json, os, re, subprocess
from .util import log, tool

SR, N, HOP = 48000, 1024, 256                            # 21 ms windows, 75% overlap
DEEPEST = 10 ** (-20 / 20)                               # never more than 20 dB down: total silence between words sounds broken
LUFS = -14


def _gains():
    """The log-MMSE gain's exp(E1(v) / 2), as a table over log10(v)."""
    import numpy as np
    x = np.linspace(-5, 1.7, 700); v = 10 ** x
    t = np.logspace(-5, 2.3, 4000)                        # E1(v) = the integral of e^-t / t from v
    y = np.exp(-t) / t
    tail = np.concatenate([np.cumsum(((y[1:] + y[:-1]) / 2 * np.diff(t))[::-1])[::-1], [0]])
    return x, np.exp(np.interp(v, t, tail) / 2)


def _frames(x, a, b):
    """Spectra of frames a..b-1 of a track (padded by one window in front, so frame k starts at sample k * HOP - N)."""
    import numpy as np
    i = np.arange(a, b)[:, None] * HOP - N + np.arange(N)[None]
    ok = (i >= 0) & (i < len(x))
    return np.fft.rfft(np.where(ok, x[np.clip(i, 0, len(x) - 1)], 0) * np.hanning(N + 1)[:-1], axis=1)


def denoise(x):
    """One track (float32, 48 kHz) -> (the same without its steady noise, how many dB the noise was under the voice, or None: left alone)."""
    import numpy as np
    n = len(x) // HOP
    if n < 100:
        return x, None
    level = 10 * np.log10((x[:n * HOP].reshape(n, HOP).astype(np.float64) ** 2).mean(1) + 1e-12)
    level = np.convolve(level, np.ones(9) / 9, 'same')    # (about 50 ms: a gap inside a word is not a pause)
    heard = level[level > -90]                            # digital silence says nothing about the room
    if len(heard) < 100:
        return x, None
    quiet, loud = np.percentile(heard, 10), np.percentile(heard, 85)
    gap = float(loud - quiet)
    if gap < 9 or quiet < -72:                            # no pause to learn from (music, a crowd), or nothing to take out
        return x, None
    at = np.nonzero((level > -90) & (level <= quiet + 1))[0]
    at = at[np.linspace(0, len(at) - 1, min(len(at), 1500)).astype(int)] + N // HOP - 2      # (level's frame k is at the middle of this window)
    noise = np.mean([np.abs(_frames(x, k, k + 1)[0]) ** 2 for k in at], axis=0) + 1e-10
    gx, gy = _gains()
    total = (len(x) + N) // HOP + 1
    out, win = np.zeros(total * HOP + N, np.float32), np.hanning(N + 1)[:-1]
    was = np.ones(N // 2 + 1)
    for a in range(0, total, 2000):
        F = _frames(x, a, min(a + 2000, total))
        P = np.abs(F) ** 2 / noise
        for k in range(len(F)):
            post = np.minimum(P[k], 1e4)
            prior = np.maximum(0.97 * was + 0.03 * np.maximum(post - 1, 0), 10 ** -2.5)
            w = prior / (1 + prior)
            g = np.minimum(w * np.interp(np.log10(np.maximum(w * post, 1e-5)), gx, gy), 1)
            was = g * g * post
            F[k] *= np.maximum(g, DEEPEST)
        y = np.fft.irfft(F, N, axis=1) * win
        for k in range(len(F)):
            s = (a + k) * HOP
            out[s:s + N] += y[k]
    return out[N:N + len(x)] / 1.5, gap                    # hanning squared at 75% overlap adds up to 1.5


def _ff(*a, **k):
    return subprocess.run([tool('ffmpeg'), '-hide_banner', '-nostdin', *map(str, a)], capture_output=True, **k)


def clean(src, out):
    """The sound of a video or audio file, cleaned -> out (WAV, 48 kHz). Starts at the picture's zero, as long as the sound was."""
    import numpy as np
    r = _ff('-v', 'error', '-i', src, '-map', '0:a:0', '-af', 'aresample=48000:async=1:first_pts=0', '-ac', 2, '-f', 'f32le', '-')
    if r.returncode or not r.stdout:
        raise ValueError('the sound of this video cannot be read')
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2)
    del r
    if np.array_equal(x[:, 0], x[:, 1]):                   # the same on both sides (most phones): once is enough
        x = x[:, :1].copy()
    size, quiet = len(x), np.abs(x).max() < 1e-4
    if quiet:                                          # nothing in it: making silence louder only makes hiss
        gap, y = None, x
        chain = 'anull'
    else:
        sides = [denoise(c) for c in x.T]
        y, gap = np.stack([c for c, _ in sides], 1), sides[0][1]
        del sides
        chain = 'highpass=f=75,acompressor=threshold=-24dB:ratio=2.2:attack=8:release=160:knee=6'
    raw, feed = y.astype('<f4', copy=False).tobytes(), ['-f', 'f32le', '-ar', SR, '-ac', y.shape[1], '-i', '-']
    del x, y
    if chain != 'anull':
        m = _ff(*feed, '-af', f'{chain},loudnorm=I={LUFS}:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-', input=raw).stderr.decode(errors='replace')
        got = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', m)
        if got and 'inf' not in json.loads(got[-1])['input_i']:
            up = LUFS - float(json.loads(got[-1])['input_i'])
            chain += f',volume={min(max(up, -20), 30):.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=false'
    part = f'{out}.part.wav'
    r = _ff('-v', 'error', '-y', *feed, '-af', f'{chain},apad,atrim=end_sample={size}', '-ar', SR, '-ac', 2, '-c:a', 'pcm_s16le', part, input=raw)
    if r.returncode:
        raise ValueError('ffmpeg could not write the clean sound: ' + r.stderr.decode(errors='replace')[-200:])
    os.replace(part, out)
    log('clean voice: there is no sound in it' if quiet else 'clean voice: ' + (f'the noise was {gap:.0f} dB under the voice, taken down' if gap else 'no steady noise to take out') + f'; loudness set to {LUFS} LUFS')
    return out
