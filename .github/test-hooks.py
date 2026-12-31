"""The hook at the start of an edit: its words, its length and the pieces it is drawn from. Usage: test-hooks.py"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from reelfx import hooks

# A fresh render process must use the camera's frame clock for masks and animation.
for rate in (24, 30, 60):
    subprocess.run([sys.executable, '-c', """
import os
from reelfx import hooks, util
fps = int(os.environ['REELFX_MEDIA_FPS'])
assert hooks.FPS == util.FPS == fps
assert hooks.length(1.72, [], 3) == round(1.72 * fps) / fps
assert f'{fps}fps' in hooks.VERSION
"""], cwd=sys.path[0], env=dict(os.environ, REELFX_MEDIA_FPS=str(rate)), check=True)

W = lambda s, step=.3: [dict(w=w, t0=i * step + .1, t1=i * step + .1 + step * .9) for i, w in enumerate(s.split())]
say = 'crazy hooks are not difficult if you know how'
big, small = hooks.script(hooks.tidy({}), W(say), 2.2)
assert [b['text'] for b in big] == ['crazy', 'hooks'] and [w for line in small for w, _ in line] == ['are', 'not', 'difficult', 'if', 'you'], (big, small)
big, small = hooks.script(hooks.tidy({'text': '  stop   scrolling now '}), W(say), 2.2)
assert [b['text'] for b in big] == ['stop', 'scrolling now'] or [b['text'] for b in big] == ['stop scrolling', 'now'], big
big, small = hooks.script(hooks.tidy({'text': 'crazy hooks'}), W(say), 2.2)
assert small[0][0][0] == 'are', 'words of the title are said twice'
assert [b['text'] for b in hooks.script(hooks.tidy({}), W('one of the big machines', .25), 2.2)[0]] == ['big', 'machines']
big, _ = hooks.script(hooks.tidy({'text': 'watch this'}), W('difficult if you need this'), 2.2)
assert big[1]['t'] < .7, 'typed words that are not said must not wait'
assert hooks.script(hooks.tidy({}), [], 2.2) == ([], [])
assert hooks.script(hooks.tidy({}), W('is it the'), 2.2)[0], 'only small words: one of them has to do'
for n in range(1, 30):                                    # every big word lands inside the hook, in order
    for L in (1.4, 2.2, 3.5):
        big, _ = hooks.script(hooks.tidy({}), W(say, n / 10), L)
        assert all(.25 < b['t'] < L for b in big) and [b['t'] for b in big] == sorted(b['t'] for b in big), (n, L, big)
        end = hooks.length(L, W(say, n / 10), 20)
        assert hooks.SHORTEST <= end <= hooks.LONGEST + .45 and not any(w['t0'] + .06 < end < w['t1'] - .02 for w in W(say, n / 10) if w['t1'] - w['t0'] < .8), (n, L, end)
assert hooks.length(2.2, [], 1.0) == 1.0
t = hooks.tidy({'color': 'nope', 'sound': 7, 'text': None, 't0': 0, 't1': 0, 'style': 'x'})
assert (t['color'], t['sound'], t['text'], t['len'], t['style']) == ('red', 'glitch', '', hooks.USUAL, 'appear')

# invisible and flash: you are there from a strong word on, and it never flashes more than three times in a second
from reelfx import ai_editor
assert ai_editor.HOOK_STYLES == list(hooks.STYLES) and ai_editor.HOOK_COLORS == list(hooks.COLORS), 'the AI has to know every hook'
page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'reelfx', 'app', 'static', 'index.html'), encoding='utf-8').read()
assert all(f"['{s}','{n}'," in page for s, n in hooks.STYLES.items()), 'the app has to show every hook'
assert hooks.reveal(hooks.tidy({}), W(say), 2.2) is None
for style in ('invisible', 'flash'):
    h = hooks.tidy({'style': style})
    for n in range(1, 30):
        for L in (1.0, 1.4, 2.2, 3.5):
            at = hooks.reveal(h, W(say, n / 10), L); big, small = hooks.script(h, W(say, n / 10), L, at)
            assert .3 <= at <= L - .45, (style, n, L, at)
            assert all(at - .01 <= b['t'] < L for b in big) and [b['t'] for b in big] == sorted(b['t'] for b in big), (style, n, L, at, big)
            assert style != 'flash' or L < 1.4 or at >= .79, 'two flashes have to fit in front'
h = hooks.tidy({'style': 'invisible'}); at = hooks.reveal(h, W(say, .5), 2.2)
assert abs(at - 1.1) < .15, at
big, small = hooks.script(h, W(say, .5), 2.2, at)
assert small and small[0][0][0] == 'crazy', 'what is said in the empty room has to be readable'

a = np.zeros((160, 90)); a[40:80, 35:55] = 1; a[76:, 10:80] = 1
x, top, neck = hooks._head(a)
assert abs(x - .5) < .03 and abs(top - .25) < .02 and .42 < neck < .56, (x, top, neck)
assert hooks._head(np.zeros((160, 90))) is None
v = np.full((64, 48, 3), 80, np.float32); m = np.ones((64, 48), np.float32); m[20:, 12:36] = 0
assert np.abs(hooks._fill(v * m[..., None], m) - 80).max() < 1, 'an even wall has to stay even behind the person'
# a hook that cannot be drawn is said in the app, and a video without sound still gets an edit
import tempfile
from reelfx import prep
from reelfx.app import server
with tempfile.TemporaryDirectory() as tmp:
    with open(f'{tmp}/log', 'w') as fh:
        fh.write('[reelfx] hook: drawing it\n[reelfx] effects: left out the hook: it could not be drawn (no internet)\n')
    assert server.left_out(f'{tmp}/log') == ['the hook: it could not be drawn (no internet)'] and not server.skipped(f'{tmp}/log')
assert prep.sound([(1, 3)], silent=True) == ['anullsrc=r=48000:cl=stereo,atrim=0:2.000[a0]']
# a template that styles the same name would bend the hook to its own place (Creator did: a squashed strip that never left)
import glob, re
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'reelfx')
read = lambda f: open(f, encoding='utf-8').read()
names = set(re.findall(r'id="(\w+)"', read(f'{root}/hooks.py').split('def apply')[-1]))
looks = ''.join(read(f) for f in glob.glob(f'{root}/looks/**/*.py', recursive=True))
assert 'ovHook' in names and not [n for n in names if re.search(rf'#{n}\b|id="{n}"', looks)], names
print('ok: hook words, length, head and empty room')
