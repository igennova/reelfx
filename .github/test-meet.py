"""Meet me: a photo and a few blanks -> a page with its sound. Usage: test-meet.py [--render]"""
import json, os, sys, tempfile, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from reelfx import meet

# the blanks: empty keeps the role's line, "-" takes it out, nonsense never breaks it
for bad in (None, [], {}, {'role': 'x', 'who': 3, 'tags': 'abc', 'wear': 7, 'seed': None}, {'wear': {'color': 'red;}', 'top': 'cape'}}):
    b = meet.filled(bad)
    assert b['role'] == 'creator' and b['who'] == 'they' and b['name'] == 'Your name' and len(b['tags']) == 4 and b['wear']['color'] == '#e2574c' and b['wear']['top'] == 'hoodie', b
b = meet.filled({'role': 'developer', 'name': '  Zoë \n K ', 'tags': ['', '-', 'mine'], 'bye': '-', 'line': '\u2019hi\u2019'})
assert b['tags'] == ['{ }', '', 'mine', 'npm run'] and b['bye'] == '' and b['name'] == 'Zoë K' and b['line'] == "'hi'", b
assert len(meet.filled({'name': 'x' * 99})['name']) == meet.LONG['name']
for k, r in meet.roles().items():                         # every role has a line for every blank, and each fits
    for f, n in meet.COUNT.items():
        assert len(r[f]) == n and all(0 < len(x) <= meet.LONG[f] for x in r[f]), (k, f)
    assert all(0 < len(r[f]) <= meet.LONG[f] for f in ('title', 'line', 'about', 'work')), k

os.environ['REELFX_NO_VISION'] = '1'                      # the same on every computer: the head is drawn round by hand
with tempfile.TemporaryDirectory() as d:
    y, x = np.mgrid[:600, :450]; im = np.full((600, 450, 4), (90, 160, 140, 255), np.float32); im[((x - 225) / 100) ** 2 + ((y - 260) / 135) ** 2 < 1] = (200, 150, 110, 255)
    photo = os.path.join(d, 'me.png'); meet.save(im, photo); data = open(photo, 'rb').read(); p = os.path.join(d, 'p')
    s = meet.add(p, 'faces', 'me.png', data); assert s['faces'][0]['head'] is None
    ring = [[.5 + .235 * np.cos(a), .43 + .24 * np.sin(a)] for a in np.linspace(0, 6.2, 60)]
    h = meet.trace(p, 0, ring)['faces'][0]['head']
    a = meet.alpha(os.path.join(p, 'meet', h['src'])); H, W = a.shape
    assert [W, H] == h['size'] and a[0, 0] == 0 and a[H // 2, W // 2] == 1 and .3 < h['chin'][0] < .7 and h['chin'][1] > .9, h
    assert abs(int(h['skin'][1:3], 16) - 200) < 25, h['skin']
    for wrong in (lambda: meet.add(p, 'faces', 'me.txt', data), lambda: meet.add(p, 'faces', 'me.jpg', b'no'), lambda: meet.trace(p, 0, ring[:3]), lambda: meet.trace(p, 9, ring), lambda: meet.add(p, '../x', 'a.png', data)):
        try:
            wrong()
        except ValueError:
            continue
        raise AssertionError('that should have been refused')
    for i in range(3):
        meet.add(p, 'posts', 'w.png', data)
    meet.add(p, 'shot', 'w.png', data); assert len(meet.state(p)['posts']) == 3
    for blanks, low, high in (({}, 25, 28), ({'name': '</script><b>&"', 'made': 'shop', 'role': 'business', 'who': 'she', 'music': False}, 28, 31)):
        sec = meet.page(p, blanks); assert low < sec < high, sec
        w = wave.open(os.path.join(p, 'meet', 'assets', 'mix.wav')); v = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).mean(1) / 32768
        assert abs(len(v) / 48000 - sec) < .1 and .1 < np.abs(v).max() < .99, 'the sound'
        t = open(os.path.join(p, 'meet', 'blanks.js'), encoding='utf-8').read(); assert '</script' not in t
        assert 'https://' not in open(os.path.join(p, 'meet', 'play.html'), encoding='utf-8').read(), 'the preview needs no internet'
    # your own sound: a 440 Hz tone that starts 2 s in, without the small sounds; no music and no sounds is silent; a start past its end is refused
    tone = os.path.join(d, 'my song.wav'); t = np.arange(48000 * 40) / 48000; w = wave.open(tone, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.sin(2 * np.pi * 440 * t) * 9000 * (t > 2)).astype('<i2').tobytes()); w.close()
    assert meet.add(p, 'song', 'my song.wav', open(tone, 'rb').read())['song'] == 'my song.wav'
    def mixed(**o):
        meet.page(p, o); w = wave.open(os.path.join(p, 'meet', 'assets', 'mix.wav')); return np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).mean(1) / 32768
    v = mixed(music='own', sounds=False); f = np.abs(np.fft.rfft(v[48000 * 5:48000 * 6])); assert f.argmax() == 440 and np.abs(v[4800:48000]).max() < .02 < np.abs(v[48000 * 5:]).max()
    assert np.abs(mixed(music='own', sounds=False, **{'from': 3})[4800:48000]).max() > .02 and np.abs(mixed(music='none', sounds=False)).max() < .02
    for wrong in (lambda: mixed(music='own', **{'from': 99}), lambda: meet.add(p, 'song', 'a.mp3', b'no'), lambda: meet.add(p, 'song', 'a.txt', b'no')):
        try:
            wrong()
        except ValueError:
            continue
        raise AssertionError('that should have been refused')
    assert meet.drop(p, 'song', 0)['song'] is None and np.abs(mixed(music='own')).max() > .02
    assert len(meet.drop(p, 'posts', 0)['posts']) == 2 and meet.drop(p, 'shot', 0)['shot'] is None
    if '--render' in sys.argv:
        out = os.path.abspath('meet.mp4'); meet.render(os.path.join(p, 'meet'), out, draft=True); assert os.path.getsize(out) > 300000
print('meet me: ok')
