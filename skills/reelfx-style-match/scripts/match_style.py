"""Generate an editable ReelFX plan from one to three local demonstration videos."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from reelfx import demo_match
from reelfx.util import probe


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('target', type=Path, help='Video to edit')
    p.add_argument('timing', type=Path, help='Reference for cuts and transitions')
    p.add_argument('--look', type=Path, help='Caption and grade reference, defaults to timing')
    p.add_argument('--motion', type=Path, help='Graphic reference, defaults to look')
    p.add_argument('--words', type=Path, help='Target words_src.json with relative timestamps')
    p.add_argument('--clock', choices=['exact','fit'], default='fit')
    p.add_argument('--format', choices=['16:9','9:16','4:5'],default='9:16')
    p.add_argument('--fps',type=int,choices=[24,30,60],default=30)
    p.add_argument('--ai',action='store_true',help='Send sampled reference sheets, transcript and prompt to the configured AI')
    p.add_argument('--prompt',default='')
    p.add_argument('--no-graphics',action='store_true')
    p.add_argument('--no-punch',action='store_true')
    p.add_argument('-o','--output',type=Path,required=True)
    a = p.parse_args()
    if a.prompt and not a.ai:
        p.error('A prompt requires --ai. Omit the prompt for a local analysis.')
    if a.output.exists():
        p.error('Choose a new output file to keep your existing edit.')
    words = json.loads(a.words.read_text(encoding='utf-8')) if a.words else []
    if not isinstance(words,list):
        p.error('Expected a JSON array of timed words.')
    req = dict(format=a.format, fps=a.fps, clock=a.clock, graphics=not a.no_graphics,
               ai=a.ai, prompt=a.prompt, words=words, punch=not a.no_punch)
    with tempfile.TemporaryDirectory() as tmp:
        demos = {}
        cache = {}
        for kind,path in zip(demo_match.ROLES,[a.timing,a.look or a.timing,a.motion or a.look or a.timing]):
            path = path.resolve(strict=True)
            if path not in cache:
                directory = Path(tmp)/kind
                directory.mkdir()
                cache[path] = demo_match.inspect(path, directory), directory/'frames.jpg'
            demos[kind] = cache[path]
        result = demo_match.plan(req,demos,probe(a.target)['dur'])
    result.update(captions='none',format=a.format,fps=a.fps)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(f"{len(result['cuts'])} cuts, {len(result['segments'])} layers. Grade {result['grade']}. Saved {a.output}.")
    for warning in result['warnings']:
        print(warning)


if __name__ == '__main__':
    main()
