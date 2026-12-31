"""Memory wall: where the cards go, which clip they show, what the form can break. Usage: test-wall.py [--render]"""
import json, os, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from reelfx import wall
from reelfx.util import FPS, probe, tool

real, wall.find = wall.find, lambda p, tmp: [.4, .3, .6, 1]                    # (the cutout model is tried by the other templates)
clips = [dict(n=n, tall=n % 4 == 0, dur=[.4, 3, 9, 60][n % 4]) for n in range(1, 16)]


def hits(c, keep, P, p):
    """Is this card over the part that stays free, at part p of the video?"""
    d = wall.distance(p); m = (1 - c['z']) / (d - c['z']); g = 1 / d; x, y = (P[i] + (c['xy'[i]] - P[i]) * m for i in (0, 1)); k = [P[i % 2] + (v - P[i % 2]) * g for i, v in enumerate(keep)]
    return min(x + c['w'] * m / 2, k[2]) - max(x - c['w'] * m / 2, k[0]) > 1e-6 and min(y + c['h'] * m / 2, k[3]) - max(y - c['h'] * m / 2, k[1]) > 1e-6


assert abs(wall.distance(0) - 1) < 1e-9 and abs(wall.distance(1) - wall.END) < 1e-9 and (np.diff([wall.distance(p) for p in np.linspace(0, 1, 200)]) <= 1e-12).all(), 'the camera only ever comes nearer'
few = 99
for shape in wall.SHAPES:
    for w, h in ((1920, 1080), (1080, 1920), (1440, 1080)):
        for box in ([.4, .3, .6, 1], [.05, .4, .35, 1], [.7, .1, .98, .9], [0, 0, 1, 1], [.45, .45, .5, .55]):
            for seed in range(3):
                o = wall.filled(dict(shape=shape, word='2026', line='THANK YOU', seed=seed)); lay = wall.layout(shape, dict(w=w, h=h, box=box), clips, o); cs = lay['cards']; at = (shape, w, h, box, seed)
                assert all(0 <= c['z'] < wall.END and c['gone'] <= .85 for c in cs), f'a card never leaves: {at}'
                assert not any(hits(c, lay['keep'], lay['P'], p) for c in cs for p in np.linspace(0, .8, 9)), f'a card covers you: {at}'
                r = lay['room']; assert r['cx'] - r['vw'] / 2 >= -w * wall.ROOM - 2 and r['cy'] + r['vh'] / 2 <= h * (1 + wall.ROOM) + 2, f'looks past the clip: {at}'
                HH = lay['H'] / lay['W'] / 2; t = lay['text']; assert abs(t['x1']) < .5 and abs(t['y1']) < HH, f'the word is out of the picture: {at}'
                if box == [.4, .3, .6, 1] and w > h:
                    few = min(few, len(cs))
                for sec in wall.SECONDS:
                    wall.deal(cs, clips, sec, seed)
                    for c in cs:
                        assert sum(k for *_, k in c['film']) / FPS >= min(c['gone'] * sec, sec) - .05, 'a card runs out of clip'
                        assert all(t >= 0 and t <= next(k['dur'] for k in clips if k['n'] == n) for n, t, _ in c['film'])
                        assert len(c['film']) < 2 or any(a[0] != b[0] for a, b in zip(c['film'], c['film'][1:])), 'the same clip again and again'
assert few >= 9, f'only {few} cards round you'
a, b = (wall.layout('4:5', dict(w=1920, h=1080, box=[.4, .3, .6, 1]), clips, wall.filled(dict(seed=s)))['cards'] for s in (1, 2)); assert a != b, 'Shuffle does nothing'
for odd in (True, False):                                                 # one phone clip between 29 wide ones, and the other way round: it is seen too
    mixed = [dict(n=n, tall=(n == 1) == odd, dur=9) for n in range(1, 31)]; cs = wall.deal(wall.layout('4:5', dict(w=1920, h=1080, box=[.4, .3, .6, 1]), mixed, wall.filled({}))['cards'], mixed, 15, 0); assert any(n == 1 for c in cs for n, *_ in c['film']), 'the odd one out is never seen'
wall.layout('4:5', dict(w=1920, h=1080, box=None), clips[:1], wall.filled({}))           # nobody found, one clip, no words
o = wall.filled(dict(word='x' * 99, shape='3:1', seconds='NaN', size='xl', box=[1, 2, 'a', 4], spot='no', seed=-4, **{'from': None})); assert (len(o['word']), o['shape'], o['seconds'], o['size'], o['box'], o['spot'], o['seed'], o['from']) == (18, '4:5', 15, 'm', None, None, 0, 0)
assert wall.filled(None)['music'] == 'none' and wall.filled(dict(box=[.8, .9, .2, .1]))['box'] == [.2, .1, .8, .9]
m = np.zeros((90, 160)); assert wall.body(m) is None and wall.body(m + 1) is None; m[30:90, 60:100] = 1; m[2, 2] = 1; x0, y0, x1, y1 = wall.body(m); assert .3 < x0 < .38 and .25 < y0 < .36 and .62 < x1 < .7 and y1 > .97, wall.body(m)

