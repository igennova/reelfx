"""Test the motion skill's cue plans and chart dependencies without a media render."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'skills/reelfx-motion/scripts'))
import plan_motion as motion
from reelfx import ai_editor, maker, motion as graphics, over, prep, project
from reelfx.app import server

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
_, escaped = motion.comparison(dict(manual, labels=['</script>', '<!--<script>']))
embedded = maker.html(dict(escaped, js='if (1 < 2) {}'), 360, 640, 1, [], [])
script = embedded.split('<script>')[-1].split('</script>')[0]
assert '<' not in script and r'1 \u003c 2' in script
payload, _ = json.JSONDecoder().raw_decode(script.split(', D = ', 1)[1])
assert payload['data'] == escaped['data']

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

# AI Motion returns data-only layers. Never send the video path to the model.
raw = [dict(kind='bar', color='#23ffab', t0=.2, t1=2, size=35, enter='wipe'),
       dict(kind='text', text='नमस्ते </script>', t0=.4, t1=2, x=25, endX=70, js='unused')]
request = dict(prompt='An animated Hindi title', format='9:16', duration=2, fps=24, file='private.mp4')
with patch.object(ai_editor, 'ask', return_value=(dict(layers=raw), 50)) as ask:
    result = graphics.generate(request)
    brief = json.loads(ask.call_args.args[1])
    assert brief['canvas']['width'] == 1080 and brief['canvas']['fps'] == 24
    assert 'file' not in brief and 'private.mp4' not in ask.call_args.args[1]
    assert result[1]['text'] == raw[1]['text'] and result[1]['endY'] == 25 and 'js' not in result[1]
    assert graphics.generate(dict(request, layers=result, format='16:9')) == result
    brief = json.loads(ask.call_args.args[1])
    assert brief['layers'] == result and brief['canvas']['width'] == 1920
with patch.object(ai_editor, 'ask', return_value=(dict(layers=[dict(raw[0], anchor='Launch')]), 50)):
    assert graphics.generate(request)[0]['anchor'] == 'Launch'

for invalid in [[], raw*7, [None], [dict(kind='html')], [dict(kind='text', text=' ')],
                [dict(raw[0], color='url(x)')], [dict(raw[0], enter='script')], [dict(raw[0], size=float('nan'))],
                [dict(raw[0], t0=1.99)], [dict(raw[0], t1=5)], [dict(raw[0], x=-1)]]:
    try:
        graphics.layers(invalid, 2)
    except ValueError:
        continue
    raise AssertionError(invalid)

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    (work / 'build').mkdir()
    timeline = dict(W=360, H=640, duration=1.5, segments=[[0,.8,0],[1.3,2,.8]], words=[])
    (work / 'build/timeline.json').write_text(json.dumps(timeline))
    project.write(tmp, project.page(360, 640, 1.5, '', '<div id="stage"></div>', []), 'test')
    overlay = server.with_files('abcdabcd', [dict(g, type='motion', motionGroup='editor') for g in result])
    assert 'motionGroup' not in overlay[1]
    over.save(tmp, overlay)
    assert over.apply(tmp) == 2
    page = (work/'index.html').read_text(encoding='utf-8')
    assert r'\u003c/script>' in page and 'unused' not in page
    assert 'id="motion-1" class="clip" data-start="0.400" data-duration="1.100"' in page
    assert page.count('ReelMotion.bind(') == 2

# Simulate the renderer's read after setting a tween's starting position.
painter = (root/'reelfx/app/static/motion-view.js').read_text(encoding='utf-8')
subprocess.run(['node','-'], input=painter + '\nconst g = ' + json.dumps(result[1]) + ';\n' + """
const assert = require('node:assert/strict');
const el = {style:{},offsetWidth:100,offsetHeight:50};
const document = {createElement:()=>el}, parent = {append:()=>{}};
const tl = {fromTo(clock,from,to,start) {
  assert.equal(el.hidden,true);
  clock.at = from.at;
  const a = clock.at;
  assert.equal(a,0);
  clock.at = a+(to.at-a)*.25;
  assert.equal(el.hidden,false);
  assert.equal(el.style.opacity,1);
  assert.equal(el.textContent,g.text);
  const quarter = el.style.left;
  clock.at = .75;
  assert(parseFloat(el.style.left)>parseFloat(quarter));
  clock.at = 1;
  assert.equal(el.hidden,true);
  clock.at = .25;
  assert.equal(el.style.left,quarter);
}};
ReelMotion.bind(tl,parent,g,1080,1920,.4,1.6);
""", text=True, check=True)
print('ok: AI Motion prompt, revisions, validation, timeline cuts and bidirectional playback')
