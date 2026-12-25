"""Transitions: when they happen, what they leave and where two clips meet. Usage: test-burst.py"""
import os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import numpy as np
from reelfx import burst, over
from reelfx.util import tool

S = lambda t, a, z, **k: dict(type=t, t0=a, t1=z, **k)
one = burst.plan([S('brush', 2, 4.5)], 10)
assert one == [dict(type='brush', look='dark', a=2, z=4.5, join=False)], one
assert burst.plan([S('zoom', 1, 2)], 10) == [] and burst.plan([S('blocks', 2, 4, look='nonsense')], 10)[0]['look'] == 'dark'
assert burst.plan([S('brush', 2, 2.3)], 10)[0]['z'] == 2 + burst.SHORTEST, 'a closer shot must not only flicker'
assert burst.plan([S('brush', 8, 9.8)], 10)[0]['z'] is None, 'no room to come back at the end'
assert len(burst.plan([S('brush', 2, 4), S('blocks', 3, 6), S('brush', 6, 8)], 12)) == 2, 'one at a time'
assert not burst.plan([S('brush', 9.9, 10)], 10)
assert all(k in over.TOP and k in over.DRAWN for k in burst.NAMES)
js = ' '.join(burst.near(one)); assert '"dark"}}, 2.000' in js and '"off"}}, 4.500' in js, js

assert burst.css(one).count('!important') == 3, 'GSAP writes scale:none on the footage, so the closer shot has to win'

W, H = 180, 320                                             # the person lets go last, and nothing is left at the end
mask = np.zeros((H, W), np.float32); mask[120:, 50:130] = 1
pic = np.full((H, W, 3), 200, np.float32)
let = burst.when(mask, np.random.default_rng(1))
assert let[mask == 0].max() < 0.28 and let[mask == 1].min() > 0.23 and let.max() < burst.MOVES + 0.05
for kind, look in burst.LOOKS.items():
    draw = look(W, H, mask)
    rgb, a = draw(pic, 0.0)
    assert a.mean() > 0.98, (kind, 'it has to start whole', a.mean())
    rgb, a = draw(pic, burst.LONG[kind] - 1 / burst.FPS)
    assert a.mean() < 0.02, (kind, 'something is left', a.mean())

with tempfile.TemporaryDirectory() as d:                    # red clip, then blue clip: found; one moving shot: not
    ff = lambda *x: subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', *x], check=True)
    ff('-f', 'lavfi', '-i', 'color=c=red:s=90x160:r=30:d=2', '-f', 'lavfi', '-i', 'color=c=blue:s=90x160:r=30:d=2', '-filter_complex', '[0][1]concat=n=2:v=1', f'{d}/two.mp4')
    ff('-f', 'lavfi', '-i', 'testsrc=s=90x160:r=30:d=4', f'{d}/one.mp4')
    at = burst.join(f'{d}/two.mp4', 1.8)
    assert at and abs(at - 2) < 0.04, at
    assert burst.join(f'{d}/two.mp4', 1.0) is None and burst.join(f'{d}/one.mp4', 1.9) is None
    b = burst.plan([S('brush', 1.8, 3.5)], 4, f'{d}/two.mp4')[0]
    assert b['join'] and b['z'] is None and burst.css([b]) == '', b
from reelfx import ai_editor                                 # the AI is told when things are said, or its effects land on the wrong word
said = [dict(w=w, t0=t, t1=t + .1) for w, t in zip('Crazy hooks are not difficult. If you need this type'.split(), (.2, .8, 1.1, 1.6, 1.8, 3.2, 3.3, 3.4, 3.5, 3.9))]
assert '[3.2] If you' in ai_editor.timed(said) and ai_editor.timed([]) == '', ai_editor.timed(said)
# the ready-made effects drawn around you: allowed by the same rules as the AI's own, and the AI can ask for the cards
from reelfx import ai_editor, maker
for f in ('orbit', 'laser', 'cards'):
    e = maker.load(f)
    assert e and not maker.problem(e) and maker.needs_person(e), (f, maker.problem(e) if e else 'gone')
    assert os.path.exists(os.path.join(maker.PKG, 'assets', 'previews', 'fx', f'made_{f}.mp4')), f'{f} has no preview'
ask = dict(message='', template='studio', effects=[dict(type='cards', t0=1, t1=4), dict(type='cards', t0=5, t1=7)])
got = ai_editor._clean(ask, [dict(id='studio', opts=[])], {}, 9)['effects']
assert got == [dict(type='made', t0=1.0, t1=4.0, id='cards', name='Glowing cards')], got
print('ok: transitions')