with tempfile.TemporaryDirectory() as d:
    f = lambda name, *a: subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-f', 'lavfi', *a, os.path.join(d, name)], check=True) and os.path.join(d, name)
    me = f('me.mp4', '-i', 'testsrc2=size=640x360:rate=25:duration=2', '-pix_fmt', 'yuv420p'); one = f('one.mp4', '-i', 'mandelbrot=size=320x240:rate=30', '-t', '3', '-pix_fmt', 'yuv420p'); tall = f('tall.png', '-i', 'gradients=size=300x500', '-frames:v', '1'); song = f('song.mp3', '-i', 'sine=frequency=300:duration=12')
    p = os.path.join(d, 'p'); no = os.path.join(d, 'no.mp4')
    with open(no, 'w') as fh:
        fh.write('no video')
    def refuses(what, *a):
        try:
            a[0](*a[1:])
        except ValueError as e:
            return str(e)
        raise AssertionError(f'took {what}')
    refuses('a wall without you', wall.page, p, {}); refuses('a photo as the main clip', wall.add, p, 'main', 'a.png', tall); refuses('text as a video', wall.add, p, 'clip', 'no.mp4', no); refuses('text as the main clip', wall.add, p, 'main', 'no.mp4', no); refuses('a pdf', wall.add, p, 'clip', 'x.pdf', no)
    s = wall.add(p, 'main', 'me.mp4', me); assert s['main']['w'] == 640 and probe(os.path.join(p, 'main.mp4'))['dur'] > max(wall.SECONDS), 'a short main clip is not made longer'
    refuses('a wall without clips', wall.page, p, {}); wall.add(p, 'clip', 'one.mp4', one); s = wall.add(p, 'clip', 'tall.png', tall); assert [c['tall'] for c in s['clips']] == [False, True] and s['clips'][1]['still'], s
    wall.add(p, 'clip', 'one.mp4', one); s = wall.drop(p, 'clip', 3); assert len(s['clips']) == 2 and not os.path.exists(os.path.join(p, 'clips', '3.mp4')); wall.add(p, 'song', 'song.mp3', song)
    lay = wall.page(p, dict(word='</script>', line='नमस्ते', seconds=10, music='own')); work = os.path.join(p, 'wall')
    r = probe(os.path.join(work, lay['src'])); assert abs(r['dur'] - 10) < .1 and abs(r['w'] / r['h'] - .8) < .02, r
    for c in lay['cards']:
        assert abs(probe(os.path.join(work, c['src']))['dur'] - c['sec']) < .08, 'a card film has the wrong length'
    with open(os.path.join(work, 'layout.js'), encoding='utf-8') as fh:
        assert '</script' not in fh.read()
    with open(os.path.join(work, 'play.html'), encoding='utf-8') as fh:
        assert 'https://' not in fh.read(), 'the preview needs the internet'
    out = os.path.join(d, 'copy'); wall.copy_for_export(p, out); assert len(os.listdir(os.path.join(out, 'assets'))) == len({c['src'] for c in lay['cards']}) + 3
    v = s['main']['v']; was = open(os.path.join(p, 'main.mp4'), 'rb').read(); same = f('same.mp4', '-i', 'testsrc2=size=640x360:rate=25:duration=2', '-vf', "drawbox=c=red:t=fill:enable='gt(t,1)'", '-pix_fmt', 'yuv420p')
    ok, wall.find = wall.find, lambda *a: 1 / 0
    try:
        wall.add(p, 'main', 'same.mp4', same); raise AssertionError('no error')
    except ZeroDivisionError:
        assert open(os.path.join(p, 'main.mp4'), 'rb').read() == was and wall.state(p)['main']['v'] == v, 'a failed change left half of the new clip'
    wall.find = ok; assert wall.add(p, 'main', 'same.mp4', same)['main']['v'] != v, 'another clip with the same first picture is taken for the old one'
    # the command never empties a folder with your own files in it
    mine = os.path.join(d, 'mine'); os.makedirs(os.path.join(mine, 'clips')); own = f('mine/clips/1.mp4', '-i', 'testsrc=size=320x180:duration=1', '-pix_fmt', 'yuv420p'); size = os.path.getsize(own)
    run = lambda: subprocess.run([sys.executable, '-m', 'reelfx.cli', 'wall', me, os.path.join(mine, 'clips'), '--work', mine, '--no-render'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    r = run(); assert r.returncode and 'other files' in r.stderr and os.path.getsize(own) == size, r.stderr[-300:]
    with open(os.path.join(mine, 'wall.json'), 'w') as fh:
        fh.write('{}')
    r = run(); assert r.returncode and 'inside the work folder' in r.stderr and os.path.getsize(own) == size, r.stderr[-300:]
    if '--render' in sys.argv:
        video = os.path.join(d, 'wall.mp4'); subprocess.run([sys.executable, '-m', 'reelfx.cli', 'wall', '--page', out, '-o', video, '--draft'], check=True, stdout=subprocess.DEVNULL); r = probe(video)
        assert (r['w'], r['h'], r['audio']) == (1080, 1350, True) and abs(r['dur'] - 10) < .15, r
        a, b = (np.frombuffer(subprocess.run([tool('ffmpeg'), '-v', 'error', '-ss', str(t), '-i', video, '-frames:v', '1', '-vf', 'scale=108:135', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout, np.uint8).astype(float) for t in (.5, 9.5))
        assert a.std() > 15 and b.std() > 15 and abs(a - b).mean() > 10, 'the picture is empty, or nothing moved'
print('memory wall: all good')
