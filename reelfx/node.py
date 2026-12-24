"""Node.js for HyperFrames, which draws every video and needs Node 22 or newer.

Many computers have an older one first on their PATH (nvm keeps the one you picked years ago), often with a newer one beside it. So
reelfx looks for a good one itself, and when there is none it gets its own copy from nodejs.org, once, in ~/.reelfx/node. Nothing else on
the computer changes: only the programs reelfx starts see it."""
import glob, io, os, platform, re, shutil, subprocess, sys, tarfile, time, zipfile
from .util import WIN, log

NEED = 22
HOME = os.path.expanduser('~/.reelfx/node')
VERSION = 'v22.22.3'
SHA = {'darwin-arm64': '0da7ff74ef8611328c8212f17943368713a2ad953fb7d89a8c8a0eae87c23207', 'darwin-x64': '45830ba752fa0d892c6dcd640946669801293cac820a33591ded40ac075198ec',
       'linux-arm64': 'cc8bc82b2dd0b595c3b95a4c3c9c8c350907cff011afbdee3d1379e812e1e3e3', 'linux-x64': 'c7a10d6816da8eaaa7534dd73c71c6e2b2c391dbbf845e364902d156615dd1b8',
       'win-arm64': '00be129a09e8872cd52d3bb8bba12412c5733d2224123a482a2dca4a6fbf2586', 'win-x64': '6c8d54f635feff4df76c2ca80f45332eb2ff57d25226edce36592e51a177ee33'}
URL = 'https://nodejs.org/dist/'
_USED = None


def major(folder):
    """The version of the Node in a folder, 0 when there is none that works (npx has to be there too)."""
    node, npx = (os.path.join(folder, n) for n in (('node.exe', 'npx.cmd') if WIN else ('node', 'npx')))
    if not (os.path.exists(node) and os.path.exists(npx)):
        return 0
    try:
        m = re.match(r'v(\d+)\.', subprocess.run([node, '--version'], capture_output=True, text=True, timeout=20).stdout.strip())
        return int(m.group(1)) if m else 0
    except (OSError, subprocess.SubprocessError):
        return 0


def _newest(pattern):
    num = lambda p: [int(x) for x in re.findall(r'\d+', re.sub(r'^.*?(v?\d+\.\d+\.\d+|node@\d+).*$', r'\1', p))]
    return sorted(glob.glob(os.path.expanduser(pattern)), key=num, reverse=True)


def folders():
    """Where a Node may be, the ones people choose themselves first."""
    if WIN:
        env = lambda k: os.environ.get(k) or 'C:\\none'
        return [os.path.join(env('ProgramFiles'), 'nodejs'), *_newest(os.path.join(env('APPDATA'), 'nvm', 'v*')),
                *_newest(os.path.join(env('LOCALAPPDATA'), 'Volta', 'tools', 'image', 'node', '*')), *_newest(os.path.join(HOME, '*'))]
    return ['/opt/homebrew/bin', '/usr/local/bin', '/usr/bin', *_newest('~/.nvm/versions/node/v*/bin'), *_newest('/opt/homebrew/opt/node@*/bin'),
            *_newest('/usr/local/opt/node@*/bin'), *_newest('~/.volta/tools/image/node/*/bin'), *_newest('~/.local/share/fnm/node-versions/*/installation/bin'),
            *_newest('~/Library/Application Support/fnm/node-versions/*/installation/bin'), *_newest(f'{HOME}/*/bin')]


def find():
    """-> the folder of a Node that is new enough, '' when the one on PATH already is, None when this computer has none."""
    now = shutil.which('node')
    if now and shutil.which('npx') and major(os.path.dirname(now)) >= NEED:
        return ''
    return next((d for d in folders() if major(d) >= NEED), None)


def _download():
    from .model import _fetch, _lock
    kind = ('win' if WIN else 'darwin' if sys.platform == 'darwin' else 'linux') + ('-arm64' if platform.machine().lower() in ('arm64', 'aarch64') else '-x64')
    name = f'node-{VERSION}-{kind}'
    os.makedirs(HOME, exist_ok=True)
    with open(HOME + '.lock', 'w') as f:
        while not _lock(f):                                # another job is getting it
            time.sleep(0.5)
        d = find()
        if d is not None:
            return d
        log('node: getting it (50 MB, only this once)')
        data = _fetch(f'{URL}{VERSION}/{name}.' + ('zip' if WIN else 'tar.gz'), SHA[kind], 'Node.js, which draws the video,')
        tmp = os.path.join(HOME, '.new'); shutil.rmtree(tmp, ignore_errors=True)
        try:
            if WIN:
                zipfile.ZipFile(io.BytesIO(data)).extractall(tmp)
            else:
                with tarfile.open(fileobj=io.BytesIO(data)) as t:      # (checked above: it is the file nodejs.org made)
                    t.extractall(tmp, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
            shutil.rmtree(os.path.join(HOME, name), ignore_errors=True)
            os.replace(os.path.join(tmp, name), os.path.join(HOME, name))
        except OSError as e:
            sys.exit(f'reelfx: could not save Node.js in {HOME}: {e.strerror or e}')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        log('node: ready')
        d = find()
        if d is None:
            sys.exit('reelfx: Node.js does not start on this computer. Install Node 22 or newer from https://nodejs.org, then try again.')
        return d


def use():
    """Puts a good Node first for everything this process starts. Called before HyperFrames runs."""
    global _USED
    if _USED is None:
        d = find()
        _USED = _download() if d is None else d
        if _USED:
            os.environ['PATH'] = _USED + os.pathsep + os.environ.get('PATH', '')
            log(f'node: using the one in {_USED}')
    return _USED
