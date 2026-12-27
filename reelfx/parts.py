"""PARTS: one long video -> the best parts of it, from anywhere, joined into a short one.

The AI reads the talk as numbered lines (L1, L2 ...) and answers with the lines that stay. reelfx turns those into what to cut out,
between words, never inside one: the same cuts you make by hand on the timeline (--start, --end, --drop), so all of it can come back."""
import re
from . import brain

LINE = 6                                                  # seconds: longer sentences become two lines
AIR = 0.1, 0.18                                           # what is kept before and after a part


def lines(words):
    """Words in the video's own seconds -> the lines: lists of words."""
    return brain.sentences([w for w in words if w['t1'] > w['t0']], most=LINE)


REF = re.compile(r'\s*L?(\d+)\s*(?:["\u201c]([^"\u201d]*)["\u201d])?\s*(?:[-\u2013]\s*L?(\d+)\s*(?:["\u201c]([^"\u201d]*)["\u201d])?)?\s*', re.I)


def _at(line, text):
    """Where these words are said in a line -> (first, last) word, or None."""
    want = [x for x in (brain._norm(w) for w in (text or '').split()) if x]; have = [brain._norm(w['w']) for w in line]
    return next(((k, k + len(want) - 1) for k in range(len(have) - len(want) + 1) if have[k:k + len(want)] == want), None) if want else None


def picked(parts, L):
    """What the AI chose -> [(first, last)] word numbers, joined and in the video's order; None when it chose nothing.
    "3-5" lines 3 to 5 | '3 "the first words" - 5 "the last words"' only from and to those words."""
    if not isinstance(parts, list):
        return None
    first = [0]
    for l in L:
        first.append(first[-1] + len(l))
    spans = []
    for p in parts:
        m = REF.fullmatch(str(p))
        if not m:
            continue
        a, b = int(m[1]), int(m[3] or m[1]); q, z = m[2], m[4]
        if not 1 <= a <= len(L) or b < a:
            continue
        x, y = _at(L[a - 1], q), _at(L[b - 1], z) if b <= len(L) else None
        b = min(b, len(L)); i, j = first[a - 1] + (x[0] if x else 0), first[b - 1] + (y[1] if y else len(L[b - 1]) - 1)
        if j >= i:
            spans.append((i, j))
    out = []
    for i, j in sorted(spans):
        if out and i <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(j, out[-1][1]))
        else:
            out.append((i, j))
    return out or None


def told(L, left):
    """The other way: the words that are in the video now -> what the AI would have written for them."""
    ids = {id(w) for w in left}; out = []
    for n, l in enumerate(L, 1):
        for k, w in enumerate(l):
            if id(w) in ids:
                if out and out[-1][2:] == ((n, k - 1) if k else (n - 1, len(L[n - 2]) - 1)):
                    out[-1] = (*out[-1][:2], n, k)
                else:
                    out.append((n, k, n, k))
    say = lambda ws: '"' + ' '.join(w['w'].strip() for w in ws) + '"'
    return [f'{a}' + (f' {say(L[a - 1][i:i + 3])}' if i else '') + (f' - {b}' if b > a or j < len(L[b - 1]) - 1 else '')
            + (f' {say(L[b - 1][max(0, j - 2):j + 1])}' if j < len(L[b - 1]) - 1 else '') for a, i, b, j in out]


NEAR = 0.45                                               # word times can be this far off


def pauses(db, at=0.0, hop=0.01):
    """The quiet moments in the sound (its loudness every 10 ms, starting at second `at`) -> [(from, to)]."""
    from .prep import voice_level
    if not db:
        return []
    thr, out, r = voice_level(db), [], None
    for k, v in enumerate([*db, 0]):
        if v < thr and r is None and k < len(db):
            r = k
        elif (v >= thr or k == len(db)) and r is not None:
            if k - r >= 10:                               # (shorter ones are inside words)
                out.append((at + r * hop, at + k * hop))
            r = None
    return out


