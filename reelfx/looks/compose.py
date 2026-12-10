"""CUSTOM look: the full video, plus effects placed on the whole video or on dragged time ranges.

edits.json:
  {"captions": "creator" | "none",                       # base caption style for every word not covered by a text segment
   "segments": [ {"type": "text",    "style": "neon", "t0": 3.2, "t1": 7.9},      # a caption style on just this range
                 {"type": "overlay", "query": "confetti", "t0": 5, "t1": 6.5},     # a VFX overlay from the asset library
                 {"type": "zoom",    "t0": 2, "t1": 4},                            # punch-in
                 {"type": "shake",   "t0": 9, "t1": 9.5},
                 {"type": "bw",      "t0": 12, "t1": 15},                          # black and white
                 {"type": "title",   "text": "DAY 1", "t0": 0, "t1": 2} ] }        # your own big text
Times are in seconds of the video as you see it in the app (source time, minus --start). With silence cutting
on, they are mapped through the cut so the effects stay on the same words."""
import html, json, os
from .. import project, sfx as SFX, brain, library
from ..util import log
from .common import groups, clean
from . import textfx

OVERLAY_SFX = {'confetti': 'pop', 'explosion': 'boom', 'fire': 'whoosh', 'glitch': 'glitch', 'light': 'shimmer', 'speed': 'swoosh'}


