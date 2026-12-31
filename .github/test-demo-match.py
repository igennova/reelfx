"""Real video analysis, local timing, isolated AI contract and motion safety."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from reelfx import ai_editor, demo_match as dm, motion, over
from reelfx.looks import textfx

def reject(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError('Invalid data accepted')

with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp)/'demo.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=0x142142:s=320x180:r=30:d=6',
                    '-vf',"drawbox=c=0x228475:t=fill:enable='between(t,2,3.99)',drawbox=c=white:t=fill:enable='between(t,1.93,2.06)'",
                    '-c:v','libx264','-pix_fmt','yuv420p',str(src)],check=True)
    data = src.read_bytes()
    reject(lambda: dm.upload(tmp, BytesIO(data), len(data)+1))
    reject(lambda: dm.upload(tmp, BytesIO(b'bad'), 3))
    report = dm.upload(tmp, BytesIO(data), len(data))
    folder = dm.demo_dir(tmp,report['key'])
    assert {f.name for f in folder.iterdir()} == {'frames.jpg','report.json'}
    reject(lambda: dm.demo_dir(tmp,'../demo.mp4'))
    assert report['cuts'][0]['kind']=='dip-to-white' and len(report['cuts'])==2,report['cuts']
    roles = dict.fromkeys(dm.ROLES,report['key'])
    req = dict(duration=3,roles=roles,format='9:16',fps=30,punch=True,words=[dict(w='Hello',t0=.4)])
    with patch.object(ai_editor,'ask',side_effect=AssertionError('local match called an AI')):
        match = dm.project_plan(tmp,req,6)
        assert match['cuts']==[1.,2.] and match['ai'] is False
        assert dm.project_plan(tmp,dict(req,clock='exact'),6)['cuts']==[2.]
        assert any(g.get('text')=='Hello' for g in match['segments'])
        assert all(0<=g['t0']<g['t1']<=3 for g in match['segments'])
        jump = next(g for g in match['segments'] if g['type']=='zoom')
        assert over.layer(jump,0,1,2,1080,1920,{})[2]==[]
        reject(lambda: over.layer(dict(jump,matchScale=9),0,1,2,1080,1920,{}))
    reply = dict(grade='film',caption='mintglass',accent='#abccdd',captionY=99,
                 layers=[dict(kind='badge',text='Hello',t0=.25,t1=1.7,endX=99,endY=95),dict(kind='html')],
                 effects=[dict(preset='soft-snow',t0=1,t1=2),dict(preset='unknown',t0=0,t1=5)],
                 transitions=[dict(index=1,preset='silk-left',seconds=.35)])
    with patch.object(ai_editor,'ask',return_value=(reply,20)) as ask:
        match = dm.project_plan(tmp,dict(req,ai=True,prompt='Animate my words'),6)
        assert len(ask.call_args.args[2])==1
        assert json.loads(ask.call_args.args[1])['cuts']==[1,2]
        assert len([s for s in match['segments'] if s['type']=='vfx'])==1
        assert match['grade']=='film' and match['captionY']==72 and match['warnings']
        badge, = [s for s in match['segments'] if s['type']=='motion']
        assert badge['endY']<=79 and badge['endX']<=88
        assert any(g.get('preset')=='silk-left' for g in match['segments'])
    with patch.object(ai_editor,'ask',return_value=(dict(layers=reply['layers'][:1]),10)) as ask:
        for skill in ('animate','explain','speech'):
            assert motion.generate(dict(req,prompt='Hello',skill=skill))[0]['kind']=='badge'
            assert ('transcript' in json.loads(ask.call_args.args[1]))==(skill=='speech')
        reject(lambda: motion.generate(dict(req,prompt='Hello',skill='wrong')))

# Verify a rightward cover and a moving shape from actual colour samples.
import numpy as np
frames = np.zeros((60,16,28,3),np.uint8)
for n in range(20,41):
    l = round(28*(n-20)/10)
    frames[n,:,max(0,l-28):min(28,l)] = [112,58,236]
wipe, = dm._wipes(frames,30,2,[])
assert wipe['kind']=='silk-right' and abs(wipe['at']-1)<.04
points=[]
for n in range(8):
    f=np.zeros((90,160,3),np.int16)
    f[30:42,20+8*n:40+8*n]=[255,189,40]
    points.append((n*.1,dm._flat_shape(f,160,90)))
track, = dm._tracks(points,1,160,90)
assert track['endX']>track['x'] and track['kind']=='panel'
print('Demo matching, cuts, wipes, tracked shapes and AI layer validation passed.')
