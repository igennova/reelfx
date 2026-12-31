"""Text effects: caption styles that can run on the whole video or on any time range of it.

Each style is render(groups, W, H, keys, prefix) -> (css, html, js):
  groups: caption groups, each a list of words {w, t0, t1} (output seconds), only the words inside the range
  keys:   word start times to emphasise (hero words)
Styles (id: look):
  bold       uppercase karaoke, black outline, the spoken word turns yellow
  cinema     film subtitles: sentence case, words brighten as they are spoken
  creator    heavy outlined Montserrat typed on, hero words in a white box, keywords yellow
  studio     wide geometric lowercase (Unbounded), dim -> white word by word
  signature  tall condensed Anton rising out of a blur, hero words red
  story      big lowercase typed on the voice with a blinking cursor
  neon       party: italic words pop in with a neon glow that cycles pink / cyan / lime
  pop        party: each word bounces in on its own colour pill
  plain, glow, curve, marker, bubble: a quiet line, one glowing colour, words on an arc, handwriting, fat rounded letters
  big, shine, solid, chrome, serif, sticker: two sizes, one huge word per caption (split) with small lines round it, drawn by app/static/duo.css
Every style also takes a look (tidy): your colours, a glow, a size and a place in the frame. The app draws the same thing live on the
video (static/captions.js and the .lc rules in index.html): keep them in step."""
import html, math, os, re, unicodedata
from .common import letters

STYLES = {
    'bold': 'Bold karaoke', 'cinema': 'Cinema subtitles', 'creator': 'Creator (outlined + white box)', 'studio': 'Studio (clean wide)',
    'signature': 'Signature (Anton + red)', 'story': 'Story (typed + cursor)', 'neon': 'Neon party', 'pop': 'Pop pills',
    'boxed': 'Boxed (text on a black box)', 'highlight': 'Highlight (moving colour pill)', 'zoom': 'Sudden zoom (one word)',
    'bounce': 'Bounce', 'colorbox': 'Colour box (bg changes each phrase)', 'slide': 'Slide in', 'typewriter': 'Typewriter (mono)',
    'glitch': 'Glitch', 'gradient': 'Gradient shimmer', 'outline': 'Outline fill',
    'plain': 'Plain (simple and quiet)', 'glow': 'Glow (one glowing colour)', 'curve': 'Curve (words on an arc)',
    'marker': 'Marker (handwritten)', 'bubble': 'Bubble (fat rounded letters)',
    'big': 'Big word (huge fading word, small line)', 'shine': 'Big glow (huge glowing word)', 'solid': '3D (huge solid letters)',
    'chrome': 'Chrome (huge metal letters)', 'serif': 'Editorial (elegant italic word)', 'sticker': 'Sticker (fat word with a white edge)',
}
# the colours of each style: its text, and its second colour (the spoken word, the hero word, the box, the glow ...). None: it has several of its own
COLORS = {
    'bold': ('#ffffff', '#ffd400'), 'cinema': ('#ffffff', None), 'creator': ('#ffffff', '#ffffff'), 'studio': ('#ffffff', None), 'signature': ('#f7f4ef', '#ff2a44'),
    'story': ('#ffffff', '#ffffff'), 'neon': ('#ffffff', None), 'pop': ('#111111', None), 'boxed': ('#ffffff', '#ffd400'), 'highlight': ('#ffffff', '#7c5cff'),
    'zoom': ('#ffffff', '#ffd400'), 'bounce': ('#ffffff', '#3df0c6'), 'colorbox': ('#ffffff', None), 'slide': ('#ffffff', '#ffd400'), 'typewriter': ('#ffffff', '#3df0c6'),
    'glitch': ('#ffffff', None), 'gradient': (None, None), 'outline': ('#ffffff', '#ffffff'), 'plain': ('#ffffff', None), 'glow': ('#ffffff', '#2ec4ff'),
    'curve': ('#ffffff', '#ffd400'), 'marker': ('#ffffff', '#ffd400'), 'bubble': ('#ffffff', '#ff4f9a'),
    'big': ('#ffffff', '#4fc41b'), 'shine': ('#ffffff', '#ffe812'), 'solid': ('#ffffff', '#ff7a1a'), 'chrome': ('#ffffff', '#c3ccd6'), 'serif': ('#ffffff', '#ffffff'), 'sticker': ('#ffffff', '#ff2a44'),
}
EM = {'studio': .86, 'signature': .5, 'marker': .5, 'bubble': .6, 'typewriter': .6, 'cinema': .6, 'plain': .64, 'story': .62, 'boxed': .66, 'slide': .66, 'glow': .68, 'pop': .95, 'creator': .96,
      'big': .52, 'shine': .6, 'solid': .54, 'chrome': .54, 'serif': .56, 'sticker': .62}      # a letter's width in its own size
