"""Test the motion skill's cue plans and chart dependencies without a media render."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'skills/reelfx-motion/scripts'))
import plan_motion as motion
from reelfx import maker, prep

words = [dict(w=w, t0=t, t1=t + 0.4) for w, t in
         [('40', 1), ('Minutes,', 1.4), ('now', 4), ('10', 4.4), ('minutes.', 4.8), ('தமிழ்', 5.5)]]
chart = dict(type='compare', phrase='10 minutes', duration=2.5, labels=['Before', 'Now'], values=[40, 10], unit='min')
zoom = dict(type='zoom', phrase='minutes', occurrence=1)
text = dict(type='text', style='highlight', phrase='MINUTES', occurrence=2)
plan, effects = motion.compile_plan(dict(captions='studio', cues=[text, chart, zoom]), words, 7)
first, compare, last = plan['segments']
assert first == dict(type='zoom', t0=1.4, t1=1.8)
assert last == dict(type='text', style='highlight', t0=4.8, t1=5.2)
assert compare['t0'] == 4.4 and compare['t1'] == 6.9 and compare['type'] == 'made'
assert not maker.needs_person(effects[compare['id']])
cuts, duration = prep.cutmap([(0, 2), (4, 7)])
assert prep.to_cut(compare['t0'], cuts, duration) == 2.4
overlay, _ = motion.compile_plan(dict(cues=[zoom, chart]), words, 7, overlay=True)
assert overlay == dict(effects=[first, compare])
timed, _ = motion.compile_plan(dict(cues=[dict(type='bw', at=0, duration=1)]), [], 1)
assert timed['segments'] == [dict(type='bw', t0=0, t1=1)]
mixed, _ = motion.compile_plan(dict(cues=[dict(type='zoom', phrase='தமிழ்', shift=-0.1)]), words, 7)
assert mixed['segments'][0]['t0'] == 5.4

# A one-second comparison may start off a whole second. Text is data, even
# when a label contains a word forbidden in executable effect code.
manual = dict(type='compare', at=.4, duration=1, labels=['Manual worker', 'AI'], values=[40, 10], unit='min')
one, charts = motion.compile_plan(dict(cues=[manual]), [], 2)
key = one['segments'][0]['id']
effect = charts[key]
assert effect['data']['labels'] == manual['labels'] and 'Manual worker' not in effect['js']
assert maker.problem(effect) is None and maker.problem(dict(effect, js='fetch("x")'))
assert motion.comparison(dict(manual, unit='location'))[0] != key
_, escaped = motion.comparison(dict(manual, labels=['</script>', 'AI']))
assert r'<\/script>' in maker.html(escaped, 360, 640, 1, [], [])

for cues, reason, overlay in [
    ([dict(manual, duration=.999)], 'at least a second', False),
    ([dict(type='zoom', phrase='minutes')], 'occurrence', False),
    ([dict(zoom, occurrence=3)], 'occurrence', False),
    ([dict(zoom, phrase='missing')], 'no match', False),
    ([dict(zoom, duration=10)], 'range', False),
    ([dict(zoom, duration=float('nan'))], 'finite', False),
    ([text, text], 'overlapping', False),
    ([text], 'unsupported', True),
    ([dict(chart, values=[-1, 4])], 'non-negative', False),
    ([dict(chart, values=[0, 0])], 'non-negative', False),
    ([dict(zoom, type='coil'), dict(zoom, type='helix')], 'coil or helix', False),
]:
    try:
        motion.compile_plan(dict(cues=cues), words, 7, overlay)
    except ValueError as e:
        assert reason in str(e), e
    else:
        raise AssertionError(cues)

with tempfile.TemporaryDirectory() as tmp, patch.object(maker, 'HOME', tmp):
    folder = Path(tmp)
    brief, src = folder / 'cues.json', folder / 'words.json'
    brief.write_text(json.dumps(dict(cues=[chart, zoom])), encoding='utf-8')
    src.write_text(json.dumps(words), encoding='utf-8')
    for run in ('a', 'b'):
        out = folder / run / 'over.json'
        with patch.object(sys, 'argv', ['plan_motion.py', str(brief), '--words', str(src),
                                        '--duration', '7', '--overlay', '-o', str(out)]):
            motion.main()
        assert json.loads(out.read_text(encoding='utf-8')) == dict(effects=[first, compare])
    assert len(list(folder.glob('motion-*.json'))) == 1
    saved = maker.load(compare['id'])
    assert saved['js'] == effects[compare['id']]['js']
    assert saved['data'] == effects[compare['id']]['data'] and maker.problem(saved) is None
print('ok: speech timing, overlay plans, invalid cues and chart reuse')