def cuts(L, keep, duration, quiet=()):
    """The words that stay -> dict(start, end, drop) for the editor. None for start or end: the video's own.
    quiet: the pauses heard in the sound. A cut goes into the nearest one, so no word is clipped when the word times are a little off."""
    mid = lambda w: (w['t0'] + w['t1']) / 2

    def pause(t, lo, hi):                                 # the nearest one; rather one that lets no other word in or out
        near = [(abs((x + y) / 2 - t) + (0 if y > lo and x < hi else 0.15), x, y) for x, y in quiet if x < t + NEAR and y > t - NEAR]
        near = [n for n in near if n[0] <= NEAR + 0.15]
        return min(near)[1:] if near else None
    W = [w for l in L for w in l]; spans = []
    for i, j in keep:                                     # half of the pause at most, so the next word never sounds
        a, b = W[i]['t0'], W[j]['t1']
        lo = W[i - 1]['t1'] if i else 0.0
        hi = W[j + 1]['t0'] if j + 1 < len(W) else max(duration, b)
        s, e = max(a - AIR[0], min(a, (lo + a) / 2)), min(b + AIR[1], max(b, (b + hi) / 2))
        p = pause(a, mid(W[i - 1]), mid(W[i])) if i else None
        if p:
            s = min(max(p[1] - AIR[0], (p[0] + p[1]) / 2, min(mid(W[i - 1]) + 0.01, p[1] - 0.03)), p[1])
        q = pause(b, mid(W[j]), mid(W[j + 1])) if j + 1 < len(W) else None
        if q:
            e = max(min(q[0] + AIR[1], (q[0] + q[1]) / 2, max(mid(W[j + 1]) - 0.01, q[0] + 0.03)), q[0])
        if spans and s < spans[-1][1]:
            s = spans[-1][1]
        if e - s > 0.12:
            spans.append((round(s, 3), round(e, 3)))
    if not spans:
        return dict(start=None, end=None, drop=[])
    return dict(start=None if keep[0][0] == 0 else max(spans[0][0], 0.0), end=None if keep[-1][1] == len(W) - 1 else spans[-1][1],
                drop=[[a[1], b[0]] for a, b in zip(spans, spans[1:]) if b[0] - a[1] > 0.02])


def stays(words, start=None, end=None, drop=()):
    """The words that are still in the video."""
    a, b = float(start or 0), float(end or 1e9)
    mid = lambda w: (w['t0'] + w['t1']) / 2
    return [w for w in words if a <= mid(w) < b and not any(x <= mid(w) < y for x, y in drop or ())]


def seconds(words):
    """About how long these words are when the pauses are cut."""
    from .prep import segments
    return sum(b - a for a, b in segments(words, words[-1]['t1'] + 1)) if words else 0.0


def off(want, have, most):
    """Too far from the length that was asked for? most: how long the whole talk is."""
    return bool(want) and (have > want * 1.2 + 1 or (have < want * 0.7 and most > want))


def fit(effects, start, end, drop):
    """The effects on a video that is now only parts: each one on a part that stays, or left out."""
    a, z = float(start or 0), float(end or 1e9); out = []
    seen = lambda t0, t1: max(min(t1, z) - max(t0, a), 0) - sum(max(min(t1, y, z) - max(t0, x, a), 0) for x, y in drop)
    for g in effects:
        t0, t1 = g['t0'], g['t1']
        if t1 <= a + 0.3 or g['type'] == 'hook':            # meant for the opening
            t0, t1 = (a, a + t1 - t0) if g['type'] == 'hook' else (a + t0, a + t1)
        size = t1 - t0
        t0 = next((y for x, y in drop if x <= t0 < y), t0)
        if g['type'] == 'hook':                           # it needs its whole length
            for x, y in sorted(drop):
                if t0 <= x < t0 + size:
                    size += y - x
            t1 = min(t0 + size, z)
        if seen(t0, t1) >= 0.3:
            out.append(dict(g, t0=round(t0, 2), t1=round(t1, 2)))
    return out