def build(r, edits, captions=True):
    from ..prep import to_cut
    W, H, dur, work, A, b = r['W'], r['H'], r['dur'], r['work'], r['assets'], r['build']
    tl = json.load(open(f'{b}/timeline.json'))
    ws = tl['words']
    segs_map = r.get('segs')
    mp = (lambda t: to_cut(t, segs_map, dur)) if segs_map and len(segs_map) > 1 else (lambda t: min(max(t, 0), dur))
    segs = []
    for s in edits.get('segments', []):
        a, z = mp(float(s.get('t0', 0))), mp(float(s.get('t1', dur)))
        if z - a > 0.05:
            segs.append(dict(s, t0=round(a, 3), t1=round(z, 3)))
    keys = [h['t'] for h in brain.analyze(ws, dur)['heroes']] if ws else []
    k = min(W, H) / 1080
    snd = SFX.write_all(A)
    css = [textfx.FONTS, f'''      #stage {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; transform-origin:50% 40%; }}
      .bw {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; background:#808080; mix-blend-mode:saturation; z-index:20; pointer-events:none; }}
      .ttl {{ position:absolute; left:{round(W * 0.06)}px; right:{round(W * 0.06)}px; top:{round(H * 0.12)}px; z-index:45; text-align:center; color:#fff;
              font-family:"Anton"; text-transform:uppercase; line-height:0.95; text-shadow:0 8px 30px rgba(0,0,0,.55); }}''']
    body = ['      <div id="stage">',
            f'      <video id="cam" class="clip full" src="assets/cam.mp4" data-start="0" data-media-start="0" data-duration="{dur:.3f}" data-track-index="1" data-has-audio="true"></video>',
            '      </div>']
    js, sounds = ['tl.set("#stage", {scale:1, x:0, y:0}, 0);'], []
    # captions: text segments own their words; the base style takes the rest
    text_segs = [s for s in segs if s['type'] == 'text']
    owned = lambda w: next((s for s in text_segs if s['t0'] <= w['t0'] < s['t1']), None)
    if captions:
        buckets = {}
        for w in ws:
            s = owned(w)
            style = s['style'] if s else edits.get('captions', 'none')
            if style and style != 'none':
                buckets.setdefault((style, text_segs.index(s) if s else -1), []).append(w)
        plan = []
        for n, ((style, si), words) in enumerate(sorted(buckets.items(), key=lambda kv: kv[1][0]['t0'])):
            plan.append((n, style, groups(words, max_words=4 if style not in ('story',) else 6, max_chars=24 if style != 'story' else 30)))
        stops = sorted(g[0]['t0'] for _, _, gs in plan for g in gs)
        for n, style, gs in plan:
            c, h, j = textfx.render(style, gs, W, H, keys, prefix=f'tx{n}', dur_end=dur, track=60 + n * 2, stops=stops)
            css.append(c); body += ['      ' + x for x in h]; js += j
    # other segments
    vfx, used = [], {}
    for i, s in enumerate(segs):
        a, z = s['t0'], s['t1']
        if s['type'] == 'zoom':
            js += [f'tl.to("#stage", {{scale:1.16, duration:0.22, ease:"power3.out"}}, {a:.3f});', f'tl.to("#stage", {{scale:1, duration:0.3, ease:"power2.inOut"}}, {z:.3f});']
            sounds.append((a, snd['whoosh'], 0.4, 0.25))
        elif s['type'] == 'shake':
            amp = W * 0.012
            kf = ','.join(f'{{x:{amp * p:.1f}, y:{amp * q:.1f}, duration:0.04}}' for p, q in [(1, -1), (-1, 0.8), (0.7, 0.6), (-0.5, -0.5), (0.3, 0.3), (0, 0)])
            js.append(f'tl.to("#stage", {{keyframes:[{kf}], repeat:{max(0, int((z - a) / 0.24) - 1)}}}, {a:.3f});')
            sounds.append((a, snd['punch'], 0.4, 0.35))
        elif s['type'] == 'bw':
            body.append(f'      <div class="clip bw" data-start="{a:.3f}" data-duration="{z - a:.3f}" data-track-index="{20 + i % 2}"></div>')
        elif s['type'] == 'title' and s.get('text'):
            fs = round(min(200 * k, W * 0.88 / max(len(s['text']) * 0.48, 1)))
            body.append(f'      <div id="tt{i}" class="clip ttl" data-start="{a:.3f}" data-duration="{z - a:.3f}" data-track-index="{24 + i % 2}" style="font-size:{fs}px">{html.escape(s["text"])}</div>')
            js += [f'tl.fromTo("#tt{i}", {{opacity:0, scale:1.4, filter:"blur(10px)"}}, {{opacity:1, scale:1, filter:"blur(0px)", duration:0.3, ease:"power3.out"}}, {a:.3f});',
                   f'tl.to("#tt{i}", {{opacity:0, duration:0.2}}, {max(z - 0.2, a):.3f});']
            sounds.append((a, snd['click'], 0.3, 0.4))
        elif s['type'] == 'overlay':
            q = s.get('query', 'light leak')
            res = [x for x in library.search(q, 'vfx', n=6) if x.get('blend') in ('screen', 'alpha')]
            if not res:
                log(f'custom: no overlay for {q!r} in the library (reelfx assets fetch "{q}" --kind vfx)'); continue
            pick = next((x for x in res if x['id'] != used.get(q)), res[0]); used[q] = pick['id']
            vfx.append(dict(t=a, dur=z - a, path=pick['path'], blend=pick['blend'], query=q))
            sq = next((v for kk, v in OVERLAY_SFX.items() if kk in q), None)
            if sq:
                hit = library.search(sq, 'sfx', n=1)
                if hit:
                    vfx[-1]['sfx'] = hit[0]
    body.append('      ' + project.audio_tags(sounds, dur))
    project.write(work, project.page(W, H, dur, '\n'.join(css), '\n'.join(body), js), 'reelfx-custom')
    if vfx:                                             # overlays (and their matching sounds) through the cue layer
        from .. import cues
        edl = dict(vfx=vfx, sfx=[dict(t=v['t'], path=v['sfx']['path'], builtin=v['sfx'].get('builtin')) for v in vfx if v.get('sfx')])
        cues.inject(work, W, H, dur, edl)
    log(f'custom: captions {edits.get("captions", "none")}, {len(segs)} effects ({", ".join(sorted({s["type"] for s in segs})) or "-"})')
    times = [0.5] + [s['t0'] + min(0.4, (s['t1'] - s['t0']) / 2) for s in segs[:6]] + [dur * 0.5, dur - 0.3]
    return sorted({round(min(max(t, 0.1), dur - 0.1), 2) for t in times})
