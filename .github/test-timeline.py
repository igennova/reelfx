"""Regression checks for moving an existing caption, positioning a new title, and rearranging a split source."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from reelfx import merge, over, project, srt
from reelfx.app import server


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    (work / 'build').mkdir()
    timeline = dict(W=360, H=640, duration=3, segments=[[0, 1, 0], [2, 4, 1]], words=[])
    (work / 'build/timeline.json').write_text(json.dumps(timeline))
    page = project.page(360, 640, 3, '', '<div id="hook" class="clip tx" data-start="0" data-duration="1">Intro</div>', [])
    project.write(tmp, page, 'test')
    over.save(tmp, [
        dict(type='title', target='hook', x=0, y=0.25, t0=0, t1=4),
        dict(type='title', target='caption', x=0.1, y=-0.25, t0=2.5, t1=2.6),
        dict(type='title', target='caption', x=-0.1, y=0, t0=1.2, t1=1.3),
        dict(type='title', text='Hello', titleIndex=2, shift=dict(x=0.125, y=0.2), t0=0, t1=1),
    ])
    over.apply(tmp)
    html = (work / 'index.html').read_text(encoding='utf-8')
    assert 'data-title-index="2"' in html and 'translate:45.000px 128.000px' in html
    shifts = json.loads(re.search(r'ReelText.apply\(document.getElementById\("root"\), (.+)\);', html)[1])
    assert len(shifts) == 2 and shifts[1]['at'] == 1.5
    # Use the actual player code to verify match priority, frame scaling and preservation of animation.
    layout = (root / 'reelfx/app/static/text-layout.js').read_text(encoding='utf-8')
    editor = (root / 'reelfx/app/static/index.html').read_text(encoding='utf-8')
    move_segs = editor[editor.index('function moveSegs('):editor.index('function moveSpans(')]
    subprocess.run(['node', '-'], input=layout + '\n' + move_segs + '\nconst positions = ' + json.dumps(shifts) + ';\n' + """
const assert = require('node:assert/strict');
const layer = {target:'caption',a:1.5,el:{style:{transform:'scale(1.2)'}}};
const all = {target:'captions',x:0,y:0.2};
const pos = ReelText.match(layer, [all,...positions]);
assert.equal(pos,positions[1]);
assert.equal(ReelText.match({...layer,a:2.5}, [all,...positions]),all);
ReelText.move({dataset:{width:360,height:640}},layer,pos);
assert.equal(layer.el.style.translate,'36px -160px');
assert.equal(layer.el.style.transform,'scale(1.2)');
ReelText.move({},layer,null);
assert.equal(layer.el.style.translate,'');
const bounded = {el:{dataset:{limit:'[-0.1,0.1,-0.2,0.1,0.6]'},
  ownerDocument:{documentElement:{dataset:{resolution:'portrait'}}}}};
const requested = {x:0.3, y:0.4};
const safe = ReelText.limit(bounded,requested);
assert(Math.abs(safe.x - 0.03) < 1e-6 && safe.y === .1);
assert.deepEqual(requested,{x:.3,y:.4});

// Move the opening two seconds to the end. The voiceover crosses the split.
const voice = {type:'audio',t0:1,t1:5,offset:0.5,length:10};
const title = {type:'title',t0:1,t1:5,shift:{x:0.2,y:0.3}};
const music = {type:'audio',t0:0,t1:6,offset:0,length:10};
const order = [[2,4],[4,6],[0,2]].map(was=>({was}));
const moved = moveSegs([voice,title,music], order, [{start:0},{start:2},{start:4}], 6,6);
assert.deepEqual(moved.map(g=>[g.type,g.t0,g.t1,g.offset]), [
  ['audio',5,6,0.5],['audio',0,3,1.5],['title',5,6,undefined],['title',0,3,undefined],['audio',0,6,0]
]);
assert.deepEqual(moved[3].shift,title.shift);
const removed = [];
const kept = moveSegs([voice,music,{type:'title',t0:0,t1:1}], order.slice(0,2), [{start:0},{start:2}],6,4,removed);
assert.deepEqual(kept.map(g=>[g.t0,g.t1,g.offset]),[[0,3,1.5],[0,4,0]]);
assert.equal(removed.length,1);
""", text=True, check=True)

    # Put the third second first and remove the middle second. Captions follow their source.
    server.PROJ = tmp
    old, new = 'aaaa1111', 'bbbb2222'
    src, joined = work / old / 'test.mp4', work / new / 'joined.mp4'
    src.parent.mkdir()
    (src.parent / 'project.json').write_text(json.dumps(dict(file=src.name)))
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                    'color=red:s=180x320:d=2:r=30[a];color=blue:s=180x320:d=1:r=30[b];[a][b]concat=n=2:v=1:a=0',
                    '-c:v', 'libx264', str(src)], check=True)
    Path(srt.beside(str(src))).write_text('1\n00:00:00,100 --> 00:00:00,700\nFirst\n\n2\n00:00:02,100 --> 00:00:02,700\nLast\n')
    cuts = [(2, 3), (0, 1)]
    merge.merge([str(src)] * 2, str(joined), cuts=cuts)
    server.carry(old, new, list(zip(cuts, (0, 1))))
    text = Path(srt.beside(str(joined))).read_text()
    assert text.index('Last') < text.index('First')
    # AI chat needs both the edited words and the new edit decisions.
    (joined.parent / 'project.json').write_text(json.dumps(dict(file=joined.name)))
    build = src.parent / 'plan/build'
    build.mkdir(parents=True)
    (build / 'words_src.json').write_text(json.dumps([
        dict(w='First', t0=.1, t1=.7), dict(w='Last', t0=2.1, t1=2.7)]))
    server.retime_words(old, new, moved=list(zip(cuts, (0, 1))), duration=2)
    summary = server.plan_summary(new)
    assert summary['words'] == ['Last', 'First'] and summary['edl']['hook']['text'].startswith('Last')
    clock = dict(start=0, end=3, speed=2, endSpeed=2, reverse=False, length=1.5)
    timed = server.retime_words(old, 'eeee5555', clock=clock, duration=1.5)
    assert timed[1]['t0'] == 1.05
    decisions = json.loads((work / 'eeee5555/plan/build/edl.json').read_text())
    assert decisions['hook']['text'].startswith('First')
    server.retime_words(old, 'ffff6666', moved=[((0, 1), 0), (None, 1)], duration=2)
    assert not (work / 'ffff6666/plan/build/edl.json').exists()
    for at, channel in [('0.5', 2), ('1.5', 0)]:
        rgb = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', at, '-i', str(joined), '-vf', 'scale=1:1',
                                       '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'])
        assert rgb[channel] > 210 and rgb[2 - channel] < 40, (at, rgb)
print('Timeline positions, cuts and clip order passed')