GROUP = {'curve': (4, 20), 'zoom': (1, 14), 'story': (6, 30), 'typewriter': (5, 26), 'colorbox': (3, 18), 'boxed': (4, 24)}   # words, chars per caption
DUO = {'big': 200, 'shine': 165, 'solid': 205, 'chrome': 205, 'serif': 84, 'sticker': 160}          # two sizes: the huge word's
LINE = {'big': .25, 'shine': .21, 'solid': .19, 'chrome': .19, 'serif': .53, 'sticker': .2}    # a letter's width in the small lines, in the huge word's size
GROUP.update({s: (5, 28) for s in DUO})
FONTS = '''      @font-face { font-family:"Unbounded"; src:url("assets/fonts/Unbounded.ttf"); font-weight:200 900; }
      @font-face { font-family:"Lilita"; src:url("assets/fonts/LilitaOne-Regular.ttf"); }
      @font-face { font-family:"CaveatBrush"; src:url("assets/fonts/CaveatBrush-Regular.ttf"); }
      @font-face { font-family:"InterTight"; src:url("assets/fonts/InterTight-700.woff2"); }
      @font-face { font-family:"Playfair"; src:url("assets/fonts/PlayfairDisplay-Italic.ttf"); font-style:italic; font-weight:400 900; }
      @font-face { font-family:"JBMono"; src:url("assets/fonts/JetBrainsMono.ttf"); font-weight:100 800; }'''


def tidy(look):
    """A look as somebody sent it -> only what is known and in range:
    color, accent, glow: '#rrggbb'; size: 0.5-2 (1 = the style's own); x, y: the middle of the caption, 0-1 of the frame; bend: -100..100, for 'curve';
    big: the words to make huge in a two-size style (without it, split picks): 'word' in any caption, or 'before word after' in the one where it stands there."""
    look = look if isinstance(look, dict) else {}
    out = {k: look[k].lower() for k in ('color', 'accent', 'glow') if isinstance(look.get(k), str) and re.fullmatch('#[0-9a-fA-F]{6}', look[k])}
    for k, lo, hi in (('size', .5, 2), ('x', .2, .8), ('y', .05, .95), ('bend', -100, 100)):
        v = look.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            out[k] = round(min(max(v, lo), hi), 3)
    if isinstance(look.get('big'), list):
        big = [p for p in (' '.join(plain(x) for x in w.split(' ')) for w in look['big'][-200:] if isinstance(w, str)) if p.strip() and len(p) < 120 and p.count(' ') in (0, 2)]
        if big:
            out['big'] = big
    if ('x' in out) != ('y' in out):
        out.setdefault('x', .5); out.setdefault('y', .72)
    return out


def plain(w):
    """A word without its punctuation, in small letters: how words are compared (capPlain in captions.js)."""
    return ''.join(c for c in w.lower() if unicodedata.category(c)[0] in 'LMN')


SMALL = set("""a an the and or but so if of to in on at for from with by as is are am was were be been do did does have has had it its this that these those there
i im ive you your youre he she we they me my him her his our us them their what when where which who how why not no yes just really very also then than because about into
will would can could should going like hai hain tha thi the ho hoga ka ki ke ko se me mein main aur ya par pe toh to bhi hi ye yeh wo woh jo kya ek nahi""".split())
BEFORE = {'rs', 'inr', 'usd', 'eur', 'top', 'number', 'no'}
AFTER = {'k', 'lakh', 'lakhs', 'crore', 'crores', 'percent', 'thousand', 'million', 'billion', 'dollars', 'rupees', 'x'}


def split(words, big=()):
    """Which words of a caption are the huge ones -> (from, to). Yours; else a number with its currency; else the longest word that says something."""
    p = [plain(w) for w in words]
    for i in range(len(p)):                            # the one you clicked, in this caption
        if ' '.join([p[i - 1] if i else '', p[i], p[i + 1] if i + 1 < len(p) else '']) in big:
            return i, i + 1
    for i, w in enumerate(p):
        if w and w in big:
            return i, i + 1
    best, at = -1, 0
    for i, w in enumerate(p):
        n = 100 if any(c.isdigit() for c in w) else 0 if w in SMALL else len(w)
        if n >= best:
            best, at = n, i
    a, z = at, at + 1
    if best == 100:
        if a and p[a - 1] in BEFORE:
            a -= 1
        if z < len(p) and p[z] in AFTER:
            z += 1
    return a, z


