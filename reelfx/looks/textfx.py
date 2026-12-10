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
  pop        party: each word bounces in on its own colour pill"""
import html

STYLES = {
    'bold': 'Bold karaoke', 'cinema': 'Cinema subtitles', 'creator': 'Creator (outlined + white box)', 'studio': 'Studio (clean wide)',
    'signature': 'Signature (Anton + red)', 'story': 'Story (typed + cursor)', 'neon': 'Neon party', 'pop': 'Pop pills',
}
FONTS = '''      @font-face { font-family:"Unbounded"; src:url("assets/fonts/Unbounded.ttf"); font-weight:200 900; }'''


def _esc(w):
    return html.escape(w.strip())


def _span_times(g_i, groups, dur_end):
    g = groups[g_i]
    t0 = g[0]['t0']
    t1 = min(g[-1]['t1'] + 0.3, groups[g_i + 1][0]['t0'] - 0.04) if g_i + 1 < len(groups) else min(g[-1]['t1'] + 0.5, dur_end)
    return t0, max(t1, t0 + 0.2)


def render(style, groups, W, H, keys=(), prefix='tx', dur_end=1e9, track=60, stops=()):
    k = min(W, H) / 1080
    port = H > W
    key = lambda w: any(abs(w['t0'] - t) < 0.02 for t in keys)
    css, body, js = '', [], []
    P = prefix
    top = {'bold': 0.72, 'cinema': 0.86, 'creator': 0.78, 'studio': 0.80, 'signature': 0.70, 'story': 0.70, 'neon': 0.66, 'pop': 0.66}[style]
    if not port:
        top = min(top + 0.06, 0.88)
    box = f'position:absolute; left:{round(W * 0.06)}px; right:{round(W * 0.06)}px; top:{round(H * top)}px; z-index:40; text-align:center;'
    if style == 'bold':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; font-size:{round(74 * k)}px; line-height:1.05; text-transform:uppercase; color:#fff;
               -webkit-text-stroke:{max(2, round(5 * k))}px #000; paint-order:stroke fill; text-shadow:0 6px 18px rgba(0,0,0,.5); }}
      .{P} .w {{ display:inline-block; margin:0 0.12em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => {{ tl.set(w, {{color:"#FFD400", scale:1.08}}, +w.dataset.t); tl.set(w, {{color:"#ffffff", scale:1}}, +w.dataset.e); }});')
    elif style == 'cinema':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:500; font-size:{round(44 * k)}px; color:#fff; text-shadow:0 2px 10px rgba(0,0,0,.7); }}
      .{P} .w {{ opacity:.38; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.to(w, {{opacity:1, duration:0.12}}, +w.dataset.t));')
    elif style == 'creator':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; font-size:{round(60 * k)}px; line-height:1.1; text-transform:uppercase; color:#fff;
               -webkit-text-stroke:{max(2, round(3 * k))}px rgba(0,0,0,.9); paint-order:stroke fill; text-shadow:0 4px 0 rgba(0,0,0,.5), 0 10px 34px rgba(0,0,0,.65); }}
      .{P} .w {{ display:inline-block; margin:0 0.12em; opacity:0; }}
      .{P} .w.k {{ color:#0d0d0d; -webkit-text-stroke:0; text-shadow:none; background:#fff; padding:0 0.14em; border-radius:0.12em; font-size:1.25em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.fromTo(w, {{opacity:0, scale:0.5, y:18}}, {{opacity:1, scale:1, y:0, duration:0.22, ease:"back.out(2.2)"}}, +w.dataset.t - 0.03));')
    elif style == 'studio':
        css = f'''      .{P} {{ {box} font-family:"Unbounded"; font-weight:500; font-size:{round(44 * k)}px; color:#fff; text-shadow:0 2px 12px rgba(0,0,0,.55); }}
      .{P} .w {{ color:rgba(255,255,255,.38); }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.to(w, {{color:"#ffffff", duration:0.12}}, +w.dataset.t - 0.02));')
    elif style == 'signature':
        css = f'''      .{P} {{ {box} font-family:"Anton"; font-size:{round(78 * k)}px; line-height:1.08; text-transform:uppercase; color:#f7f4ef; text-shadow:0 4px 0 rgba(0,0,0,.5), 0 0 28px rgba(0,0,0,.75); }}
      .{P} .w {{ display:inline-block; white-space:pre; opacity:0; }}
      .{P} .w.k {{ color:#ff2a44; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.fromTo(w, {{opacity:0, y:20, filter:"blur(6px)"}}, {{opacity:1, y:0, filter:"blur(0px)", duration:0.24, ease:"power2.out"}}, +w.dataset.t - 0.04));')
    elif style == 'story':
        css = f'''      .{P} {{ {box} text-align:left; font-family:"Montserrat"; font-weight:800; font-size:{round(70 * k)}px; line-height:1.08; letter-spacing:-0.02em; text-transform:lowercase; color:#fff; text-shadow:0 3px 14px rgba(0,0,0,.55); }}
      .{P} .w {{ display:none; }}
      .{P} .cur {{ display:inline-block; width:{max(4, round(8 * k))}px; height:1.0em; background:#fff; vertical-align:-0.12em; margin-left:0.06em; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w) => tl.set(w, {{display:"inline"}}, +w.dataset.t - 0.02));')
    elif style == 'neon':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; font-style:italic; font-size:{round(76 * k)}px; line-height:1.05; text-transform:uppercase; color:#fff; }}
      .{P} .w {{ display:inline-block; margin:0 0.1em; opacity:0; }}
      .{P} .w.c0 {{ text-shadow:0 0 8px #fff, 0 0 22px #ff2bd6, 0 0 46px #ff2bd6; }}
      .{P} .w.c1 {{ text-shadow:0 0 8px #fff, 0 0 22px #2be8ff, 0 0 46px #2be8ff; }}
      .{P} .w.c2 {{ text-shadow:0 0 8px #fff, 0 0 22px #b6ff2b, 0 0 46px #b6ff2b; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w, i) => tl.fromTo(w, {{opacity:0, scale:1.8, rotation:(i % 2 ? 6 : -6)}}, {{opacity:1, scale:1, rotation:0, duration:0.25, ease:"back.out(2.4)"}}, +w.dataset.t - 0.03));')
    elif style == 'pop':
        css = f'''      .{P} {{ {box} font-family:"Montserrat"; font-weight:900; font-size:{round(62 * k)}px; line-height:1.35; text-transform:uppercase; color:#111; }}
      .{P} .w {{ display:inline-block; margin:0.06em 0.08em; padding:0.02em 0.28em; border-radius:0.3em; opacity:0; box-shadow:0 6px 18px rgba(0,0,0,.35); }}
      .{P} .w.c0 {{ background:#ffd400; }} .{P} .w.c1 {{ background:#ff5ec8; color:#fff; }} .{P} .w.c2 {{ background:#3df0c6; }} .{P} .w.c3 {{ background:#ffffff; }}'''
        js.append(f'document.querySelectorAll(".{P} .w").forEach((w, i) => tl.fromTo(w, {{opacity:0, y:40, scale:0.6, rotation:(i % 2 ? 5 : -5)}}, {{opacity:1, y:0, scale:1, rotation:(i % 2 ? 2 : -2), duration:0.3, ease:"back.out(2.6)"}}, +w.dataset.t - 0.03));')
    n = 0
    for g_i, g in enumerate(groups):
        t0, t1 = _span_times(g_i, groups, dur_end)
        nxt = [x for x in stops if x > t0 + 0.01]          # never overlap the next caption, whatever style it is in
        if nxt:
            t1 = max(min(t1, min(nxt) - 0.04), t0 + 0.2)
        spans = []
        for w in g:
            cls = 'w' + (' k' if key(w) else '') + (f' c{n % (4 if style == "pop" else 3)}' if style in ('neon', 'pop') else '')
            text = _esc(w['w']) + (' ' if style in ('cinema', 'studio', 'story', 'signature') else '')
            spans.append(f'<span class="{cls}" data-t="{w["t0"]:.3f}" data-e="{w["t1"]:.3f}">{text}</span>')
            n += 1
        cur = '<i class="cur"></i>' if style == 'story' else ''
        body.append(f'<div id="{P}{g_i}" class="clip {P}" data-start="{max(t0 - 0.03, 0):.3f}" data-duration="{t1 - t0 + 0.03:.3f}" data-track-index="{track + g_i % 2}">{"".join(spans)}{cur}</div>')
    return css, body, js
