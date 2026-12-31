"""Exercise shared template packs without calling the AI provider or exporting media."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from reelfx import ai_editor, over, pack_library, project
from reelfx.looks import textfx

packs, errors = pack_library.catalog(None)
assert not errors
assert len(pack_library.caption_names(packs)) == len(textfx.STYLES) + 12
assert len(packs['vfx']) == 50 and len(packs['transitions']) == 30
assert not set(textfx.STYLES).intersection(packs['captions'])
words = [[dict(w='Test <title>', t0=0.1, t1=1.5)]]
for style, preset in packs['captions'].items():
    for width, height in [(1080, 1920), (1920, 1080)]:
        css, body, js = textfx.render(style, words, width, height)
        assert preset['color'] in css and preset['font'] in css
        assert 'packCap ' + preset['effect'] in body[0] and '&lt;title&gt;' in body[0]
        assert 'data-lit' in js[0] and 'data-said' in js[0]
        assert ('bottom:' in css) == (height > width)

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    local = work / 'vfx'
    local.mkdir()
    snow = packs['vfx']['soft-snow']
    private = dict(snow, id='pink-snow', color='#ffbbcc')
    (local / 'extra.json').write_text(json.dumps([private]))
    for key, invalid in [('effect', 'not-a-painter'), ('color', 'pink'), ('seconds', -4), ('id', 'soft-snow')]:
        (local / (key+'.json')).write_text(json.dumps([{**private, 'id':'bad-'+key, key:invalid}]))
    custom, errors = pack_library.catalog(work)
    assert len(errors) == 4 and custom['vfx']['pink-snow'] == private
    assert custom['vfx']['soft-snow'] == snow and 'pink-snow' not in ai_editor.VISUAL_STYLES['vfx']
    for invalid in [dict(intensity=2), dict(color='red'), dict(preset='missing')]:
        try:
            pack_library.visual({**dict(type='vfx', preset='soft-snow'), **invalid}, packs)
        except ValueError:
            pass
        else:
            raise AssertionError(invalid)

    # Trimmed source times must be mapped to the same cut clock as captions and audio.
    (work / 'build').mkdir()
    timeline = dict(W=360, H=640, duration=3, segments=[[0,1,0],[2,4,1]], words=[])
    (work / 'build/timeline.json').write_text(json.dumps(timeline))
    project.write(tmp, project.page(360, 640, 3, '', '<div></div>', []), 'test')
    over.save(tmp, [dict(type='vfx', preset='soft-snow', color='#991133', intensity=.6, t0=2.25, t1=3.25),
                    dict(type='transitions', preset='silk-left', t0=.6, t1=2.4)])
    over.apply(tmp)
    html = (work / 'index.html').read_text(encoding='utf-8')
    assert html.count('const ReelPack =') == 1 and html.count('ReelPack.bind(') == 2
    assert 'data-start="1.250" data-duration="1.000"' in html and '#991133' in html
    assert 'data-start="0.600" data-duration="0.800"' in html

result = ai_editor._clean(dict(template='custom', captions_style='mintglass', effects=[
    dict(type='vfx', style='soft-snow', t0=0, t1=3),
    dict(type='transitions', style='silk-left', t0=1, t1=1.7),
    dict(type='vfx', style='silk-left', t0=0, t1=1),
]), [dict(id='custom')], {}, 4)
assert result['captions_style'] == 'mintglass'
assert [g['preset'] for g in result['effects']] == ['soft-snow','silk-left']

# Record canvas operations and verify every painter produces a repeatable, animated frame.
painter = (root / 'reelfx/app/static/pack-view.js').read_text(encoding='utf-8')
subprocess.run(['node','-'], input=painter+'\nconst packs='+json.dumps(packs)+';\n'+r"""
const assert=require('node:assert/strict');
let ops=[];
const gradient={addColorStop:(...args)=>ops.push(args)};
const ctx=new Proxy({}, {set(_,k,v){ops.push([k,v]);return true;},get(_,key){return (...args)=>{
  assert.ok(!args.some(x=>typeof x==='number'&&!Number.isFinite(x)),key);
  ops.push([key,...args]);
  return gradient;
}}});
const c={width:304,height:178,getContext:()=>ctx};
function frame(spec,p){
  ops=[];ReelPack.draw(c,spec,p);
  assert.ok(ops.some(([k])=>['fill','stroke','fillRect','fillText'].includes(k)),spec.id);
  return JSON.stringify(ops);
}
for(const kind of ['vfx','transitions'])for(const item of Object.values(packs[kind])){
  const spec={...item,kind};
  const start=frame(spec,.115);
  assert.notEqual(frame(spec,.55),start,spec.id);
  assert.equal(frame(spec,.115),start,spec.id);
}
""", text=True, check=True)
print('Template library, caption styles, AI selection, cut timing and canvas painters passed.')
