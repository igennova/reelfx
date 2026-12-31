"""Data-only presets for captions, procedural overlays and cut transitions."""
import json
import math
import os
from pathlib import Path
import re

ROOT = Path(__file__).parent
BUILTIN = ROOT / 'template_packs'
LOCAL = Path(os.environ.get('REELFX_HOME', '~/.reelfx')).expanduser() / 'template-packs'
KINDS = ('captions', 'vfx', 'transitions')
HEX = re.compile(r'#[0-9a-fA-F]{6}')
FONTS = {'Montserrat', 'Anton', 'Unbounded', 'JBMono', 'serif', 'sans-serif'}


def read_pack(path, kind, allowed=None):
    """Packs select existing painters and fonts. No user CSS, paths or code."""
    if path.stat().st_size > 256 * 1024:
        raise ValueError('Template pack is too large.')
    items = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(items, list) or not 1 <= len(items) <= 200:
        raise ValueError('Expected 1–200 template records.')
    result = {}
    for raw in items:
        if not isinstance(raw, dict):
            raise ValueError('Expected a template object.')
        g = {k:raw[k] for k in ('id','name','group','effect','color')}
        if not all(isinstance(v, str) and 0 < len(v.strip()) <= 64 for v in g.values()):
            raise ValueError('Invalid template label.')
        if not re.fullmatch('[a-z][a-z0-9-]{0,45}', g['id']) or g['id'] in result or not HEX.fullmatch(g['color']):
            raise ValueError('Invalid template id or colour.')
        if allowed is not None and g['effect'] not in allowed:
            raise ValueError('Unknown effect.')
        if kind == 'captions':
            if raw['font'] not in FONTS or type(raw['size']) is not int or not 32 <= raw['size'] <= 96:
                raise ValueError('Unsupported caption font or size.')
            g.update(font=raw['font'], size=raw['size'])
        else:
            seconds, variant = raw['seconds'], raw.get('variant', 0)
            if type(seconds) not in (float, int) or not .25 <= seconds <= 15 or not HEX.fullmatch(raw['alt']):
                raise ValueError('Invalid duration or secondary colour.')
            if type(variant) is not int or not 0 <= variant <= 3:
                raise ValueError('Unknown variant.')
            g.update(seconds=seconds, alt=raw['alt'], variant=variant)
        result[g['id']] = g
    return result


def catalog(local=LOCAL):
    """Pass None to read only the shipped presets, for the AI provider's brief."""
    from .looks.textfx import STYLES
    packs, errors = {}, []
    for kind in KINDS:
        items = read_pack(BUILTIN / (kind+'.json'), kind)
        allowed = {item['effect'] for item in items.values()}
        reserved = {*STYLES, 'none'} if kind == 'captions' else set()
        paths = (local / kind).glob('*.json') if local else ()
        for path in sorted(paths):
            try:
                extra = read_pack(path, kind, allowed)
                if (set(items) | reserved) & extra.keys():
                    raise ValueError('Duplicate template id.')
                items.update(extra)
            except (ValueError, TypeError, KeyError, OSError) as e:
                errors.append(f'{path.name}: {e}')
        packs[kind] = items
    return packs, errors


def caption_names(packs):
    from .looks.textfx import STYLES
    return {**STYLES, **{key: item['name'] for key, item in packs['captions'].items()}}


def menu():
    from .looks.textfx import STYLES, GROUP
    packs, errors = catalog()
    return dict(native=STYLES, groupSizes=GROUP, errors=errors, **{k:list(v.values()) for k,v in packs.items()})


def visual(s, packs):
    kind = s['type']
    item = packs[kind].get(s.get('preset'))
    if not item:
        raise ValueError('Missing visual template. Reinstall its pack or remove this block.')
    intensity = s.get('intensity', 1)
    color = s.get('color', item['color'])
    if type(intensity) not in (int,float) or not 0 <= intensity <= 1 or not isinstance(color,str) or not HEX.fullmatch(color):
        raise ValueError('Invalid effect intensity or colour.')
    return dict(item, kind=kind, intensity=intensity, color=color)


def add_to_page(body, js, visuals, w, h):
    """Seek the shared canvas painter with the composition's own clock."""
    packs, _ = catalog()
    js.append((ROOT / 'app/static/pack-view.js').read_text(encoding='utf-8'))
    for i, s in enumerate(visuals):
        start, duration = s['t0'], s['t1'] - s['t0']
        if not math.isfinite(start) or not math.isfinite(duration) or duration <= 0:
            raise ValueError('Invalid visual timing.')
        spec = visual(s, packs)
        z = 5000 if s['type'] == 'transitions' else 35
        name = f'pack-{i}'
        body.append(f'<div id="{name}" data-layout-allow-overlap class="clip" data-start="{start:.3f}" '
                    f'data-duration="{duration:.3f}" data-track-index="{2100+i}" '
                    f'style="position:absolute;inset:0;pointer-events:none;z-index:{z}"></div>')
        data = json.dumps(spec, allow_nan=False).replace('<', r'\u003c')
        js.append(f'ReelPack.bind(tl, document.getElementById("{name}"), {data}, {w}, {h}, {start:.3f}, {duration:.3f});')
