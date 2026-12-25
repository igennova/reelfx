"""Real photos for the AI's own edits (own.py): the ones you added to the project, and free ones. From Pixabay and Pexels when you gave their free key
(their licences allow use in your videos), and always from Openverse, there public domain only (CC0 or public domain mark), without a key. Only the
search words leave this computer.

A search brings all sorts of things, so the AI looks at small versions first and says which one to take, or none (then it draws the thing)."""
import json, os, re, shutil, subprocess, sys, urllib.parse, urllib.request
from .util import PKG, log, tool

API, MOST, HITS = 'https://api.openverse.org/v1/images/', 6, 6
HOSTS = ('api.openverse.org', 'pixabay.com', 'cdn.pixabay.com', 'api.pexels.com', 'images.pexels.com')
SITES = {'pixabay': 'Pixabay', 'pexels': 'Pexels'}      # the ones that want a (free) key
NOTE = """You choose pictures for a video. Every row of the sheet is one search, its pictures are numbered 1 to 6 from the left. For each row name the picture that shows the thing clearly, whole, and
alone enough to be cut out or fill a frame, and that looks good. No recognisable people, no brand names or logos, no watermark, nothing sad or violent. If none is really right say 0: a drawing is
better than a wrong photo. Answer with one JSON object: {"take": {"name of the row": 3}}"""


def wanted(xs):
    """What the AI asks for, tidied: [{name, search, cut}]."""
    out = {}
    for x in xs if isinstance(xs, list) else []:
        if isinstance(x, dict) and re.fullmatch(r'[a-z][a-z0-9_-]{0,23}', str(x.get('name') or '')) and str(x.get('search') or '').strip():
            out.setdefault(x['name'], dict(name=x['name'], search=re.sub(r'[^\w\s-]', ' ', str(x['search']))[:60].strip(), cut=bool(x.get('cut'))))
    return list(out.values())[:MOST]


def key(site):
    from . import ai_editor
    return ai_editor.load_key(site) or os.environ.get(f'{site.upper()}_API_KEY')


def _get(url, most, **headers):
    u = urllib.parse.urlsplit(url)
    if u.scheme != 'https' or u.hostname not in HOSTS:
        raise ValueError('not from a photo site we know')
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'reelfx', **headers}), timeout=30) as r:
        data = r.read(most + 1)
    if len(data) > most:
        raise ValueError('the picture is too big')
    return data


def _pixabay(q, k):
    r = json.loads(_get('https://pixabay.com/api/?' + urllib.parse.urlencode(dict(key=k, q=q, image_type='photo', safesearch='true', per_page=HITS)), 3_000_000))
    return [dict(small_url=x['webformatURL'], url=x['largeImageURL'], title=str(x.get('tags') or 'photo')[:60] + ' (Pixabay)', license='Pixabay', page=x.get('pageURL') or '') for x in r.get('hits') or []]


def _pexels(q, k):
    r = json.loads(_get('https://api.pexels.com/v1/search?' + urllib.parse.urlencode(dict(query=q, per_page=HITS)), 3_000_000, Authorization=k))
    return [dict(small_url=x['src']['medium'], url=x['src']['large2x'], title=f'{str(x.get("alt") or "photo")[:60]}, by {str(x.get("photographer") or "")[:40]} (Pexels)', license='Pexels', page=x.get('url') or '')
            for x in r.get('photos') or []]


def _openverse(q):
    r = json.loads(_get(API + '?' + urllib.parse.urlencode(dict(q=q, license='cc0,pdm', page_size=HITS * 2, mature='false')), 3_000_000))
    return [dict(small_url=f'{API}{x["id"]}/thumb/', url=f'{API}{x["id"]}/thumb/?full_size=true', title=str(x.get('title') or '')[:80], license=x['license'], page=x.get('foreign_landing_url') or '')
            for x in r.get('results') or [] if x.get('license') in ('cc0', 'pdm') and re.fullmatch(r'[0-9a-f-]{36}', x.get('id') or '')][:HITS]


def search(q):
    """Up to HITS photos: taken in turn from the sites that have a key, then Openverse."""
    lists = []
    for site, f in (('pixabay', _pixabay), ('pexels', _pexels), ('openverse', lambda q, k: _openverse(q))):
        k = key(site) if site in SITES else 'none'
        if not k or (site == 'openverse' and sum(map(len, lists)) >= HITS):
            continue
        try:
            lists.append(f(q, k))
        except (OSError, ValueError, KeyError, TypeError) as e:      # (never the address: a key can be in it)
            log(f'pictures: {site} did not answer ({type(e).__name__}{" " + str(e.code) if hasattr(e, "code") else ""})')
    return [x for k in range(HITS) for xs in lists for x in xs[k:k + 1]][:HITS]


def _redraw(src, dst, size):
    """Never use a downloaded file as it is: ffmpeg reads the picture and writes a new one."""
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', '-i', src, '-frames:v', '1', '-vf', f"scale='min({size},iw)':'min({size},ih)':force_original_aspect_ratio=decrease", '-q:v', '2', dst], check=True, timeout=60)


