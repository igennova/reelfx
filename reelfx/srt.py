"""SUBTITLE FILES: captions out as .srt, and your own .srt (or .vtt) in.

Out: `text(words)` makes subtitles from words with times: up to two short lines, a new one at a full stop, a pause or when it is long.
In:  `parse(bytes)` reads a file; `fit(cues, heard)` gives every word of it its own time. A word that was also heard gets the time it was
     heard at (so the captions still light up word by word); the others share the time between their neighbours.
The app keeps an imported file next to the video (<video>.captions.srt), like the words you corrected; the CLI takes --srt FILE."""
import difflib, html, json, os, re

LINE, MOST = 42, 6.0                                     # characters in a line, seconds on screen
STAMP = r'(?:(\d{1,3}):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})'
BIGGEST = 5 << 20


def beside(video):
    return video + '.captions.srt'


# ---------------------------------------------------------------- out
def stamp(t):
    ms = max(0, round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def lines(words):
    """Words -> [{t0, t1, text}], the way subtitles are read."""
    out, g = [], []
    size = lambda ws: sum(len(w['w'].strip()) + 1 for w in ws) - 1

    def done():
        if g:
            ws = [w['w'].strip() for w in g]
            t = ' '.join(ws)
            if len(t) > LINE:                             # two lines of about the same length
                k = min(range(1, len(ws)), key=lambda k: abs(len(' '.join(ws[:k])) - len(' '.join(ws[k:]))), default=0)
                t = ' '.join(ws[:k]) + '\n' + ' '.join(ws[k:]) if k else t
            out.append(dict(t0=g[0]['t0'], t1=g[-1]['t1'], text=t))
            g.clear()
    for w in words:
        if not w['w'].strip():
            continue
        if g and (w['t0'] - g[-1]['t1'] > 0.7 or w['t1'] - g[0]['t0'] > MOST or size(g + [w]) > LINE * 2 - 6
                  or re.search(r'[.?!।…]["”’)]?$', g[-1]['w'].strip()) and size(g) > 12):
            done()
        g.append(w)
    done()
    for i, c in enumerate(out):                           # long enough to read, never over the next one
        c['t1'] = max(c['t1'] + 0.15, c['t0'] + 0.8)
        if i + 1 < len(out):
            c['t1'] = max(min(c['t1'], out[i + 1]['t0'] - 0.001), c['t0'] + 0.05)
    return out


def write(cues):
    return ''.join(f'{i}\n{stamp(c["t0"])} --> {stamp(c["t1"])}\n{c["text"]}\n\n' for i, c in enumerate(cues, 1))


def text(words):
    return write(lines(words))


def save(words, path):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text(words))
    return path


# ---------------------------------------------------------------- in
def decode(b):
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16', errors='replace')
    try:
        return b.decode('utf-8-sig')
    except UnicodeDecodeError:
        return b.decode('cp1252', errors='replace')       # what older Windows programs write


def parse(b):
    """An .srt or .vtt file -> [{t0, t1, text}] in order. ValueError in plain words when there is nothing to use."""
    if len(b) > BIGGEST:
        raise ValueError('That file is too big for a subtitle file.')
    s = decode(b).replace('\r\n', '\n').replace('\r', '\n')
    when = [m for m in re.finditer(rf'^[ \t]*{STAMP}[ \t]*-->[ \t]*{STAMP}[^\n]*$', s, re.M)]
    if not when:
        raise ValueError('No subtitles found in that file. Pick an .srt or .vtt file.')
    sec = lambda h, m, x, ms: int(h or 0) * 3600 + int(m) * 60 + int(x) + int(ms.ljust(3, '0')) / 1000
    out = []
    for k, m in enumerate(when):
        body = s[m.end():when[k + 1].start() if k + 1 < len(when) else len(s)].strip('\n')
        if k + 1 < len(when):                             # the next one's number (or name) sits right above its time
            body = re.sub(r'\n[ \t]*\n[ \t]*[^\n]*$', '', body) if re.search(r'\n[ \t]*\n[ \t]*[^\n]+$', body) else re.sub(r'(^|\n)[ \t]*\d+[ \t]*$', '', body)
        body = re.split(r'\n[ \t]*\n[ \t]*(?:NOTE|STYLE|REGION)\b', '\n' + body)[0]
        body = html.unescape(re.sub(r'<[^<>\n]*>|\{\\[^{}\n]*\}', '', body))
        body = re.sub(r'\[[^\[\]]*\]|[♪♫]', ' ', body)      # [Music], ♪: not something you say
        body = ' '.join(re.sub(r'^[ \t]*[-–—][ \t]+', '', x) for x in body.split('\n'))
        body = re.sub(r'[\s\u200b\ufeff]+', ' ', body).strip()
        t0, t1 = sec(*m.groups()[:4]), sec(*m.groups()[4:])
        if re.search(r'\w', body) and t1 > t0:
            out.append(dict(t0=round(t0, 3), t1=round(t1, 3), text=body))
    if not out:
        raise ValueError('The subtitles in that file are empty.')
    return sorted(out, key=lambda c: c['t0'])