def bare(w):
    """The huge word drops the comma or full stop after it."""
    return w.strip().strip(',.;:"') or w.strip()


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def ink(h):
    """Black or white, whichever can be read on this colour."""
    r, g, b = _rgb(h)
    return '#111111' if .299 * r + .587 * g + .114 * b > 150 else '#ffffff'


def arc(text, fs, wide, bend):
    """Where a line of text runs on an arc -> (path, height, font size). bend 100 is close to a half circle, below 0 it hangs like a smile."""
    n = sum(.4 if c == ' ' else .78 for c in text) or 1
    turn = math.radians(max(abs(bend), 1) * 1.7)
    chord = n * math.sin(turn / 2) / (turn / 2)                    # how wide the bent line is, in letters' own size
    fs = min(fs, wide / (chord + .8))
    r, half = n * fs / turn, min(turn / 2 * 1.35 + .02, 3.0)       # (a little longer than the text: what falls off a path is not drawn)
    sag = r * (1 - math.cos(turn / 2))
    dx, dy = r * math.sin(half), r * (1 - math.cos(half))
    top, up = fs * 1.05, bend >= 0
    y = top + dy if up else top + sag - dy
    return f'M {wide / 2 - dx:.1f} {y:.1f} A {r:.1f} {r:.1f} 0 {int(half > math.pi / 2)} {int(up)} {wide / 2 + dx:.1f} {y:.1f}', sag + fs * 1.4, fs


def _esc(w):
    return html.escape(w.strip())


def _span_times(g_i, groups, dur_end):
    g = groups[g_i]
    t0 = g[0]['t0']
    t1 = min(g[-1]['t1'] + 0.3, groups[g_i + 1][0]['t0'] - 0.04) if g_i + 1 < len(groups) else min(g[-1]['t1'] + 0.5, dur_end)
    return t0, max(t1, t0 + 0.2)


