"""Exercise project-local timeline audio, from HTTP upload through the page used for MP4 export."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
from urllib.error import HTTPError
from urllib.request import urlopen

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reelfx import cues, mine, over, timeline_audio
from reelfx.app import server


with tempfile.TemporaryDirectory() as temp:
    server.PROJ = temp
    pid = 'cafefeed'
    folder = Path(server.project_dir(pid))
    folder.mkdir()
    (folder / 'project.json').write_text(json.dumps(dict(file='silent.mp4')))
    plan = folder / 'plan/build'
    plan.mkdir(parents=True)
    (plan / 'edl.json').write_text('{}')
    assert not server.plan_summary(pid, clips=True)['timed']  # no soundtrack to transcribe

    # Half a second of silence, then half a second of test signal.
    data = subprocess.check_output(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=f=500:d=0.5',
                                    '-af', 'adelay=500', '-f', 'wav', 'pipe:1'])
    with server.ThreadingHTTPServer(('127.0.0.1', 0), server.H) as http:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{http.server_port}'
        url = f'{base}/api/audio?id={pid}&name=Test%20track.WAV'
        try:
            for bad_url, bad in [(url, b'not audio'), (url + '.txt', data)]:
                try:
                    urlopen(bad_url, bad)
                    raise AssertionError('invalid audio accepted')
                except HTTPError as e:
                    assert e.code == 400
            uploaded = json.load(urlopen(url, data))
            name = uploaded['audio']
            assert urlopen(f'{base}/files/{pid}/inserts/{name}').read(4) == b'RIFF'
        finally:
            http.shutdown()
            thread.join()
    assert uploaded['length'] == 1
    assert max(uploaded['peaks'][:20]) == 0 and max(uploaded['peaks'][30:]) == 100

    seg = dict(type='audio', audio=name, src='ignored', t0=1, t1=4, vol=0.35, loop=True, offset=0.25)
    for missing in ('../' + name, 'a' * 32 + '.wav'):
        try:
            server.with_files(pid, [dict(seg, audio=missing)])
            raise AssertionError('foreign asset accepted')
        except ValueError:
            pass
    track, = server.with_files(pid, [seg])
    assert Path(track['src']).parent == folder / 'inserts'
    assert server.with_files(pid, [seg], start=1.25)[0]['offset'] == 0.5

    work = folder / 'work_custom'
    (work / 'build').mkdir(parents=True)
    (work / 'assets').mkdir()
    page = work / 'index.html'
    page.write_text('<div id="root">\n  <div></div>' + cues.MARK + '\n' + cues.TL_MARK + '\n</script>')
    timeline = dict(W=360, H=640, duration=4, segments=[[0, 2, 0], [3, 5, 2]], words=[])
    (work / 'build/timeline.json').write_text(json.dumps(timeline))
    over.save(work, [track, dict(track, t0=2, t1=3), dict(track, vol=0)])
    os.environ['REELFX_SFX'] = '0'
    over.apply(str(work))
    html = page.read_text()
    assert html.count('id="over-audio-') == 1  # no muted clips or clips wholly inside a cut
    assert 'data-start="1.000" data-duration="2.000"' in html and 'data-volume="0.350"' in html
    assert not mine.sound_blocks(html, lambda t: t)  # no duplicate block in the template's SFX lane

    def samples(tag):
        path = work / re.search(r'src="([^"]+)"', tag)[1]
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-ar', '8000',
                                       '-ac', '1', '-f', 'f32le', 'pipe:1'])
        return np.abs(np.frombuffer(raw, dtype='<f4'))

    signal = samples(html)
    assert abs(len(signal) - 16000) < 200
    for i in (0, 8000):
        assert max(signal[i + 300:i + 1600]) < 0.002
        assert max(signal[i + 2300:i + 5600]) > 0.05
        assert max(signal[i + 6300:i + 7700]) < 0.002

    faded = samples(timeline_audio.tag(str(work), dict(track, offset=0.5, t1=1.5, loop=False, fade=True), 3))
    assert max(faded[:250]) < max(faded[1800:2200]) * 0.3
    assert max(faded[3750:4000]) < max(faded[1800:2200]) * 0.3
print('Timeline audio passed')
