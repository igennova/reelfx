"""One long video -> its best parts: which lines stay, where the cuts fall, the effects on what is left, and the second try when the length is wrong.
No AI: its answers are made up here. Usage: test-parts.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from reelfx import ai_editor as a, parts, prep

words, t = [], 1.0                                          # 40 sentences of 5 words, 2 s each, 1 s of silence after each
for i in range(40):
    for k in range(5):
        words.append(dict(w=f'w{i}x{k}' + ('.' if k == 4 else ''), t0=round(t, 2), t1=round(t + 0.38, 2))); t += 0.4
    t += 1
L = parts.lines(words); dur = words[-1]['t1']
assert len(L) == 40 and parts.picked(['3-5', 'L9', '4', 'x', '39-99'], L) == [(10, 24), (40, 44), (190, 199)]
assert parts.picked(None, L) is None and parts.picked([], L) is None and parts.picked(['99'], L) is None
for ref, want in {'3 "w2x1 w2x2" - 4 "w3x0 w3x1"': [(11, 16)], '3 "W2x3" - 3 "w2x4"': [(13, 14)], '3 "not said" - 4': [(10, 19)], '3 "w2x4" - 3 "w2x0"': None, '3-3 "w2x1"': [(10, 11)], '3 \u201cw2x3\u201d \u2013 4': [(13, 19)]}.items():
    assert parts.picked([ref], L) == want, (ref, parts.picked([ref], L))
for keep in ([(10, 24), (40, 44), (190, 194)], [(0, 4), (195, 199)], [(0, 4)], [(195, 199)], [(0, 199)], [(25, 29), (35, 39)], [(12, 21), (33, 41)]):
    c = parts.cuts(L, keep, dur); want = [w for i, j in keep for w in words[i:j + 1]]
    assert parts.picked(parts.told(L, want), L) == keep, parts.told(L, want)
    assert parts.stays(words, c['start'], c['end'], c['drop']) == want, (keep, c)
    prep.MINE.update(drop=c['drop'], keep=[]); s, z = c['start'] or 0, c['end'] or dur + 1      # and the real cutter keeps the same words, whole
    segs = prep.by_hand(prep.segments([dict(w, t0=w['t0'] - s, t1=w['t1'] - s) for w in words if s <= w['t0'] and w['t1'] <= z], z - s), s, z - s)
    for w in words:
        in_ = sum(max(min(w['t1'], y + s) - max(w['t0'], x + s), 0) for x, y in segs) / (w['t1'] - w['t0'])
        assert (in_ > 0.99) if w in want else in_ < 0.01, (keep, w, in_)
    assert abs(sum(y - x for x, y in segs) - parts.seconds(want)) < 1, (keep, segs)
prep.MINE.update(drop=[], keep=[])
assert parts.cuts(L, [(0, 199)], dur) == dict(start=None, end=None, drop=[])

q = lambda *s: parts.cuts(L, [(10, 24)], dur, s)             # line 3 starts at 7.0, line 5 ends at 14.98: the cuts go into the pauses that are heard
assert q((6.5, 6.9), (15.2, 15.9)) == dict(start=6.8, end=15.38, drop=[]) and q((1, 2)) == q(), q((6.5, 6.9), (15.2, 15.9))
db = [-60.0] * 100 + [-15.0] * 100 + [-60.0] * 30 + [-15.0] * 100
assert [(round(x, 2), round(y, 2)) for x, y in parts.pauses(db, 5)] == [(5, 6), (7, 7.3)] and parts.pauses([]) == []

fx = lambda type, t0, t1: dict(type=type, t0=t0, t1=t1)
got = parts.fit([fx('hook', 0, 2.2), fx('zoom', 21, 22), fx('flash', 31, 31.5), fx('title', 0, 2)], 20, 60, [[24, 40]])
assert got == [fx('hook', 20, 22.2), fx('zoom', 21, 22), fx('title', 20, 22)], got
assert parts.fit([fx('hook', 0, 2.2)], 20, 60, [[21, 40]]) == [fx('hook', 20, 41.2)], 'a hook goes on after the cut'

asked = []
def suggest(*answers, **kw):
    asked.clear(); todo = list(answers)
    a.provider = lambda: 'gemini'; a.chosen = lambda p: 'x'; a.taste = lambda: []; a.remember = lambda new=(), forget=None: []
    a._call = lambda p, system, user: (asked.append(user), dict(dict(message='ok', template='studio', words=[], effects=[], start=None, end=None), **todo.pop(0)))[1]
    return a.suggest([dict(id='studio', name='Studio')], words, {}, dur, **kw)
r = suggest(dict(parts=['3', '20-22', '39'], seconds=10, words=['w20x1', 'w0x1']), prompt='make it 10 seconds')
assert len(asked) == 1 and len(r['drop']) == 2 and r['cut'] and r['words'] == ['w20x1'] and r['length']['parts'] == 3 and 8 < r['length']['now'] < 13, r
assert 'L40 (' in asked[0] and 'parts' not in r and 'seconds' not in r
r = suggest(dict(parts=['1-30'], seconds=10), dict(parts=['4-8'], seconds=10), prompt='make it 10 seconds')
assert len(asked) == 2 and 'your_answer_was_wrong' in asked[1] and r['length']['now'] < 13, r
r = suggest(dict(parts=['1-5'], seconds=8), dict(parts=['1-30'], seconds=8), prompt='8 seconds')
assert r['length']['now'] < 13, 'a worse second answer is not used'
mine = dict(start='7.5', end='90', drop=[[20, 60]])
r = suggest(dict(parts=None, seconds=None), prompt='bigger captions', current=mine)
assert 'drop' not in r and len(asked) == 1 and '"parts": ["3' in asked[0] and r['start'] == '7.5' and r['end'] == '90' and '"drop"' not in asked[0], 'a small change leaves the cuts alone'
r = suggest(dict(parts=['1-40'], seconds=None), prompt='the whole video again', current=mine)
assert r['drop'] == [] and r['start'] is None and r['end'] is None
print('ok: the best parts of a long video')