def render(style, groups, W, H, keys=(), prefix='tx', dur_end=1e9, track=60, stops=(), look=None):
    k = min(W, H) / 1080
    port = H > W
    key = lambda w: any(abs(w['t0'] - t) < 0.02 for t in keys)
    css, body, js = '', [], []
    P = prefix
    look = tidy(look)
    preset = None
    if style not in STYLES:
        from .. import pack_library
        preset = pack_library.catalog()[0]['captions'].get(style)
        if not preset:
            raise ValueError(f'Unknown caption style: {style}')
    default = ('#ffffff', preset['color']) if preset else COLORS[style]
    c, a = look.get('color') or default[0], look.get('accent') or default[1]
    size = look.get('size', 1)
    dim = 'rgba(%d,%d,%d,.38)' % _rgb(c) if c else ''
    k *= size * (.72 if style in DUO and W > H else 1)      # (three lines are a lot of a wide frame: keep them off the face)
    top = {'bold': 0.72, 'cinema': 0.86, 'creator': 0.78, 'studio': 0.80, 'signature': 0.70, 'story': 0.70, 'neon': 0.66, 'pop': 0.66,
           'boxed': 0.74, 'highlight': 0.72, 'zoom': 0.60, 'bounce': 0.70, 'colorbox': 0.70, 'slide': 0.72, 'typewriter': 0.72,
           'glitch': 0.70, 'gradient': 0.70, 'outline': 0.70, 'plain': 0.76, 'glow': 0.70, 'curve': 0.68, 'marker': 0.70, 'bubble': 0.70, 'serif': 0.72}.get(style, .70 if preset else .56)
    if not port:
        top = min(top + 0.06, 0.88)
    if style in DUO:                                   # three lines of it stay inside the frame, also when it is made bigger
        top = max(min(top, 0.97 - 2.5 * DUO[style] * k / H), 0.03)
    from ..safezone import cap_box, applies
    if applies(W, H):                                  # 9:16: low styles sit on the safe caption line, the rest keep clear of the buttons
        box = (f'position:absolute; {cap_box(W, H)}' if top >= 0.68 else
               f'position:absolute; left:{round(W * 0.115)}px; right:{round(W * 0.115)}px; top:{round(H * top)}px;') + ' z-index:40; text-align:center;'
    else:
        box = f'position:absolute; left:{round(W * 0.06)}px; right:{round(W * 0.06)}px; top:{round(H * top)}px; z-index:40; text-align:center;'
    side = 0.115 if applies(W, H) else 0.06
    if 'x' in look:                                    # your own place: the caption's middle stays on it, however many lines it has
        side = 0.04
        half, tall = min(look['x'], 1 - look['x']) * W - side * W, min(look['y'], 1 - look['y']) * H
        box = (f'position:absolute; left:{round(look["x"] * W - half)}px; width:{round(2 * half)}px; top:{round(look["y"] * H - tall)}px; height:{round(2 * tall)}px; '
               'display:flex; flex-direction:column; justify-content:center; z-index:40; text-align:center;')
    wide = 2 * half if 'x' in look else W * (1 - 2 * side)
    if preset:
        css = (pack_library.ROOT / 'app/static/pack-captions.css').read_text(encoding='utf-8')
        css += f'\n.{P} {{ {box} color:{c};font-family:{preset["font"]};font-size:{round(preset["size"]*k)}px;--ink:{a}; }}'
        js.append(f'document.querySelectorAll(".{P} .w").forEach(w=>{{'
                  'tl.set(w,{attr:{"data-said":"1","data-lit":"1"}},+w.dataset.t);'
                  'tl.set(w,{attr:{"data-lit":"0"}},+w.dataset.e);});')
    elif style in DUO:
        with open(os.path.join(os.path.dirname(__file__), '..', 'app', 'static', 'duo.css'), encoding='utf-8') as f:
            shared = re.sub(r'/\*.*?\*/', '', f.read(), flags=re.S)
        css = f'''      .{P} {{ {box} font-size:{round(DUO[style] * k)}px; --c:{c}; --a:{a}; }}
      .{P} .w {{ opacity:0; }}
{shared}'''
        js.append(f'document.querySelectorAll(".{P} .s .w").forEach((w) => tl.fromTo(w, {{opacity:0, y:14, filter:"blur(6px)"}}, {{opacity:1, y:0, filter:"blur(0px)", duration:0.2, ease:"power2.out"}}, +w.dataset.t - 0.04));')
        js.append(f'document.querySelectorAll(".{P} .h .w").forEach((w) => tl.fromTo(w, {{opacity:0, scale:{1.25 if style == "serif" else 1.7}}}, {{opacity:1, scale:1, duration:0.24, ease:"back.out(1.5)"}}, +w.dataset.t - 0.05));')
    elif style == 'bold':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; font-size:{round(74 * k)}px; line-height:1.05; text-transform:uppercase; color:{c};
               -webkit-text-stroke:{max(2, round(5 * k))}px #000; paint-order:stroke fill; text-shadow:0 6px 18px rgba(0,0,0,.5); }}
      .{P} .w {{ display:inline-block; margin:0 0.2em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => {{ tl.set(w, {{color:"{a}", scale:1.08}}, +w.dataset.t); tl.set(w, {{color:"{c}", scale:1}}, +w.dataset.e); }});')
    elif style == 'cinema':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:500; font-size:{round(44 * k)}px; color:{c}; text-shadow:0 2px 10px rgba(0,0,0,.7); }}
      .{P} .w {{ opacity:.38; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.to(w, {{opacity:1, duration:0.12}}, +w.dataset.t));')
    elif style == 'creator':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; font-size:{round(60 * k)}px; line-height:1.1; text-transform:uppercase; color:{c};
               -webkit-text-stroke:{max(2, round(3 * k))}px rgba(0,0,0,.9); paint-order:stroke fill; text-shadow:0 4px 0 rgba(0,0,0,.5), 0 10px 34px rgba(0,0,0,.65); }}
      .{P} .w {{ display:inline-block; margin:0 0.12em; opacity:0; }}
      .{P} .w.k {{ color:{ink(a)}; -webkit-text-stroke:0; text-shadow:none; background:{a}; padding:0 0.14em; border-radius:0.12em; font-size:1.25em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.fromTo(w, {{opacity:0, scale:0.5, y:18}}, {{opacity:1, scale:1, y:0, duration:0.22, ease:"back.out(2.2)"}}, +w.dataset.t - 0.03));')
    elif style == 'studio':
        css = f'''      .{P} {{ {box} font-family:"Unbounded"; font-weight:500; font-size:{round(44 * k)}px; color:{c}; text-shadow:0 2px 12px rgba(0,0,0,.55); }}
      .{P} .w {{ color:{dim}; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.to(w, {{color:"{c}", duration:0.12}}, +w.dataset.t - 0.02));')
    elif style == 'signature':
        css = f'''      .{P} {{ {box} font-family:"Anton"; font-size:{round(78 * k)}px; line-height:1.08; text-transform:uppercase; color:{c}; text-shadow:0 4px 0 rgba(0,0,0,.5), 0 0 28px rgba(0,0,0,.75); }}
      .{P} .w {{ display:inline-block; white-space:pre; opacity:0; }}
      .{P} .w.k {{ color:{a}; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.fromTo(w, {{opacity:0, y:20, filter:"blur(6px)"}}, {{opacity:1, y:0, filter:"blur(0px)", duration:0.24, ease:"power2.out"}}, +w.dataset.t - 0.04));')
    elif style == 'story':
        css = f'''      .{P} {{ {box} text-align:left; font-family:"Montserrat"; font-weight:800; font-size:{round(70 * k)}px; line-height:1.08; letter-spacing:-0.02em; text-transform:lowercase; color:{c}; text-shadow:0 3px 14px rgba(0,0,0,.55); }}
      .{P} .w {{ display:none; }}
      .{P} .cur {{ display:inline-block; width:{max(4, round(8 * k))}px; height:1.0em; background:{a}; vertical-align:-0.12em; margin-left:0.06em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.set(w, {{display:"inline"}}, +w.dataset.t - 0.02));')
    elif style == 'neon':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; font-style:italic; font-size:{round(76 * k)}px; line-height:1.05; text-transform:uppercase; color:{c}; }}
      .{P} .w {{ display:inline-block; margin:0 0.1em; opacity:0; }}
      .{P} .w.c0 {{ text-shadow:0 0 8px #fff, 0 0 22px {a or '#ff2bd6'}, 0 0 46px {a or '#ff2bd6'}; }}
      .{P} .w.c1 {{ text-shadow:0 0 8px #fff, 0 0 22px {a or '#2be8ff'}, 0 0 46px {a or '#2be8ff'}; }}
      .{P} .w.c2 {{ text-shadow:0 0 8px #fff, 0 0 22px {a or '#b6ff2b'}, 0 0 46px {a or '#b6ff2b'}; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w, i) => tl.fromTo(w, {{opacity:0, scale:1.8, rotation:(i % 2 ? 6 : -6)}}, {{opacity:1, scale:1, rotation:0, duration:0.25, ease:"back.out(2.4)"}}, +w.dataset.t - 0.03));')
    elif style == 'pop':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; font-size:{round(62 * k)}px; line-height:1.35; text-transform:uppercase; color:{look.get('color') or (ink(a) if a else c)}; }}
      .{P} .w {{ display:inline-block; margin:0.06em 0.08em; padding:0.02em 0.28em; border-radius:0.3em; opacity:0; box-shadow:0 6px 18px rgba(0,0,0,.35); }}
      ''' + (f'.{P} .w {{ background:{a}; }}' if a else f'''.{P} .w.c0 {{ background:#ffd400; }} .{P} .w.c1 {{ background:#ff5ec8; {'' if look.get('color') else 'color:#fff;'} }} .{P} .w.c2 {{ background:#3df0c6; }} .{P} .w.c3 {{ background:#ffffff; }}''')
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w, i) => tl.fromTo(w, {{opacity:0, y:40, scale:0.6, rotation:(i % 2 ? 5 : -5)}}, {{opacity:1, y:0, scale:1, rotation:(i % 2 ? 2 : -2), duration:0.3, ease:"back.out(2.6)"}}, +w.dataset.t - 0.03));')
    base = f'font-family:"Montserrat"; font-weight:900; text-transform:uppercase; color:{c or "#ffffff"};'
    if style == 'boxed':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:800; font-size:{round(52 * k)}px; line-height:1.5; color:{c}; }}
      .{P} .ln {{ background:#0b0b0d; padding:0.12em 0.42em; border-radius:0.22em; box-decoration-break:clone; -webkit-box-decoration-break:clone; }}
      .{P} .w {{ opacity:.55; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => {{ tl.set(w, {{opacity:1, color:"{a}"}}, +w.dataset.t); tl.set(w, {{color:"{c}"}}, +w.dataset.e); }});')
        js.append(f'document.querySelectorAll(".{P} .ln").forEach((l) => tl.fromTo(l, {{scale:0.85, opacity:0}}, {{scale:1, opacity:1, duration:0.16, ease:"back.out(2)"}}, +l.closest(".clip").dataset.start));')
    elif style == 'highlight':
        css = f'''      .{P} {{ {box} {base} font-size:{round(64 * k)}px; line-height:1.25; text-shadow:0 4px 18px rgba(0,0,0,.55); }}
      .{P} .w {{ display:inline-block; margin:0 0.04em; padding:0 0.16em; border-radius:0.18em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => {{ tl.set(w, {{backgroundColor:"{a}", scale:1.06}}, +w.dataset.t); tl.set(w, {{backgroundColor:"rgba(0,0,0,0)", scale:1}}, +w.dataset.e); }});')
    elif style == 'zoom':
        css = f'''      .{P} {{ {box} {base} font-size:{round(150 * k)}px; line-height:1; text-shadow:0 10px 40px rgba(0,0,0,.6); }}
      .{P} .w.k {{ color:{a}; }}'''
        js.append(f'document.querySelectorAll(".{P}").forEach((c) => {{ const t = +c.dataset.start; tl.fromTo(c, {{scale:3.2, opacity:0, filter:"blur(14px)"}}, {{scale:1, opacity:1, filter:"blur(0px)", duration:0.13, ease:"power4.out"}}, t); tl.fromTo(c, {{x:-8}}, {{x:0, duration:0.12, ease:"steps(3)"}}, t + 0.13); }});')
    elif style == 'bounce':
        css = f'''      .{P} {{ {box} {base} font-size:{round(66 * k)}px; line-height:1.1; -webkit-text-stroke:{max(2, round(3 * k))}px #000; paint-order:stroke fill; }}
      .{P} .w {{ display:inline-block; margin:0 0.1em; opacity:0; }}
      .{P} .w.k {{ color:{a}; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.fromTo(w, {{opacity:0, y:-70}}, {{opacity:1, y:0, duration:0.45, ease:"bounce.out"}}, +w.dataset.t - 0.05));')
    elif style == 'colorbox':
        css = f'''      .{P} {{ {box} {base} font-size:{round(66 * k)}px; line-height:1.15; }}
      .{P} .ln {{ display:inline-block; padding:0.12em 0.4em; border-radius:0.2em; box-shadow:0 10px 30px rgba(0,0,0,.4); }}
      ''' + (f".{P} .ln {{ background:{a}; color:{look.get('color') or ink(a)}; }}" if a else ' '.join(f".{P}.b{q} .ln {{ background:{bg}; color:{look.get('color') or fg}; }}" for q, (bg, fg) in enumerate([('#FFD400', '#111'), ('#ff2e4d', '#fff'), ('#1f6bff', '#fff'), ('#fff', '#111')])))
        js.append(f'document.querySelectorAll(".{P} .ln").forEach((l, i) => tl.fromTo(l, {{scale:0.6, rotation:(i % 2 ? 4 : -4), opacity:0}}, {{scale:1, rotation:(i % 2 ? 1.5 : -1.5), opacity:1, duration:0.22, ease:"back.out(2.4)"}}, +l.closest(".clip").dataset.start));')
    elif style == 'slide':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:800; font-size:{round(60 * k)}px; line-height:1.15; color:{c}; text-shadow:0 4px 18px rgba(0,0,0,.6); }}
      .{P} .w {{ display:inline-block; margin:0 0.1em; opacity:0; }}
      .{P} .w.k {{ color:{a}; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w, i) => tl.fromTo(w, {{opacity:0, x:(i % 2 ? 120 : -120), filter:"blur(8px)"}}, {{opacity:1, x:0, filter:"blur(0px)", duration:0.28, ease:"power3.out"}}, +w.dataset.t - 0.05));')
    elif style == 'typewriter':
        css = f'''      .{P} {{ {box} font-family:"JBMono", monospace; font-weight:700; font-size:{round(50 * k)}px; line-height:1.3; color:{c}; text-shadow:0 2px 12px rgba(0,0,0,.7); }}
      .{P} .ch {{ display:none; }}
      .{P} .cur {{ display:inline-block; width:0.55em; height:1.05em; background:{a}; vertical-align:-0.15em; margin-left:0.05em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => {{ const cs = w.querySelectorAll(".ch"), a = +w.dataset.t, d = Math.max(+w.dataset.e - a, 0.12); cs.forEach((c, i) => tl.set(c, {{display:"inline"}}, a + d * i / cs.length)); }});')
        js.append(f'document.querySelectorAll(".{P} .cur").forEach((c) => tl.to(c, {{opacity:0, duration:0.01, repeat:9, yoyo:true, repeatDelay:0.3}}, +c.closest(".clip").dataset.start));')
    elif style == 'glitch':
        css = f'''      .{P} {{ {box} {base} font-size:{round(68 * k)}px; line-height:1.1; }}
      .{P} .w {{ display:inline-block; margin:0 0.1em; opacity:0; text-shadow:0 4px 18px rgba(0,0,0,.6); }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => {{ const t = +w.dataset.t - 0.03; tl.set(w, {{opacity:1, x:6, textShadow:"-6px 0 #ff2bd6, 6px 0 #2be8ff"}}, t); tl.set(w, {{x:-5, skewX:12}}, t + 0.04); tl.set(w, {{x:3, skewX:-6, textShadow:"-3px 0 #ff2bd6, 3px 0 #2be8ff"}}, t + 0.08); tl.set(w, {{x:0, skewX:0, textShadow:"0 4px 18px rgba(0,0,0,.6)"}}, t + 0.13); }});')
    elif style == 'gradient':
        blend = ','.join([c or '#ff2bd6', a or '#7c5cff', c or '#ff2bd6', a or '#7c5cff', c or '#ff2bd6']) if c or a else '#ff2bd6,#ffd400,#3df0c6,#7c5cff,#ff2bd6'
        css = f'''      .{P} {{ {box} {base} font-size:{round(72 * k)}px; line-height:1.1; filter:drop-shadow(0 6px 16px rgba(0,0,0,.55)); }}
      .{P} .w {{ display:inline-block; margin:0 0.1em; opacity:0; background:linear-gradient(90deg,{blend}); background-size:300% 100%;
               -webkit-background-clip:text; background-clip:text; color:transparent; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => {{ tl.fromTo(w, {{opacity:0, y:20}}, {{opacity:1, y:0, duration:0.2}}, +w.dataset.t - 0.03); tl.fromTo(w, {{backgroundPosition:"0% 0%"}}, {{backgroundPosition:"100% 0%", duration:2, ease:"none"}}, +w.dataset.t - 0.03); }});')
    elif style == 'outline':
        css = f'''      .{P} {{ {box} {base} font-size:{round(78 * k)}px; line-height:1.05; color:transparent; -webkit-text-stroke:{max(2, round(3 * k))}px {c}; }}
      .{P} .w {{ display:inline-block; margin:0 0.16em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.to(w, {{color:"{a}", scale:1.05, duration:0.1}}, +w.dataset.t - 0.02));')
    elif style == 'plain':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:700; font-size:{round(54 * k)}px; line-height:1.2; color:{c}; text-shadow:0 2px 5px rgba(0,0,0,.55), 0 4px 20px rgba(0,0,0,.5); }}'''
    elif style == 'glow':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:800; font-size:{round(66 * k)}px; line-height:1.15; color:{c}; }}
      .{P} .w {{ display:inline-block; margin:0 0.12em; opacity:.45; text-shadow:0 0 .06em {a}, 0 0 .22em {a}, 0 0 .5em {a}, 0 0 1em {a}; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.to(w, {{opacity:1, duration:0.14}}, +w.dataset.t - 0.03));')
    elif style == 'curve':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; text-transform:uppercase; }}
      .{P} svg {{ display:block; overflow:visible; }}
      .{P} text {{ fill:{c}; stroke:#000; paint-order:stroke fill; stroke-linejoin:round; text-anchor:middle; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => {{ tl.set(w, {{fill:"{a}"}}, +w.dataset.t); tl.set(w, {{fill:"{c}"}}, +w.dataset.e); }});')
        js.append(f'document.querySelectorAll(".{P} svg").forEach((v) => tl.fromTo(v, {{opacity:0, scale:0.88, transformOrigin:"50% 60%"}}, {{opacity:1, scale:1, duration:0.18, ease:"back.out(2)"}}, +v.closest(".clip").dataset.start));')
    elif style == 'marker':
        css = f'''      .{P} {{ {box} font-family:"CaveatBrush"; font-size:{round(92 * k)}px; line-height:1; color:{c}; text-shadow:0 3px 4px rgba(0,0,0,.5), 0 6px 24px rgba(0,0,0,.55); }}
      .{P} .w {{ display:inline-block; margin:0 0.12em; opacity:0; }}
      .{P} .w.k {{ color:{a}; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w, i) => tl.fromTo(w, {{opacity:0, rotation:(i % 2 ? 7 : -7), y:14}}, {{opacity:1, rotation:(i % 2 ? 1.5 : -1.5), y:0, duration:0.2, ease:"power2.out"}}, +w.dataset.t - 0.04));')
    elif style == 'bubble':
        css = f'''      .{P} {{ {box} font-family:"Lilita"; font-size:{round(84 * k)}px; line-height:1.08; color:{c}; -webkit-text-stroke:{max(3, round(13 * k))}px {a}; paint-order:stroke fill; text-shadow:0 {round(9 * k)}px 0 rgba(0,0,0,.38); }}
      .{P} .w {{ display:inline-block; margin:0 0.14em; opacity:0; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.fromTo(w, {{opacity:0, scale:0.3}}, {{opacity:1, scale:1, duration:0.32, ease:"back.out(3)"}}, +w.dataset.t - 0.04));')
    glow = look.get('glow')
    if glow:
        css += f'\n      .{P} .in {{ filter:drop-shadow(0 0 {max(2, round(7 * k))}px {glow}) drop-shadow(0 0 {round(26 * k)}px {glow}); }}'
    base_fs = round({'bold': 74, 'cinema': 44, 'creator': 60, 'studio': 44, 'signature': 78, 'story': 70, 'neon': 76, 'pop': 62, 'boxed': 52, 'highlight': 64, 'zoom': 150, 'bounce': 66, 'colorbox': 66,
                     'slide': 60, 'typewriter': 50, 'glitch': 68, 'gradient': 72, 'outline': 78, 'plain': 54, 'glow': 66, 'curve': 74, 'marker': 92, 'bubble': 84, **DUO}.get(style, preset['size'] if preset else 60) * k)
    n = 0
    for g_i, g in enumerate(groups):
        t0, t1 = _span_times(g_i, groups, dur_end)
        nxt = [x for x in stops if x > t0 + 0.01]          # never overlap the next caption, whatever style it is in
        if nxt:
            t1 = max(min(t1, min(nxt) - 0.04), t0 + 0.2)
        spans = []
        for w in g:
            cls = 'w' + (' k' if key(w) else '') + (f' c{n % (4 if style == "pop" else 3)}' if style in ('neon', 'pop') else '')
            text = _esc(w['w']) + (' ' if style in ('cinema', 'studio', 'story', 'signature', 'boxed', 'plain', 'curve', 'colorbox') else '')
            if style == 'typewriter':
                text = ''.join(f'<span class="ch">{html.escape(c)}</span>' for c in letters(w['w'].strip() + ' '))
            tag = 'tspan' if style == 'curve' else 'span'
            spans.append(f'<{tag} class="{cls}" data-t="{w["t0"]:.3f}" data-e="{w["t1"]:.3f}">{text}</{tag}>')
            n += 1
        inner = ''.join(spans)
        if style in ('boxed', 'colorbox'):
            inner = f'<span class="ln">{inner}</span>'
        own = ''
        if style in DUO:
            i, z = split([w['w'] for w in g], look.get('big', ()))
            huge = ' '.join(bare(w['w']) for w in g[i:z])
            fit = min(wide / ((len(huge) + .6) * EM[style] * base_fs), 1 if style == 'serif' else 1.3)      # a short word grows, a long one shrinks
            long = max([len(w['w'].strip()) for w in g[:i] + g[z:]] or [1])
            small = min(1, 1.8 * fit, wide / (long * LINE[style] * base_fs))      # whole words, and never as big as the huge one
            own = f' style="--f:{fit:.3f};--g:{small:.3f}"'
            word = lambda w, t: f'<span class="w" data-t="{w["t0"]:.3f}" data-e="{w["t1"]:.3f}" data-w="{_esc(t)}">{_esc(t)}</span>'
            line = lambda cls, ws: f'<div class="{cls}">' + ' '.join(word(w, bare(w['w']) if cls == 'h' else w['w']) for w in ws) + '</div>' if ws else ''
            inner = ' '.join(x for x in (line('s', g[:i]), line('h', g[i:z]), line('s', g[z:])) if x)
        elif style == 'curve':
            d, tall, fs = arc(' '.join(w['w'].strip() for w in g), base_fs, wide, look.get('bend', 45))
            spans[-1] = spans[-1].replace(' </tspan>', '</tspan>')               # (a space at the end would push the line off its middle)
            inner = (f'<svg width="{round(wide)}" height="{round(tall)}" viewBox="0 0 {round(wide)} {round(tall)}"><path id="{P}{g_i}p" d="{d}" fill="none"/>'
                     f'<text style="font-size:{fs:.0f}px; stroke-width:{max(2, fs * .07):.0f}px"><textPath href="#{P}{g_i}p" startOffset="50%">{"".join(spans)}</textPath></text></svg>')
        elif look:                                     # a long word gets smaller instead of leaving the frame
            fit = wide / (max(len(w['w'].strip()) for w in g) * EM.get(style, .8) * base_fs)
            own = f' style="font-size:{int(base_fs * fit)}px"' if fit < 1 else ''
        cur = '<i class="cur"></i>' if style in ('story', 'typewriter') else ''
        inner = f'<div class="in">{inner}{cur}</div>' if look else inner + cur
        extra = f' b{g_i % 4}' if style == 'colorbox' else f' duo {style} b{g_i % 4}' if style in DUO else ''
        if preset:
            extra = ' packCap ' + preset['effect']
        body.append(f'<div id="{P}{g_i}" class="clip {P}{extra}" data-start="{max(t0 - 0.03, 0):.3f}" data-duration="{t1 - t0 + 0.03:.3f}" data-track-index="{track + g_i % 2}"{own}>{inner}</div>')
    return css, body, js
