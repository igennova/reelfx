"""`reelfx doctor`: check every dependency and say exactly how to fix what's missing.
`reelfx doctor --fix` also downloads a Whisper model when none is found."""
import os, shutil, subprocess, sys, urllib.request

MODEL_URL = 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin'
MODEL_DIR = os.path.expanduser('~/.cache/reelfx')
_C = sys.stdout.isatty()
OK, BAD, WARN = [f'\033[{c}m{m}\033[0m' if _C else m for c, m in (('32', '✓'), ('31', '✗'), ('33', '!'))]


def _ver(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr).strip() else ''
    except Exception:
        return ''


def _model():
    try:
        from .util import whisper_model
        return whisper_model()
    except SystemExit:
        return None


def download_model(url=MODEL_URL, dest_dir=MODEL_DIR):
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, url.rsplit('/', 1)[1])
    tmp = dest + '.part'
    print(f'downloading {os.path.basename(dest)} (~1.6 GB) -> {dest_dir}')
    with urllib.request.urlopen(url) as r, open(tmp, 'wb') as f:
        total, done = int(r.headers.get('Content-Length') or 0), 0
        while chunk := r.read(1 << 20):
            f.write(chunk); done += len(chunk)
            if total:
                print(f'\r  {done * 100 // total:3d}%  {done >> 20} / {total >> 20} MB', end='', flush=True)
    os.replace(tmp, dest)
    print('\n  done')
    return dest


def main(fix=False):
    rows, bad = [], 0

    def check(name, ok, detail, hint='', optional=False):
        nonlocal bad
        mark = OK if ok else (WARN if optional else BAD)
        bad += (not ok and not optional)
        rows.append(f' {mark} {name:<14} {detail}' + (f'\n      -> {hint}' if not ok and hint else ''))

    py = sys.version_info
    check('python', py >= (3, 10), f'{py.major}.{py.minor}.{py.micro}', 'install Python 3.10+')
    try:
        import numpy
        check('numpy', True, numpy.__version__)
    except ImportError:
        check('numpy', False, 'not installed', 'run ./install.sh (creates .venv with numpy)')
    for tool, hint in [('ffmpeg', 'brew install ffmpeg'), ('ffprobe', 'brew install ffmpeg'),
                       ('node', 'brew install node  (Node 18+)'), ('npx', 'brew install node'),
                       ('whisper-cli', 'brew install whisper-cpp')]:
        p = shutil.which(tool)
        check(tool, bool(p), ('found' if tool == 'whisper-cli' else _ver([tool, '-version' if tool.startswith('ff') else ('-h' if tool == 'whisper-cli' else '--version')])[:60] or p) if p else 'not found', hint)
    if shutil.which('node'):
        v = _ver(['node', '--version']).lstrip('v')
        major = int(v.split('.')[0]) if v[:1].isdigit() else 0
        if major and major < 18:
            check('node version', False, v, 'Node 18+ needed for HyperFrames')

    m = _model()
    if not m and fix:
        m = download_model()
    check('whisper model', bool(m), m or 'none found',
          f'reelfx doctor --fix   (downloads large-v3-turbo to {MODEL_DIR}), or set REELFX_WHISPER_MODEL')

    from .util import HF
    if shutil.which('npx'):
        v = _ver(['npx', '--yes', HF, '--version'])
        check('hyperframes', bool(v), f'{HF} {v}'.strip(), 'needs network the first time: npx --yes ' + HF + ' --version')

    pose = os.path.exists(os.path.expanduser('~/.reelfx/pose/bin/python')) and os.path.exists(os.path.expanduser('~/.reelfx/pose_landmarker_lite.task'))
    check('pose tracker', pose, 'ready' if pose else 'not set up (only for fx xray)',
          'python3.12 -m venv ~/.reelfx/pose && ~/.reelfx/pose/bin/pip install mediapipe && curl -L -o ~/.reelfx/pose_landmarker_lite.task '
          'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task', optional=True)
    from . import library
    n = len(library.index())
    check('asset library', True, f'{n} assets ({len(library.dirs())} folders)' + ('' if library.dirs() else ' - add yours: reelfx library add DIR'))
    for k, what in (('FREESOUND_API_KEY', 'fetch SFX'), ('PIXABAY_API_KEY', 'fetch VFX overlays')):
        check(k.lower().replace('_api_key', ' key'), bool(os.environ.get(k)), 'set' if os.environ.get(k) else f'not set (only to {what})',
              f'free key, then export {k}=...', optional=True)
    flux = shutil.which('mflux-generate') or os.path.exists(os.path.expanduser('~/.venvs/flux/bin/mflux-generate'))
    check('mflux', flux, 'found' if flux else 'not found (only for worldswap --prompt)', 'pip install mflux', optional=True)
    gain = os.environ.get('REELFX_SFX', '0.4 (default)')
    rows.append(f'   {"sfx gain":<14} {gain}')

    print('reelfx doctor\n' + '\n'.join(rows))
    print(f'\n{"all good - ready to edit." if not bad else f"{bad} problem(s) - fix the lines marked ✗ and run reelfx doctor again."}')
    return 1 if bad else 0