def size(f):
    w, h = subprocess.run([tool('ffprobe'), '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', f], capture_output=True, text=True, check=True).stdout.strip().split('x')[:2]
    return int(w), int(h)


def cut_out(src, dst):
    """The main thing in the picture without its background. False when this computer cannot do it (it needs a Mac with macOS 14)."""
    if sys.platform != 'darwin' or os.environ.get('REELFX_NO_VISION') == '1':
        return False
    try:
        subprocess.run(['osascript', '-l', 'JavaScript', f'{PKG}/fx/thing.js', src, dst], check=True, capture_output=True, timeout=60)
        return os.path.getsize(dst) > 1000
    except (OSError, subprocess.SubprocessError):
        return False


def sheet(rows, out, cell=220):
    """rows: [[picture files]] -> one picture, a row each."""
    n = max(len(r) for r in rows); args, fc, k, at = [], '', 0, []
    for y, r in enumerate(rows):
        for x, f in enumerate(r):
            args += ['-i', f]; fc += f'[{k}:v]scale={cell}:{cell}:force_original_aspect_ratio=decrease,pad={cell + 8}:{cell + 8}:-1:-1:color=0x808080,setsar=1,format=rgb24[v{k}];'; at.append((x, y)); k += 1
    fc += f'color=0x808080:s={n * (cell + 8)}x{len(rows) * (cell + 8)}:d=1[b0];'
    fc += ';'.join(f'[b{i}][v{i}]overlay={x * (cell + 8)}:{y * (cell + 8)}[b{i + 1}]' for i, (x, y) in enumerate(at))
    subprocess.run([tool('ffmpeg'), '-v', 'error', '-y', *args, '-filter_complex', fc, '-map', f'[b{k}]', '-frames:v', '1', '-q:v', '4', out], check=True, timeout=60)
    return out


def yours(files, folder):
    """The pictures of the project, ready to use: [{name: own1, file, w, h}]."""
    os.makedirs(folder, exist_ok=True); out = []
    for f in files[:12]:
        dst = f'{folder}/own{len(out) + 1}' + ('.png' if f.lower().endswith(('.png', '.webp')) else '.jpg')
        try:
            _redraw(f, dst, 1600); w, h = size(dst)
        except (subprocess.SubprocessError, ValueError, OSError):
            continue
        out.append(dict(name=f'own{len(out) + 1}', file=os.path.basename(dst), w=w, h=h, about='added by the creator'))
    return out


def find(wants, folder, tmp, ask):
    """wants: wanted(...); ask(system, text, images) -> the AI's answer. -> [{name, file, w, h, about, page, license}], fewer than asked when nothing fits."""
    os.makedirs(folder, exist_ok=True); os.makedirs(tmp, exist_ok=True); rows = []
    for x in wants:
        try:
            hits = []
            for h in search(x['search']):
                f = f'{tmp}/{x["name"]}-{len(hits)}'
                try:
                    with open(f, 'wb') as fh:
                        fh.write(_get(h['small_url'], 4_000_000))
                    _redraw(f, f + '.jpg', 400); hits.append(dict(h, small=f + '.jpg'))
                except (OSError, ValueError, subprocess.SubprocessError):
                    continue
            if hits:
                rows.append((x, hits))
        except (OSError, ValueError, KeyError) as e:       # no internet, or too many searches today: the AI draws it instead
            log('pictures:', x['search'], 'not found:', str(e)[:120])
    if not rows:
        return []
    got = ask(NOTE, 'Rows, from the top:\n' + '\n'.join(f'- {x["name"]}: {x["search"]} ({len(h)} pictures)' for x, h in rows), [('The pictures:', sheet([[h['small'] for h in hs] for _, hs in rows], f'{tmp}/found.jpg'))])
    take, out = got.get('take') if isinstance(got.get('take'), dict) else {}, []
    for x, hits in rows:
        try:
            k = int(take.get(x['name']) or 0)
            if not 1 <= k <= len(hits):
                continue
            h, raw, dst = hits[k - 1], f'{tmp}/{x["name"]}.raw', f'{folder}/{x["name"]}.jpg'
            with open(raw, 'wb') as fh:
                fh.write(_get(h['url'], 25_000_000))
            _redraw(raw, dst, 1600)
            cut = x['cut'] and cut_out(dst, f'{folder}/{x["name"]}.png')
            if cut:
                os.remove(dst); dst = f'{folder}/{x["name"]}.png'
            w, hh = size(dst)
            out.append(dict(name=x['name'], file=os.path.basename(dst), w=w, h=hh, about=x['search'] + (', cut out, see-through round it' if cut else ', a whole photo with its background'), title=h['title'], page=h['page'], license=h['license']))
        except (OSError, ValueError, TypeError, subprocess.SubprocessError) as e:
            log('pictures:', x['name'], 'left out:', str(e)[:120])
    return out
