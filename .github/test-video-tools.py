"""Check media and timing produced by the timeline's clip inspector."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from reelfx import video_tools as video
from reelfx.util import probe


def frame(path, at):
    rgb = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(at), '-i', str(path), '-frames:v', '1',
                                   '-vf', 'scale=1:1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'])
    assert len(rgb) == 3, (path, at)
    return max(range(3), key=lambda channel: rgb[channel])


def check_ramp(folder, speed, end):
    # Test the interior of each audio piece, especially near the slow end.
    for length in (600, 3):
        duration = video.elapsed(length, length, speed, end)
        chunks = video.ramp_chunks(length, speed, end)
        assert chunks[0][0] == 0 and chunks[-1][1] == length
        for i, (a, b) in enumerate(chunks):
            for fraction in (0, .25, .5, .75, 1):
                audio = (i + fraction) * duration / len(chunks)
                picture = video.elapsed(a + (b-a)*fraction, length, speed, end)
                assert abs(audio-picture) <= 1/120 + 1e-8, (a, b, audio, picture)

    # Render four short tones. Check for sound within one 30 fps frame of
    # the expected time, allowing for the pitch-preserving filter's window.
    signal = np.zeros(3 * 48000, dtype='<i2')
    times = (.14, .47, 1.2, 2.2)
    for t in times:
        start = round(t * 48000)
        signal[start:start+2000] = 15000 * np.sin(2*np.pi*np.arange(2000)*440/48000)
    filters = []
    duration = video.elapsed(3, 3, speed, end)
    video.audio(filters, 0, 3, duration, dict(speed=speed, endSpeed=end, reverse=False))
    pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-f', 's16le', '-ar', '48000', '-ac', '1',
                                   '-i', 'pipe:0', *video.filter_args(filters, folder), '-map', '[a0]',
                                   '-ac', '1', '-f', 's16le', 'pipe:1'], input=signal.tobytes())
    rendered = np.frombuffer(pcm, '<i2')
    assert len(rendered) == round(duration * 48000)
    for t in times:
        sample = round(video.elapsed(t, 3, speed, end) * 48000)
        assert np.max(np.abs(rendered[sample-1600:sample+1600])) > 1000, (speed, end, t)


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    check_ramp(d, .25, 4)
    check_ramp(d, 4, .25)
    # Force one-second reverse batches. One is silent and one straddles
    # the audio endpoint. Silence must appear at the start after reversal.
    short = str(d/'short.mkv')
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=red:s=128x72:r=30:d=3',
                    '-f', 'lavfi', '-i', 'sine=duration=1.5:sample_rate=48000',
                    '-c:v', 'libx264', '-c:a', 'pcm_s16le', short], check=True)
    with patch.object(video, 'REVERSE_BUFFER_BYTES', 128*72*1.5*video.FPS):
        reversed_path = video.reverse_chunks(short, d, probe(short), 0, 3, 128, 72)
    pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', reversed_path,
                                   '-ar', '48000', '-ac', '1', '-f', 's16le', 'pipe:1'])
    signal = np.frombuffer(pcm, '<i2')
    assert len(signal) == 3*48000 and not signal[:71000].any()
    assert signal[73000:80000].any() and signal[-4800:].any()
    src = str(d/'source.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                    'color=red:s=180x320:r=30:d=1[r];color=green:s=180x320:r=30:d=1[g];'
                    'color=blue:s=180x320:r=30:d=1[b];[r][g][b]concat=n=3:v=1:a=0',
                    '-f', 'lavfi', '-i', 'sine=frequency=600:duration=3', '-c:v', 'libx264', '-c:a', 'aac', src], check=True)

    def edit(name, **options):
        dest = str(d/(name+'.mp4'))
        cfg = video.settings(dict({'start': 0, 'end': 3}, **options), 3)
        clock = video.render(src, dest, cfg)
        info = probe(dest)
        assert info['audio'] and info['fps'] == 30
        assert (info['w'], info['h']) == (180, 320)
        assert abs(info['dur'] - (3 + clock['length'] - (clock['end']-clock['start']))) < .06, info
        return dest, clock

    rev, clock = edit('reverse', reverse=True)
    assert [frame(rev, t) for t in (.4, 1.4, 2.4)] == [2, 1, 0]
    cues = [dict(t0=.3, t1=.6, text='First'), dict(t0=2.3, t1=2.6, text='Last')]
    assert video.remap(cues, clock)[0] == dict(t0=.4, t1=.7, text='Last')
    hold, clock = edit('hold', start=1.2, freeze=1)
    assert [frame(hold, t) for t in (.4, 1.4, 2.4, 3.4)] == [0, 1, 1, 2]
    assert video.remap(cues, clock)[1]['t0'] == 3.3
    pcm = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', '1.55', '-t', '0.4', '-i', hold, '-f', 's16le', 'pipe:1'])
    assert pcm and not any(pcm), 'The inserted hold should be silent'
    speed, clock = edit('fast', start=1, end=2, speed=2)
    assert [frame(speed, t) for t in (.5, 1.25, 1.75)] == [0, 1, 2]
    assert video.remap([dict(t0=.5, t1=2.5)], clock) == [dict(t0=.5, t1=2.)]
    ramp, clock = edit('ramp', speed=.5, endSpeed=2, rotate=90, flipX=True, flipY=True, left=10,
                       bottom=10, scale=130, stabilize=True, blur=2)
    assert [frame(ramp, t) for t in (1.15, 1.8, 2.55)] == [0, 1, 2]
    # Before and after the speed ramp, editor and renderer must agree on times.
    js = (root/'reelfx/app/static/video-tools.js').read_text(encoding='utf-8').split('window.videoTools =')[0]
    freeze = dict(start=1, end=1, length=2, speed=1, endSpeed=1, reverse=True)
    spans = [dict(t0=.5, t1=1.5), dict(t0=1, t1=1.5), dict(t0=.5, t1=1)]
    assert video.remap(spans, freeze) == [dict(t0=.5, t1=3.5), dict(t0=.5, t1=1), dict(t0=3, t1=3.5)]
    subprocess.run(['node', '-'], text=True, check=True, input=js + '\nconst freeze=' + json.dumps(freeze) + ';' + """