def read(path):
    with open(path, 'rb') as f:
        return parse(f.read(BIGGEST + 1))


def shift(cues, a, z, at=0.0):
    """The cues of a-z of a video, in seconds from `at`."""
    return [dict(c, t0=round(max(c['t0'], a) - a + at, 3), t1=round(min(c['t1'], z) - a + at, 3)) for c in cues if min(c['t1'], z) - max(c['t0'], a) > 0.1]


def fit(cues, heard):
    """The cues as words with times: [{w, t0, t1}]. heard: what the speech model heard (may be empty, or in another language)."""
    key = lambda t: re.sub(r"[^\w\u0900-\u0dff']", '', t).lower()
    out, i, last = [], 0, 0.0
    for n, c in enumerate(cues):
        toks = []
        for t in c['text'].split():
            if toks and not re.search(r'\w', t):          # a dash on its own belongs to the word before it
                toks[-1] += ' ' + t
            else:
                toks.append(t)
        a, z = max(c['t0'], last), c['t1']
        if n + 1 < len(cues):
            z = min(z, max(cues[n + 1]['t0'], a + 0.05 * len(toks)))
        z = max(z, a + 0.05 * len(toks))
        while i < len(heard) and heard[i]['t1'] < c['t0'] - 0.8:
            i += 1
        near = []
        for w in heard[i:]:
            if w['t0'] > c['t1'] + 0.8:
                break
            if w['t0'] >= last - 0.05:
                near.append(w)
        time = [None] * len(toks)
        sm = difflib.SequenceMatcher(None, [key(t) for t in toks], [key(w['w']) for w in near], autojunk=False)
        for x, y, size in sm.get_matching_blocks():
            for k in range(size):
                time[x + k] = (near[y + k]['t0'], near[y + k]['t1'])
        k = 0
        while k < len(toks):                              # the words between two known ones share the time between them, by length
            if time[k]:
                k += 1; continue
            e = k
            while e < len(toks) and not time[e]:
                e += 1
            lo = time[k - 1][1] if k else min(a, time[e][0]) if e < len(toks) else a
            hi = time[e][0] if e < len(toks) else max(z, lo)
            need = 0.06 * (e - k)
            if hi - lo < need:                            # no room: borrow from the words around it
                lo, hi = (max(lo - need, last), hi) if k else (lo, lo + need)
                if hi - lo < need:
                    hi = lo + need
            each, at = (hi - lo) / sum(len(t) + 2 for t in toks[k:e]), lo
            for j in range(k, e):
                b = at + each * (len(toks[j]) + 2)
                time[j] = (at, b); at = b
            k = e
        for t, (x, y) in zip(toks, time):
            x = max(x, last)
            y = max(y, x + 0.05)
            if out and out[-1]['t1'] > x:
                out[-1]['t1'] = round(max(x, out[-1]['t0'] + 0.02), 3)
            out.append(dict(w=t, t0=round(x, 3), t1=round(y, 3)))
            last = x + 0.03
    return out


# ---------------------------------------------------------------- your captions in a work folder (prep.py)
def put_back(b):
    """Before transcribing: words_src.json is what was heard again. -> (key, the words that were in it, what was heard), or None."""
    kf, hf, wf = f'{b}/srt.key', f'{b}/heard_words.json', f'{b}/words_src.json'
    if not os.path.exists(kf):
        return None
    try:
        was = (open(kf).read(), json.load(open(wf)), json.load(open(hf)))
        os.remove(kf)
        json.dump(was[2], open(wf, 'w'), indent=0)
        return was
    except (OSError, ValueError):
        for f in (kf, hf, wf):
            if os.path.exists(f):
                os.remove(f)
        return None


def use(b, cues, heard, was, finish):
    """Your captions become this folder's words (words_src.json); what was heard is kept beside them. finish(words): their loudness.
    The same file as last time keeps the words as they are now, with anything you corrected since."""
    key = json.dumps(cues)
    if was and was[0] == key and was[2] == heard:
        words = was[1]
    else:
        words = fit(cues, heard); finish(words)
    json.dump(heard, open(f'{b}/heard_words.json', 'w'), indent=0)
    json.dump(words, open(f'{b}/words_src.json', 'w'), indent=0)
    open(f'{b}/srt.key', 'w').write(key)
    return words, bool(was and was[0] == key)
