"""Where a face is in a photo, on any computer: OpenCV's frontal face cascade (assets/face.xml, its licence is in the file) run with numpy alone."""
import functools
import xml.etree.ElementTree as ET
import numpy as np
from .util import PKG

N = 20                                                                      # the cascade looks through a 20 x 20 window


@functools.lru_cache(1)
def _cascade():
    c = ET.parse(f'{PKG}/assets/face.xml').getroot().find('cascade'); num = lambda e: [float(x) for x in e.text.split()]
    rects = [[(int(r[0]), int(r[1]), int(r[2]), int(r[3]), r[4]) for r in map(num, f.find('rects'))] for f in c.find('features')]
    return rects, [(float(s.find('stageThreshold').text), [(np.array(num(w.find('internalNodes'))).reshape(-1, 4), num(w.find('leafValues'))) for w in s.find('weakClassifiers')]) for s in c.find('stages')]


def _smaller(a, k):
    """a at 1/k of its size, every new pixel the mean of the ones it covers."""
    for ax in (0, 1):
        a = np.moveaxis(a, ax, 0); n = max(int(len(a) / k), 1); s = np.concatenate([np.zeros((1,) + a.shape[1:]), a.cumsum(0)]); at = np.linspace(0, len(a), n + 1)
        i = np.minimum(at.astype(int), len(a) - 1); f = (at - i).reshape((-1,) + (1,) * (a.ndim - 1)); a = np.moveaxis(np.diff(s[i] * (1 - f) + s[i + 1] * f, axis=0) * n / len(a), 0, ax)
    return a


def _seen(g):
    """Every place in a small grey picture where the 20 x 20 window holds a face -> x, y."""
    rects, stages = _cascade(); H, W = g.shape
    I, Q = (np.pad(p.cumsum(0).cumsum(1), ((1, 0), (1, 0))) for p in (g, g * g))
    y, x = (v.ravel() for v in np.mgrid[:H - N + 1, :W - N + 1])
    box = lambda P, a, b, w, h: P[y + b + h, x + a + w] - P[y + b, x + a + w] - P[y + b + h, x + a] + P[y + b, x + a]
    var = (N - 2) ** 2 * box(Q, 1, 1, N - 2, N - 2) - box(I, 1, 1, N - 2, N - 2) ** 2; ok = var > 1e4 * (N - 2) ** 2; x, y = x[ok], y[ok]; dev = np.sqrt(var[ok])
    for least, trees in stages:
        if not len(x):
            break
        total = np.zeros(len(x))
        for nodes, leaves in trees:
            value = [sum(w * box(I, *r) for *r, w in rects[int(n[2])]) / dev < n[3] for n in nodes]; at = np.zeros(len(x), int); out = np.zeros(len(x))
            for _ in range(len(nodes)):                                     # down the tree: 0 or less is a leaf
                for k, n in enumerate(nodes):
                    here = at == k; to = np.where(value[k], n[0], n[1]).astype(int)
                    done = here & (to <= 0); out[done] = np.asarray(leaves)[-to[done]]; at[done] = -1
                    go = here & (to > 0); at[go] = to[go]
            total += out
        ok = total >= least; x, y, dev = x[ok], y[ok], dev[ok]
    return x, y


def face(rgb, small=300):
    """The biggest clear face in a picture (rows x cols x 3) -> (x, y, size) of the square round it in pixels, or None."""
    g = rgb[..., :3].astype(np.float64) @ [.299, .587, .114]; first = max(max(g.shape) / small, 1); g = _smaller(g, first); found = []; k = 1.0
    while min(g.shape) / k >= N * 1.5:
        s = _smaller(g, k); x, y = _seen(s); f = g.shape[1] / s.shape[1] * first; found += [(a * f, b * f, N * f) for a, b in zip(x, y)]; k *= 1.12
    best = None
    for a in found:                                                         # a real face is seen again and again, a little beside and a little bigger
        near = [b for b in found if max(abs(b[0] + b[2] / 2 - a[0] - a[2] / 2), abs(b[1] + b[2] / 2 - a[1] - a[2] / 2)) < a[2] * .2 and .7 < b[2] / a[2] < 1.4]
        if len(near) >= 4 and (best is None or len(near) * a[2] > best[0]):
            best = len(near) * a[2], tuple(float(v) for v in np.median(near, 0))
    return best and best[1]