const S = {segs:[{type:'title',t0:.5,t1:1.5},{type:'pic',t0:1,t1:1.5},{type:'text',t0:.5,t1:1}],
           mine:{},keep:[],drop:[]};
const parts = () => [], joinSpans = x => x, vidEnds = () => [0,3];
const edited = retimeEdit(freeze, 5);
require('node:assert/strict').deepEqual(edited.segs.map(g=>[g.t0,g.t1]), [[.5,3.5],[3,3.5],[.5,1]]);
""")
    checks = [(t, video.elapsed(t, 3, .5, 2)) for t in [0,.25,.5,1.3,2.7,3]]
    subprocess.run(['node', '-'], text=True, check=True, input=js+'\nconst clock='+json.dumps(clock)+';\n'
                   +'for(const [t,x] of '+json.dumps(checks)+') if(Math.abs(videoTime(clock,t)-x)>1e-5) throw Error(t);')
    (d/'assets').mkdir()
    tag = video.layer_tag(tmp, dict(src=src, offset=2, t0=.5, t1=1.5, size=.5, track=2, x=1, y=0, w=180, h=320), 1, 360, 640)
    assert 'muted' in tag and 'left:180.000px;top:0.000px;width:180.000px;height:320.000px' in tag
    layer = next((d/'assets').glob('*.mp4'))
    assert frame(layer, .5) == 2 and not probe(str(layer))['audio']
    for invalid in [dict(left=80, right=30),dict(speed=0),dict(endSpeed='nan'),dict(rotate=55)]:
        try:
            video.settings(dict(start=0,end=3,**invalid),3)
        except ValueError:
            continue
        raise AssertionError(invalid)
print('Video timing, transformations, freeze, reverse and picture-in-picture passed')
