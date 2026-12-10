"""3D FX pack: Three.js effects wrapped around the person cutout (front/behind split at the person's depth).

Each effect is a JS module in reelfx/fx/<effect>.js sharing reelfx/fx/core.js. This builder samples where the
person is over time (from the matte), picks beats from the transcript, and writes the HyperFrames page.
Editable plan: <work>/build/plan_fx_<effect>.json (beats = seconds where the effect flares; words; colours)."""
import json, os, shutil, statistics, subprocess
import numpy as np
from .. import project, sfx as SFX
from ..prep import alpha_at
from ..util import PKG, log
from .common import groups, caption_markup, caption_css, cinema_css, clean, score, STOP
from .clean import plan as clean_plan

EFFECTS = {
    # blend: screen = glowing light on black, composited with screen; normal = solid lit objects
    'coil':   dict(blend='screen', colors=['#4FE8FF', '#FFB23F'], bg='brightness(0.5) saturate(0.8)', title='Word Coil', bloom=0.85),
    'split':  dict(blend='normal', colors=['#FFB347', '#FF2BD6'], bg='brightness(0.7)', title='Split World', bloom=0.35, text='cinema'),
    'timeline': dict(blend='normal', colors=['#38E1FF', '#FF3FA4'], bg='brightness(0.5) saturate(0.8)', title='Chrome Timeline', bloom=0.45),
    'helix':  dict(blend='screen', colors=['#36E7FF', '#FF3D9A'], bg='brightness(0.6) saturate(0.85)', title='DNA Helix', bloom=0.6, text='cinema'),
    'orbit':  dict(blend='normal', colors=['#FFC24B', '#5CE1FF'], bg='brightness(0.6) saturate(0.85)', title='Orbit'),
    'warp':   dict(blend='screen', colors=['#7FD8FF', '#FF6AD5'], bg='brightness(0.7)', title='Warp Tunnel', bloom=0.5, text='cinema'),
    'holo':   dict(blend='screen', colors=['#00F0FF', '#FF2BD6'], bg='brightness(0.55) saturate(0.7)', title='Hologram Grid'),
    'comic':  dict(blend='normal', colors=['#FFE600', '#FF3B30'], bg='brightness(0.75) saturate(1.1)', title='Comic Panels'),
    'impact': dict(blend='normal', colors=['#FF7A1A', '#C9D0D8'], bg='brightness(0.62) saturate(0.8)', title='Impact Letters'),
}


def track(cut, W, H, dur, step=0.25):
    """[t, centre x, head top, shoulder width] in px, sampled from the matte and lightly smoothed."""
    out = []
    for t in np.arange(0.0, max(dur - 0.05, 0.1), step):
        a, s = alpha_at(cut, float(t), W, H)
        rows = np.where(a.sum(axis=1) > a.shape[1] * 0.06)[0]
        if len(rows) == 0:
            out.append([float(t), W / 2, H * 0.3, W * 0.4]); continue
        top = rows[0]
        band = a[top:top + max(3, int(a.shape[0] * 0.12))].sum(axis=0)
        cx = float((band * np.arange(a.shape[1])).sum() / max(band.sum(), 1e-6))
        sh = a[min(a.shape[0] - 1, top + int(a.shape[0] * 0.22)):min(a.shape[0], top + int(a.shape[0] * 0.3))]
        wd = float((sh > 0.5).sum(axis=1).mean()) if sh.size else a.shape[1] * 0.4
        # neck line: first row below the head where the silhouette gets much wider than the head (shoulders)
        widths = (a > 0.5).sum(axis=1); n = a.shape[0]
        hw = float(np.median(widths[top + int(n * 0.03):top + int(n * 0.08)] if top + int(n * 0.08) < n else widths[top:]) or 1)
        below = np.where(widths[top + int(n * 0.05):] > hw * 1.8)[0]
        neck = top + int(n * 0.05) + int(below[0]) if len(below) else top + int(n * 0.2)
        out.append([round(float(t), 3), cx * s, top * s, wd * s, neck * s])
    arr = np.array(out)
    for k in (1, 2, 3, 4):                                   # 3-tap smoothing so effects don't jitter with the matte
        v = arr[:, k].copy(); arr[1:-1, k] = (v[:-2] + v[1:-1] * 2 + v[2:]) / 4
    return [[round(x, 1) for x in r] for r in arr.tolist()]


