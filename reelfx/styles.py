"""Style presets: one JSON file = one editing style (look/effect, format, captions, SFX level, notes for the agent).

Built-ins live in reelfx/presets/. Your own go in ~/.config/reelfx/styles/ (same name overrides a built-in).
  reelfx styles                         list them
  reelfx styles new mine --from cinematic   copy one to edit
  reelfx edit clip.mp4 --style mine     use it (any flag you pass still wins)"""
import glob, json, os, shutil, sys

BUILTIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'presets')
USER = os.path.expanduser(os.environ.get('REELFX_STYLES', '~/.config/reelfx/styles'))
KEYS = {'description', 'look', 'effect', 'theme', 'format', 'sfx', 'captions', 'words', 'notes', 'grade'}
FX = ['split', 'timeline', 'coil', 'helix', 'xray', 'invisible', 'orbit', 'warp', 'holo', 'comic', 'impact']


def all_styles():
    out = {}
    for d, src in ((BUILTIN, 'built-in'), (USER, 'yours')):
        for p in sorted(glob.glob(os.path.join(d, '*.json'))):
            out[os.path.splitext(os.path.basename(p))[0]] = (p, src)
    return out


def load(name):
    S = all_styles()
    if name not in S:
        sys.exit(f'reelfx: unknown style {name!r}. Have: {", ".join(S)}  (reelfx styles new {name} --from cinematic)')
    path = S[name][0]
    try:
        s = json.load(open(path))
    except json.JSONDecodeError as e:
        sys.exit(f'reelfx: style {path} is not valid JSON: {e}')
    unknown = set(s) - KEYS
    if unknown:
        sys.exit(f'reelfx: style {path}: unknown key(s) {", ".join(sorted(unknown))}. Allowed: {", ".join(sorted(KEYS))}')
    look = s.get('look', 'fx')
    if look not in ('fx', 'clean', 'signature', 'creator', 'studio'):
        sys.exit(f'reelfx: style {path}: look must be fx, clean, signature, creator or studio')
    if look == 'fx' and s.get('effect') not in FX:
        sys.exit(f'reelfx: style {path}: effect must be one of {", ".join(FX)}')
    return s


def cmd(a):
    if a.action == 'new':
        if not a.name:
            sys.exit('reelfx styles new NAME [--from STYLE]')
        S = all_styles()
        src = S.get(a.base or 'cinematic')
        if not src:
            sys.exit(f'reelfx: no style {a.base!r} to copy')
        os.makedirs(USER, exist_ok=True)
        dest = os.path.join(USER, f'{a.name}.json')
        if os.path.exists(dest):
            sys.exit(f'reelfx: {dest} already exists')
        shutil.copy(src[0], dest)
        print(dest); return
    S = all_styles()
    if a.name:
        print(json.dumps(load(a.name), indent=2)); return
    for n, (p, src) in S.items():
        s = json.load(open(p))
        what = s.get('effect') if s.get('look', 'fx') == 'fx' else s.get('look')
        print(f'{n:<12} {what:<9} {s.get("format", "9:16"):<6} {src:<9} {s.get("description", "")}')
