"""Local music and voice tracks. Keep a seekable lossless source for each upload.
Only the part used by the edit is encoded for HyperFrames, independently of the SFX gain."""
import hashlib
import os
import subprocess
import tempfile
import uuid
import wave

from .music import EXT


def upload(folder, name, stream, size):
    """Store audio beside the project's picture inserts. Never use an uploaded name as a path."""
    if not name.lower().endswith(EXT):
        raise ValueError('Choose an MP3, M4A, WAV, AAC, FLAC or OGG file.')
    if size <= 0:
        raise ValueError('The audio file is empty.')
    os.makedirs(folder, exist_ok=True)
    filename = uuid.uuid4().hex + '.wav'
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        src, dest = os.path.join(tmp, 'upload'), os.path.join(tmp, filename)
        with open(src, 'wb') as f:
            while size:
                chunk = stream.read(min(size, 1 << 20))
                if not chunk:
                    raise ValueError('The audio upload was interrupted.')
                f.write(chunk)
                size -= len(chunk)
        # PCM permits accurate in-point seeks and looping in the browser.
        r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-protocol_whitelist', 'file', '-i', src,
                            '-map', '0:a:0', '-ac', '2', '-ar', '48000', '-c:a', 'pcm_s16le', dest], capture_output=True)
        if r.returncode:
            raise ValueError('Could not read this audio file.')
        with wave.open(dest, 'rb') as audio:
            length = audio.getnframes() / audio.getframerate()
            if length < 0.1:
                raise ValueError('Choose a recording at least 0.1 seconds long.')
            peaks = waveform(audio)
        os.replace(dest, os.path.join(folder, filename))
    return dict(audio=filename, length=round(length, 3), peaks=peaks)


def waveform(audio):
    """Peak across both channels every 20 ms, capped at 16K points for longer recordings."""
    import numpy as np
    step = max(audio.getframerate() // 50, (audio.getnframes() + 16383) // 16384)
    peaks = []
    batch = step * max(1, audio.getframerate() // step)
    while data := audio.readframes(batch):
        samples = np.abs(np.frombuffer(data, dtype='<i2').astype(np.int32))
        peaks.extend(np.maximum.reduceat(samples, np.arange(0, len(samples), step * 2)).tolist())
    level = max(1, max(peaks))
    return [round(100 * p / level) for p in peaks]


def tag(work, clip, index):
    """Mix from the clip's in-point continuously across video cuts, on the edited clock."""
    src = clip['src']
    start = clip['t0']
    length = round(clip['t1'] - start, 3)
    volume = min(1, max(0, float(clip.get('vol', 0.25))))
    if not volume:
        return ''
    offset = max(0, float(clip.get('offset', 0)))
    loop = bool(clip.get('loop'))
    fade = min(0.5, length / 2) if clip.get('fade') else 0
    # Changes to position or gain can reuse the previous encode.
    key = (src, os.stat(src).st_mtime_ns, offset, length, loop, fade)
    filename = 'audio-' + hashlib.sha256(repr(key).encode()).hexdigest()[:20] + '.m4a'
    dest = os.path.join(work, 'assets', filename)
    if not os.path.isfile(dest):
        repeat = ['-stream_loop', '-1'] if loop else []
        filters = f'atrim=start={offset}:duration={length},asetpts=PTS-STARTPTS'
        if fade:
            filters += f',afade=t=in:d={fade},afade=t=out:st={length - fade}:d={fade}'
        with tempfile.TemporaryDirectory(dir=os.path.dirname(dest)) as tmp:
            part = os.path.join(tmp, filename)
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', *repeat, '-i', src,
                            '-map', '0:a:0', '-af', filters, '-c:a', 'aac', '-b:a', '192k',
                            '-movflags', '+faststart', part], check=True)
            os.replace(part, dest)
    return (f'<audio id="over-audio-{index}" class="clip" src="assets/{filename}" data-start="{start:.3f}" '
            f'data-duration="{length:.3f}" data-track-index="{150 + index}" data-volume="{volume:.3f}"></audio>')