def frames(cam, times, b, trk, W, H, w=600):
    """Square stills of the clip centred on the speaker's face at given times (comic panel art)."""
    paths = []
    side = min(W, H)
    for i, t in enumerate(times):
        row = min(trk, key=lambda r: abs(r[0] - t))
        x = int(min(max(row[1] - side / 2, 0), W - side)); y = int(min(max(row[2] - side * 0.12, 0), H - side))
        p = f'{b}/../assets/fx/panel{i}.jpg'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', cam, '-frames:v', '1',
                        '-vf', f'crop={side}:{side}:{x}:{y},scale={w}:{w}', '-q:v', '3', p], check=True)
        paths.append(f'assets/fx/panel{i}.jpg')
    return paths


def build(r, effect='helix', replan=False, captions=True, words=None):
    E = EFFECTS[effect]
    cine = E.get('text') == 'cinema'               # cinematic text layer: letterbox, blur-in hero titles, film subtitles
    if effect in ('coil', 'timeline'):
        captions = False                           # the coil already spells out every word
    W, H, dur, work, A, b = r['W'], r['H'], r['dur'], r['work'], r['assets'], r['build']
    tlj = json.load(open(f'{b}/timeline.json'))
    os.makedirs(f'{A}/fx', exist_ok=True)
    for f in ('core.js', f'{effect}.js'):
        shutil.copy(f'{PKG}/fx/{f}', f'{A}/fx/{f}')
    pf = f'{b}/plan_fx_{effect}.json'
    if replan or not os.path.exists(pf):
        cp = clean_plan(tlj, W, H, dur)
        P = dict(beats=cp['punches'], words=[dict(t=round(x['t0'], 3), word=x['word']) for x in cp['beats']],
                 colors=E['colors'], intro=0.15)
        if words:                                  # user-chosen words replace the transcript picks, in order
            P['words'] = [dict(t=x['t'], word=w.upper()) for x, w in zip(P['words'], words)] if P['words'] else []
            if effect == 'impact':
                P['impacts'] = [dict(t=max(round(b, 3), 0.6), word=w.upper()) for b, w in zip(P['beats'], words)]
        json.dump(P, open(pf, 'w'), indent=1)
    P = json.load(open(pf))
    trk_f = f'{b}/track.json'
    if not os.path.exists(trk_f) or os.path.getmtime(trk_f) < os.path.getmtime(f'{A}/cutout.webm') or len(json.load(open(trk_f))[0]) < 5:
        json.dump(track(f'{A}/cutout.webm', W, H, dur), open(trk_f, 'w'))
    shake_js = []
    stream = [dict(t=round(w['t0'], 3), w=clean(w['w']).strip('-').upper()) for w in tlj['words'] if clean(w['w']).strip('-')]
    if (effect == 'timeline' or cine) and (words or 'heroes' not in P):   # hero words: every time a chosen word is said
        want = [w.upper() for w in words] if words else [x['word'].strip('-') for x in P['words']][:4]
        hs = [dict(t=x['t'], word=x['w']) for x in stream if x['w'] in want]
        if not words:                              # auto picks: keep them at least 1.2 s apart
            hs = [h for i, h in enumerate(hs) if all(abs(h['t'] - g['t']) > 1.2 for g in hs[:i])]
        P['heroes'] = hs; json.dump(P, open(pf, 'w'), indent=1)
    if effect in ('warp', 'holo') and 'swap' not in P:          # moment the room disappears (warp: just before the first hero)
        hs = [h['t'] for h in P.get('heroes', []) if h['t'] > 0.6]
        P['swap'] = round(hs[0] - 0.15, 3) if effect == 'warp' and hs else next((x for x in P['beats'] if 0.9 <= x <= dur * 0.5), round(min(1.2, dur * 0.3), 2))
        json.dump(P, open(pf, 'w'), indent=1)
    cfg = dict(effect=effect, swap=P.get('swap', 0), W=W, H=H, dur=dur, blend=E['blend'], colors=P['colors'], beats=P['beats'], words=P['words'],
               intro=P.get('intro', 0.15), track=json.load(open(trk_f)), bloom=P.get('bloom', E.get('bloom', 0)),
               glyphs=''.join(sorted({c for w in tlj['words'] for c in clean(w['w']).upper() if c.isalnum()})) or '01')
    if effect == 'impact':                         # one slam per beat, on the key word nearest to it
        if 'impacts' not in P:
            imp = []
            for bt in P['beats'][:4]:
                w = min(P['words'], key=lambda x: abs(x['t'] - bt)) if P['words'] else dict(word='WOW')
                tt = max(round(bt, 3), 0.6)
                if not imp or tt - imp[-1]['t'] > 1.6:
                    imp.append(dict(t=tt, word=w['word']))
            P['impacts'] = imp; json.dump(P, open(pf, 'w'), indent=1)
        cfg['impacts'] = P['impacts']; cfg['material'] = P.get('material', 'metal')
        amp = W * 0.012                            # whole-frame shake on every slam
        kf = ','.join(f'{{x:{amp * a:.1f}, y:{amp * b:.1f}, duration:0.035}}' for a, b in [(1, -1.2), (-1, 0.9), (0.7, 0.6), (-0.5, -0.5), (0.3, 0.3), (-0.15, 0.1), (0, 0)])
        shake_js = [f'tl.to("#stage", {{keyframes:[{kf}], ease:"none"}}, {x["t"]:.3f});' for x in P['impacts']]
    if effect in ('coil', 'timeline') or cine:     # every spoken word, in order
        cfg['stream'] = stream
    if effect == 'timeline' or cine:
        cfg['heroes'] = P['heroes']
        if words:                                  # first chosen word = the warm side, the rest = the neon side
            cfg['sides'] = {w.upper(): (-1 if i == 0 else 1) for i, w in enumerate(words)}
        amp = W * 0.01
        kf = ','.join(f'{{x:{amp * a:.1f}, y:{amp * b:.1f}, duration:0.035}}' for a, b in [(1, -1.2), (-1, 0.9), (0.7, 0.6), (-0.5, -0.5), (0.3, 0.3), (0, 0)])
        shake_js = [f'tl.to("#stage", {{keyframes:[{kf}], ease:"none"}}, {x["t"]:.3f});' for x in P['heroes']]
        if effect != 'split':
            shake_js = shake_js if effect == 'timeline' else []   # cinematic effects don't shake the frame
        if effect == 'timeline':
            shake_js += ['tl.set("#flash", {opacity:0}, 0);'] + [f'tl.to("#flash", {{opacity:0.35, duration:0.03}}, {x["t"]:.3f}); tl.to("#flash", {{opacity:0, duration:0.3}}, {x["t"] + 0.03:.3f});' for x in P['heroes']]
        else:                                      # split: cinematic titles - thin, wide-tracked, blurring into focus between hairlines
            hs = P['heroes']; sides = cfg.get('sides', {})
            for k, x in enumerate(hs):
                end = hs[k + 1]['t'] - 0.12 if k + 1 < len(hs) else min(x['t'] + 2.0, dur - 0.05)
                t0 = max(x['t'] - 0.1, 0)
                shake_js += [f'tl.set("#hw{k}", {{xPercent:-50, yPercent:-50, opacity:0}}, 0);',
                             f'tl.fromTo("#hw{k}", {{opacity:0, filter:"blur(18px)", letterSpacing:"0.95em", scale:1.08}}, {{opacity:1, filter:"blur(0px)", letterSpacing:"0.42em", scale:1, duration:0.7, ease:"power3.out"}}, {t0:.3f});',
                             f'tl.to("#hw{k}", {{scale:1.035, duration:{max(end - t0 - 0.7, 0.1):.3f}, ease:"none"}}, {t0 + 0.7:.3f});',
                             f'tl.fromTo("#hw{k} i", {{scaleX:0}}, {{scaleX:1, duration:0.8, ease:"power3.out"}}, {t0 + 0.1:.3f});',
                             f'tl.to("#hw{k}", {{opacity:0, filter:"blur(10px)", duration:0.3, ease:"power1.in"}}, {end - 0.2:.3f});']
    if effect == 'coil':
        cfg['turns'] = P.get('turns', 2.3)
        cfg['words'] = [dict(t=x['t'], word=x['word'].strip('-')) for x in P['words']]
    if effect == 'comic':
        ts = [x['t'] + 0.3 for x in P['words']][:6] or [dur * 0.3]
        cfg['panels'] = frames(f'{A}/cam.mp4', [min(t, dur - 0.1) for t in ts], b, cfg['track'], W, H)

    snd = SFX.write_all(A)
    sounds = [(0.1, snd['riser'], 1.6, 0.25)] if effect not in ('impact', 'timeline') and not cine else []
    hit = {'split': ('click', 0.55), 'timeline': ('click', 0.5), 'coil': ('whoosh', 0.3), 'helix': ('click', 0.5), 'orbit': ('whoosh', 0.3), 'warp': ('whoosh', 0.4), 'holo': ('pop', 0.3),
           'comic': ('punch', 0.4), 'impact': ('boom', 0.6)}[effect]
    for t in ([x['t'] for x in P['impacts']] if effect == 'impact' else [x['t'] for x in P['heroes']] if effect == 'timeline' or cine else P['beats']):
        sounds.append((max(t - (0.08 if hit[0] == 'whoosh' else 0), 0), snd[hit[0]], 2.4 if hit[0] == 'boom' else 0.5, hit[1]))
    if effect == 'timeline':
        sounds += [(x['t'], snd['tick'], 0.04, 0.18) for x in cfg['stream'] if x['t'] > 0.05]   # a soft tick per word
    if effect == 'comic':
        sounds += [(max(x['t'] - 0.02, 0), snd['pop'], 0.12, 0.35) for x in P['words']]

    js = list(shake_js) if effect in ('impact', 'timeline') or cine else []
    extra = pre = ''
    if cine:
        sides = cfg.get('sides', {})
        tint = (lambda w, k: 'warm' if sides.get(w, -1 if k == 0 else 1) < 0 else 'cool') if effect == 'split' else (lambda w, k: 'c0' if k % 2 == 0 else 'c1')
        extra = ''.join(f'<div id="hw{k}" class="clip hw {tint(x["word"], k)}" data-start="0" data-duration="{dur:.3f}" data-track-index="{20 + k}" data-layout-allow-overlap style="font-size:{min(round(min(W, H) * 0.105), int(W * 0.9 / (len(x['word']) * 1.2)))}px"><i class="rule"></i><span>{x["word"]}</span><i class="rule"></i></div>' for k, x in enumerate(P['heroes']))
        extra += (f'<div id="lbT" class="clip" data-start="0" data-duration="{dur:.3f}" data-track-index="18" style="position:absolute;left:0;top:0;width:{W}px;height:{round(H * 0.085)}px;background:#000"></div>'
                  f'<div id="lbB" class="clip" data-start="0" data-duration="{dur:.3f}" data-track-index="19" style="position:absolute;left:0;top:{H - round(H * 0.085)}px;width:{W}px;height:{round(H * 0.085)}px;background:#000"></div>')
    if effect == 'timeline':
        extra = f'<div id="flash" class="clip" data-start="0" data-duration="{dur:.3f}" data-track-index="16" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;background:#fff;opacity:0"></div>'
    if effect == 'comic':                          # halftone print texture on the background plate only
        pre = (f'<div id="dots" class="clip" data-start="0" data-duration="{dur:.3f}" data-track-index="2" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;'
               f'background:radial-gradient(circle, rgba(0,0,0,.55) 1.6px, rgba(0,0,0,0) 2.4px) 0 0/9px 9px;mix-blend-mode:multiply;opacity:.55"></div>')
    if 'swap' in P and effect in ('warp', 'holo'):
        sw = P['swap']
        c1 = P['colors'][0]
        js += [f'tl.to("#cam", {{opacity:0, duration:0.25}}, {sw:.3f});',
               f'tl.set("#cut", {{filter:"drop-shadow(0 0 {W * 0.012:.0f}px {c1}) drop-shadow(0 0 {W * 0.035:.0f}px {c1}88)"}}, {sw:.3f});',
               'tl.set("#flash", {opacity:0}, 0);', f'tl.to("#flash", {{opacity:{0.45 if effect == "warp" else 0.85}, duration:0.04}}, {sw:.3f});',
               f'tl.to("#flash", {{opacity:0, duration:0.45}}, {sw + 0.04:.3f});']
        extra += f'<div id="flash" class="clip" data-start="{sw:.3f}" data-duration="0.6" data-track-index="16" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;background:#fff"></div>'
        sounds.append((max(sw - 0.05, 0), snd['whoosh'] if effect == 'warp' else snd['boom'], 1.2 if effect == 'warp' else 2.6, 0.45 if effect == 'warp' else 0.55))
        if effect == 'holo':                       # the speaker becomes a hologram: tinted twin + flicker + scanlines
            extra += (f'<video id="cut2" class="clip full" src="assets/cutout.webm" data-start="{sw:.3f}" data-media-start="{sw:.3f}" data-duration="{dur - sw:.3f}" data-track-index="11" muted data-layout-allow-occlusion '
                      f'style="mix-blend-mode:screen;filter:grayscale(1) sepia(1) hue-rotate(140deg) saturate(5) brightness(0.9)"></video>'
                      f'<div id="scanl" class="clip" data-start="{sw:.3f}" data-duration="{dur - sw:.3f}" data-track-index="12" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;'
                      f'background:repeating-linear-gradient(0deg, rgba(0,240,255,.10) 0 2px, rgba(0,0,0,0) 2px 6px);mix-blend-mode:screen"></div>')
            js += ['tl.set("#cut2", {opacity:0}, 0);',
                   f'tl.to("#cut2", {{keyframes:[{{opacity:0.9,duration:0.05}},{{opacity:0.2,duration:0.05}},{{opacity:0.8,duration:0.06}},{{opacity:0.1,duration:0.05}},{{opacity:0.7,duration:0.08}},{{opacity:0.35,duration:0.3}}]}}, {sw:.3f});',
                   f'tl.fromTo("#scanl", {{backgroundPosition:"0px 0px"}}, {{backgroundPosition:"0px 120px", duration:{dur - sw:.3f}, ease:"none"}}, {sw:.3f});']
            for bt in P['beats']:
                if bt > sw:
                    js.append(f'tl.to("#cut2", {{keyframes:[{{opacity:0.85,duration:0.04}},{{opacity:0.15,duration:0.05}},{{opacity:0.35,duration:0.2}}]}}, {bt:.3f});')
    blend = 'mix-blend-mode:screen;' if E['blend'] == 'screen' else ''
    css = f'''      #cam {{ filter:{E['bg']}; }}
      canvas.fx {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; {blend} pointer-events:none; }}
      #vig {{ background:radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,.45) 100%); }}
{(cinema_css(W, H) if cine else caption_css(W, H, 0.74 if H > W else 0.82)) if captions else ''}
      .hw {{ position:absolute; left:{W // 2}px; top:{round(H * (0.62 if W > H * 1.2 else 0.73 if W > H * 0.7 else 0.58))}px; font-family:"Montserrat", sans-serif; font-weight:300; font-size:{round(min(W, H) * 0.105)}px;
             line-height:1; white-space:nowrap; text-align:center; color:#fff; letter-spacing:0.42em; padding-left:0.42em; text-transform:uppercase; }}
      .hw span {{ display:block; padding:0.18em 0; }}
      .hw.warm span {{ text-shadow:0 2px 3px rgba(0,0,0,.9), 0 0 24px rgba(40,14,0,.85), 0 0 14px rgba(255,190,110,.9), 0 0 60px rgba(255,150,60,.5); }}
      .hw.cool span {{ text-shadow:0 2px 3px rgba(0,0,0,.9), 0 0 24px rgba(10,0,30,.85), 0 0 14px rgba(120,230,255,.9), 0 0 60px rgba(255,60,200,.5); }}
      .hw.c0 span {{ text-shadow:0 2px 3px rgba(0,0,0,.9), 0 0 24px rgba(0,0,0,.8), 0 0 14px {P['colors'][0]}, 0 0 60px {P['colors'][0]}88; }}
      .hw.c1 span {{ text-shadow:0 2px 3px rgba(0,0,0,.9), 0 0 24px rgba(0,0,0,.8), 0 0 14px {P['colors'][1]}, 0 0 60px {P['colors'][1]}88; }}
      .hw i.rule {{ display:block; height:2px; margin:0 auto; width:62%; background:linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.85), rgba(255,255,255,0)); transform-origin:50% 50%; }}'''
    cap_html, cap_js = ('', [])
    if captions:
        gs = [[dict(w=w['w'], t0=w['t0'], t1=w['t1']) for w in g] for g in groups(tlj['words'])]
        cap_html, cap_js = caption_markup(gs, dur, P['colors'][0], 30, style='cinema' if cine else 'bold')
    body = f'''      <div id="stage" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px" data-layout-allow-overflow data-layout-allow-overlap>
      <video id="cam" class="clip full" src="assets/cam.mp4" data-start="0" data-media-start="0" data-duration="{dur:.3f}" data-track-index="1" data-has-audio="true"></video>
      {pre}
      <canvas id="back" class="fx" width="{W}" height="{H}" data-layout-allow-overlap></canvas>
      <video id="cut" class="clip full" src="assets/cutout.webm" data-start="0" data-media-start="0" data-duration="{dur:.3f}" data-track-index="10" muted data-layout-allow-occlusion></video>
      <canvas id="front" class="fx" width="{W}" height="{H}" data-layout-allow-overlap></canvas>
      </div>
      <div id="vig" class="clip full" data-start="0" data-duration="{dur:.3f}" data-track-index="15"></div>
      {extra}
      {cap_html}
      {project.audio_tags(sounds, dur)}
      <script>window.FX = {json.dumps(cfg)};</script>
      <script type="module" src="assets/fx/{effect}.js"></script>'''
    project.write(work, project.page(W, H, dur, css, body, js + cap_js), f'reelfx-{effect}')
    sw = f'{work}/.software-gl'
    if effect == 'impact':
        open(sw, 'w').write('extruded letters lose the hardware WebGL context in headless Chrome on macOS\n')
    elif os.path.exists(sw):
        os.remove(sw)
    beats = P['beats']
    times = [0.3, 1.2] + [x + 0.2 for x in beats[1:3]] + [dur * 0.8] + ([P['swap'] - 0.2, P['swap'] + 0.5] if 'swap' in P else [])
    if effect == 'timeline' or cine:
        times = [0.3] + ([P['swap'] + 0.3] if 'swap' in P else []) + [x['t'] + d for x in P['heroes'][:3] for d in (-0.12, 0.25)] + [dur * 0.9]
    return sorted({round(min(t, dur - 0.1), 2) for t in times})
