"""The Captions tab: every style with colours, a glow, a size and a place, and the app's list in step with the one that exports. Usage: test-captions.py"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from reelfx.looks import textfx
from reelfx.looks.common import groups

ws = [dict(w=w, t0=i * .4, t1=i * .4 + .35) for i, w in enumerate('I remember my first extraordinarily <b>long</b> video, nobody watched it.'.split())]
full = dict(color='#12ab34', accent='#fedcba', glow='#0a0b0c', size=1.5, x=.3, y=.25)
for st in textfx.STYLES:
    gs = groups(ws, *textfx.GROUP.get(st, (4, 24)))
    for W, H in ((1080, 1920), (1080, 1350), (1920, 1080)):
        for look in (None, {}, dict(size=2), dict(accent='#fedcba'), full, dict(full, bend=-80)):
            css, body, js = textfx.render(st, gs, W, H, keys=[.4], look=look)
            page = css + ''.join(body) + ''.join(js)
            assert 'None' not in page and '<b>' not in page and len(body) == len(gs), (st, look)
            assert css.count('{') == css.count('}'), (st, css)
        assert '#0a0b0c' in css and ('#12ab34' in page or '18,171,52' in page), st                        # your colours are in it
        assert not textfx.COLORS[st][1] or '#fedcba' in page, st
        left, width = (int(re.search(rf'{k}:(\d+)px', css)[1]) for k in ('left', 'width'))
        assert left >= 0 and left + width <= W and abs(left + width / 2 - .3 * W) < 2, (st, left, width)

# only what is known gets into the page
assert textfx.tidy({'color': 'red;}</style>', 'accent': '#FFF', 'size': 99, 'x': -4, 'glow': None, 'bend': float('nan'), 'more': 1}) == {'size': 2, 'x': .2, 'y': .72}
assert textfx.tidy(None) == textfx.tidy('x') == {} and textfx.tidy({'y': True}) == {} and textfx.ink('#ffd400') == '#111111' and textfx.ink('#1f6bff') == '#ffffff'
for bend in (-100, -40, 0, 45, 100):                      # a curved line stays in its box
    d, tall, fs = textfx.arc('MY FIRST VIDEO EVER', 74, 830, bend)
    assert 20 < fs <= 74 and 0 < tall < 830 and 'nan' not in d, (bend, d, tall, fs)

# the AI changes what was asked for and keeps the rest
from reelfx.ai_editor import caption_look, TEXT_STYLES
from reelfx import pack_library
assert set(TEXT_STYLES) == set(textfx.STYLES) | set(pack_library.catalog(None)[0]['captions'])                 # else a chat message would take the others out of the video
nothing = dict(color='', accent='', glow='', place='', size=0)
assert caption_look(nothing, dict(color='#ff0000', x=.3, y=.4)) == dict(color='#ff0000', x=.3, y=.4) and caption_look(None, None) == {}
assert caption_look(dict(nothing, glow='#00ff00', place='top', color='auto'), dict(color='#ff0000', size=1.5)) == dict(glow='#00ff00', x=.5, y=.2, size=1.5)

# the app draws the same styles with the same numbers
js = open(f'{ROOT}/reelfx/app/static/captions.js', encoding='utf-8').read()
cap = {m[1]: json.loads('[' + m[2].replace("'", '"').replace('[.', '[0.').replace(', .', ', 0.') + ']') for m in re.finditer(r"(\w+):\[([^\]]*)\]", js[js.index('const CAP'):js.index('const INKS')])}
assert set(cap) == set(textfx.STYLES), set(cap) ^ set(textfx.STYLES)
for st, (size, em, mw, mc, top, c, *a) in cap.items():
    assert (mw, mc) == textfx.GROUP.get(st, (4, 24)) and em == textfx.EM.get(st, .8) and (c or None, a and a[0] or None) == textfx.COLORS[st], st
    css, *_ = textfx.render(st, groups(ws), 1080, 1350)
    assert st == 'curve' or f'font-size:{size}px' in css, st
    assert st not in textfx.DUO or textfx.DUO[st] == size, st
    assert abs(int(re.search(r'top:(\d+)px', css)[1]) - 1350 * top) <= 1, st
names = re.search(r'const TEXT = \[(.*?)\];', open(f'{ROOT}/reelfx/app/static/index.html', encoding='utf-8').read(), re.S)[1]
assert set(re.findall(r"\['(\w+)',", names)) == set(textfx.STYLES)
# the huge word: yours, a number with its currency, else the longest that says something; the app picks the same
assert re.search(r"const DUO = \[(.*?)\]", js)[1].replace("'", '').split(', ') == list(textfx.DUO)
assert {k: float('0' + v) for k, v in re.findall(r'(\w+):(\.\d+)', re.search(r'const LINE = \{(.*?)\}', js)[1])} == textfx.LINE
assert set(re.search(r'const SMALL = new Set\(`(.*?)`', js, re.S)[1].split()) == textfx.SMALL
for name in ('BEFORE', 'AFTER'):
    assert set(re.findall(r"'(\w+)'", re.search(rf'{name} = \[(.*?)\]', js)[1])) == getattr(textfx, name), name
for say, big, want in (('Rs 30,000 full beauty course', (), 'Rs 30,000'), ('someone can still get in', (), 'someone'), ('someone can still get in', ('get',), 'get'), ('I made 5 lakh.', (), '5 lakh.'), ('and so', (), 'so'), ('यह बहुत अच्छा है', (), 'अच्छा')):
    w = say.split(); a, z = textfx.split(w, big)
    assert ' '.join(w[a:z]) == want or say == 'and so', (say, w[a:z])
assert textfx.tidy({'big': ['Get,', 5, '<b>', '!!', 'More, learning ']}) == {'big': ['get', 'b', 'more learning ']}
both = ['more learning ', ' more today']                    # clicked in one caption: the same word in another stays as it is
assert textfx.split(['more', 'learning'], both) == (1, 2) and textfx.split(['More', 'today.'], both) == (0, 1)
print('captions: ok')
