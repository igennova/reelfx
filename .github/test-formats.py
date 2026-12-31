"""Canvas options, real crop paths, audio timing and H.264 output using generated media."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import tempfile
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from reelfx import framing, prep, project
from reelfx.app import server
from reelfx.util import probe


def pixel(path, t, x, y):
    return subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', path, '-frames:v', '1',
                                    '-vf', f'crop=8:8:{x}:{y},scale=1:1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'])


def fixture(folder, vertical=False):
    src = str(folder / ('tall.mp4' if vertical else 'wide.mp4'))
    size = '90x160' if vertical else '160x90'
    box = '0:80:90:80' if vertical else '80:0:80:90'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                    f'color=red:s={size}:r=60:d=1.2,drawbox={box}:blue:t=fill',
                    '-f', 'lavfi', '-i', 'sine=frequency=420:duration=1.2', '-c:v', 'libx264',
                    '-c:a', 'aac', src], check=True)
    return src


assert framing.options({}) == ('9:16', 'smart', 30)
# A close speaker needs a lower centre than a distant speaker with the same hairline.
mask = np.zeros((360, 202))
mask[18:, 88:114] = 1
distant = prep.face_center(mask, .5, .05, .316)
mask[18:, 49:153] = 1
close = prep.face_center(mask, .5, .05, .316)
assert .15 < distant < .18 and .31 < close < .36, (distant, close)
assert framing.environment({'fps': 60})['REELFX_RENDER_FPS'] == '60'
assert framing.brief({'format': '9:16'})['safe_insets_percent']['bottom'] > framing.brief({'format': '16:9'})['safe_insets_percent']['bottom']
assert '1920 by 1080, 24 fps' in framing.instruction(dict(format='16:9', fps=24))
for bad in [dict(format='square'), dict(framing='stretched'), dict(fps=48)]:
    try:
        framing.options(bad)
        raise AssertionError(bad)
    except ValueError:
        pass

# During the first AI edit a format change must reframe the saved result before
# showing it. Only the original job may invoke the AI model.
editor = (ROOT / 'reelfx/app/static/index.html').read_text(encoding='utf-8')
start = editor.index('async function makeOwn(')
make_own = editor[start:editor.index('// something went wrong:', start)]
subprocess.run(['node', '-'], text=True, check=True, input=make_own + """
const assert = require('node:assert/strict');
const S = {project:{id:'one'},drop:[],keep:[]}, requests = [], shown = [];
const initial = {format:'9:16',framing:'smart',fps:30}, changed = {format:'16:9',framing:'fit',fps:24};
let current = initial, models = 0;
const formats = {settings:()=>({...current}),matches:o=>Object.keys(current).every(k=>o[k]===current[k])};
const $ = () => ({style:{},classList:{contains:()=>false}}), trim = () => ({});
const modelOk = async () => models++, chatAdd = () => ({querySelector:()=>({})});
const api = async (_, body) => {
  requests.push(body);
  if (requests.length === 1) current = changed;
  else assert.deepEqual(S.own, {name:'Saved', ...initial});
  return {job:requests.length};
};
const watch = (id,ok) => ok({idea:'Saved',video:'out.mp4',message:'Ready'});
const showProblem = (_,err) => {throw err}, esc = t => t, outSrt = () => {}, setStage = () => {};
const showVid = () => shown.push(S.own);
makeOwn('Start', [], {name:'Test'}).then(() => {
  assert.equal(models, 1);
  assert.deepEqual(requests.map(b=>[b.format,b.fps,b.reframe]), [['9:16',30,false],['16:9',24,true]]);
  assert.deepEqual(shown, [{name:'Saved', ...changed}]);
}).catch(e=>{console.error(e);process.exitCode=1});
""")

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    b, assets = folder / 'build', folder / 'assets'
    b.mkdir()
    assets.mkdir()
    wide, tall = fixture(folder), fixture(folder, vertical=True)

    # A second format can be queued before the first export has created a file.
    # A live preview in between must not claim a number or change its edits.
    (folder / 'edit_03_custom.mp4').touch()
    with patch.object(server, 'project_dir', return_value=tmp), \
         patch.object(server, 'input_file', return_value=(wide, {'duration': 1.2})), \
         patch.object(server, 'new_job', return_value='queued') as jobs:
        for shape, live, style in [('9:16', False, 'bold'), ('16:9', True, 'mintglass'), ('16:9', False, 'pop')]:
            req = dict(id='abcd1234', template='custom', format=shape, live=live, captions_style=style)
            handler = SimpleNamespace(path='/api/render', ours=lambda: True, body=lambda: req,
                                      send_json=lambda response, *args: response)
            result = server.H.do_POST(handler)
            assert result == {'job': 'queued'}, result
        first, preview, second = [call.kwargs for call in jobs.call_args_list]
        assert Path(first['out']).name == 'edit_04_custom.mp4'
        assert Path(second['out']).name == 'edit_05_custom.mp4'
        for job_args, style in [(first, 'bold'), (preview, 'mintglass'), (second, 'pop')]:
            job_args['before']()
            edits = json.loads((Path(job_args['work']) / 'edits.json').read_text())
            assert edits['captions'] == style

    # Reproduce a cancellation after the worker exits, while collecting the result.
    job = dict(kind='render', status='running')
    def cancel():
        job['cancelled'] = True
        return dict(video='stale.mp4')

    with patch.object(server, 'SELF', [sys.executable, '-c']), patch.object(server, 'update'):
        server._run(job, ['pass'], str(folder / 'job.log'), cancel, None)
    assert job['status'] == 'error' and job['error'] == 'Cancelled' and 'result' not in job

    def render(src, mode, w, h, keys=.5):
        os.environ['REELFX_FRAMING'] = mode
        return prep.render_cam(src, b, assets, probe(src), [(0, .5), (.7, 1.2)], w, h, keys)

    # Exactly the same input, canvas and cuts. A framing change must invalidate the camera cache.
    for mode in ['fit', 'blur', 'fill']:
        cam = render(wide, mode, 180, 320)
        edge = pixel(cam, .2, 20, 16)
        assert (max(edge) < 12) == (mode == 'fit'), (mode, edge)
        assert pixel(cam, .2, 25, 150)[0] > 200
        assert pixel(cam, .2, 150, 150)[2] > 200
        if mode == 'blur':
            assert 25 < max(pixel(cam, .2, 86, 16)) < 180

    for src, w, h in [(wide, 180, 320), (tall, 320, 180)]:
        cam = render(src, 'smart', w, h, [[0, .2, 0], [.7, .8, 1]])
        assert pixel(cam, .2, w//2, h//2)[0] > 200
        assert pixel(cam, .8, w//2, h//2)[2] > 200

    for shape, fps in [('16:9', 24), ('9:16', 30), ('9:16', 60)]:
        w, h = framing.SIZES[shape]
        cam = render(tall if w > h else wide, 'fit', w, h)
        # Use the generated camera file as the renderer's output. The worker
        # itself must now check and, if needed, convert the finished file.
        with patch.dict(os.environ, framing.environment(dict(format=shape, fps=fps))), patch.object(project, 'npx_hf'):
            project.render(tmp, cam)
        streams = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-of', 'json',
                             '-show_entries', 'stream=codec_name,width,height,avg_frame_rate,duration', cam]))['streams']
        video, audio = streams
        assert (video['codec_name'], video['width'], video['height'], video['avg_frame_rate']) == ('h264', w, h, f'{fps}/1'), streams
        assert audio['codec_name'] == 'aac'
        assert abs(float(video['duration']) - float(audio['duration'])) <= 1/fps, streams
        assert abs(float(audio['duration']) - 1) < .03, streams

print('Format selection, both tracking axes, Fit, Fill, Background blur and 24/30/60 fps exports passed.')
