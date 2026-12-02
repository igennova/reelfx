"""CRAZY look #1 — WORLD SWAP: the room is torn open by a portal next to your head and you're suddenly
standing in an AI-generated world (local FLUX), with flash, sparks, shake, rim light and a grade shift.
Ported from the hand-built "hairbrush wand" reel (day08): portal = expanding clip-path circle behind the cutout.

Plan (editable): <work>/build/plan_worldswap.json — "at" (reveal second), "portal" [x, y], prompt, seed."""
import hashlib, json, math, os, shutil, statistics, subprocess
from .. import project, sfx as SFX
from ..prep import alpha_at
from ..util import log, run, which_or
from .common import score, groups, caption_markup, caption_css, head_box, clean

EMPTY = 'Empty deserted place, nobody there, zero humans, no figures. '
STYLE = ', cinematic photorealistic film still, anamorphic, volumetric light, highly detailed, moody'


def nz(i, k):
    v = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
    return (v - math.floor(v)) * 2 - 1


def generate(prompt, seed, W, H, out, b):
    """Local FLUX.1-schnell via mflux (Apple Silicon). Cached per prompt+seed+shape."""
    key = hashlib.sha1(f'{prompt}|{seed}|{W > H}'.encode()).hexdigest()[:12]
    cached = f'{b}/world_{key}.png'
    if not os.path.exists(cached):
        mf = which_or('REELFX_FLUX', 'mflux-generate', '~/.venvs/flux/bin/mflux-generate')
        if not mf:
            raise SystemExit('reelfx: FLUX not found. Install mflux (pip install mflux) or set REELFX_FLUX, or pass --bg image.png')
        gw, gh = (768, 1344) if H > W else (1344, 768)
        run([mf, '--model', os.environ.get('REELFX_FLUX_MODEL', 'mflux-community/flux-1-schnell-mflux-q4'), '--base-model', 'schnell',
             '--steps', '4', '--width', gw, '--height', gh, '--seed', seed, '--output', cached,
             '--prompt', EMPTY + prompt + STYLE], heavy=True)
    shutil.copy(cached, out)


def palette(img):
    """Mean colour + a bright saturated rim colour of the generated world."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', img, '-vf', 'scale=1:1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True).stdout
    r, g, b = raw[:3] if len(raw) >= 3 else (120, 110, 100)
    mx = max(r, g, b, 1)
    rim = tuple(min(255, int(40 + 215 * (c / mx) ** 1.6)) for c in (r, g, b))
    return (r, g, b), rim


def open_spot(a, s, W, H):
    """Portal centre: the point in the upper half of the frame with the most visible background around it."""
    import numpy as np
    h, w = a.shape; rad = max(2, int(W * 0.1 / s))
    best = None
    for y in range(int(h * 0.14), int(h * 0.5), max(1, rad // 2)):
        for x in range(int(w * 0.18), int(w * 0.82), max(1, rad // 2)):
            free = 1 - float(a[max(0, y - rad):y + rad, max(0, x - rad):x + rad].mean())
            sc = free - 0.25 * (y / h) - 0.5 * abs(x / w - 0.5)   # prefer higher up and away from the edges
            if best is None or sc > best[0]:
                best = (sc, x, y)
    return [round(best[1] * s), round(best[2] * s)]


def auto_at(words, dur):
    if not words:
        return round(dur * 0.35, 2)
    med = statistics.median([w.get('db', -30) for w in words])
    lo, hi = max(1.4, dur * 0.22), min(dur * 0.55, dur - 3.0)
    cand = [w for w in words if lo <= w['t0'] <= hi] or words
    return round(max(cand, key=lambda w: score(w, med))['t0'], 3)


def build(r, prompt=None, bg=None, at=None, seed=7, replan=False, captions=True):
    W, H, dur, work, A = r['W'], r['H'], r['dur'], r['work'], r['assets']
    tlj = json.load(open(f'{r["build"]}/timeline.json'))
    pf = f'{r["build"]}/plan_worldswap.json'
    P = json.load(open(pf)) if os.path.exists(pf) and not replan else {}
    if at is not None:
        P['at'] = at
    P.setdefault('at', auto_at(tlj['words'], dur))
    T = min(max(float(P['at']), 0.8), dur - 1.5)
    if 'portal' not in P or at is not None:
        a, s = alpha_at(f'{A}/cutout.webm', T, W, H)
        P['portal'] = open_spot(a, s, W, H)
    P['prompt'], P['seed'] = prompt or P.get('prompt'), seed
    json.dump(P, open(pf, 'w'), indent=1)
    HX, HY = P['portal']

    if bg:
        shutil.copy(bg, f'{A}/world.png')
    else:
        generate(P['prompt'], seed, W, H, f'{A}/world.png', r['build'])
    (mr, mg, mb), (rr, rg, rb) = palette(f'{A}/world.png')
    log(f'reveal at {T:.2f}s, portal at {HX},{HY}, world colour {mr},{mg},{mb}')
    snd = SFX.write_all(A)

    R_MAX = round(math.hypot(max(HX, W - HX), max(HY, H - HY)) + 80)
    P0, P1 = T + 0.12, T + 1.25            # portal opening (fast, eased in)
    js, sounds = [], []
    COOL = 'saturate(0.7) contrast(1.12) brightness(0.88)'
    WARM = 'saturate(1.0) contrast(1.08) brightness(0.96)'
    js += [f'tl.set("#cam, #cut", {{filter:"{COOL}"}}, 0);',
           f'tl.to("#cut", {{filter:"{WARM}", duration:1.2, ease:"none"}}, {T + 0.3:.3f});',
           'tl.set("#tint", {backgroundColor:"rgba(0,80,120,0.30)"}, 0);',
           f'tl.to("#tint", {{backgroundColor:"rgba({mr},{mg},{mb},0.26)", duration:1.2, ease:"none"}}, {T + 0.3:.3f});']
    # camera: creeping push, a jolt on impact, then a slow drift in the new world
    js += ['tl.set("#world", {transformOrigin:"50% 40%", scale:1, x:0, y:0}, 0);',
           f'tl.to("#world", {{scale:1.05, duration:{T:.3f}, ease:"none"}}, 0);',
           f'tl.to("#world", {{x:"+={W * 0.01:.0f}", y:"-={W * 0.008:.0f}", duration:0.04, yoyo:true, repeat:9, ease:"none"}}, {T:.3f});',
           f'tl.to("#world", {{scale:1.0, duration:{P1 - T:.3f}, ease:"power2.out"}}, {T:.3f});',
           f'tl.to("#world", {{scale:1.06, duration:{max(dur - P1, 0.1):.3f}, ease:"none"}}, {P1:.3f});']
    # charge-up orb -> portal
    js += [f'tl.set("#orb", {{scale:0, opacity:0}}, 0);',
           f'tl.to("#orb", {{scale:0.6, opacity:1, duration:0.7, ease:"power2.in"}}, {T - 0.75:.3f});',
           f'tl.to("#orb", {{scale:1.5, duration:0.12, ease:"power3.out"}}, {T:.3f});',
           f'tl.to("#orb", {{scale:1.15, duration:0.22, yoyo:true, repeat:3, ease:"sine.inOut"}}, {T + 0.12:.3f});',
           f'tl.to("#orb", {{opacity:0, duration:0.3}}, {P1 - 0.3:.3f});',
           f'tl.set("#wwrap", {{clipPath:"circle(0px at {HX}px {HY}px)"}}, 0);',
           f'tl.to("#wwrap", {{clipPath:"circle({W * 0.09:.0f}px at {HX}px {HY}px)", duration:0.12, ease:"back.out(3)"}}, {T:.3f});',
           f'tl.to("#wwrap", {{clipPath:"circle({R_MAX}px at {HX}px {HY}px)", duration:{P1 - P0:.3f}, ease:"power2.in"}}, {P0:.3f});',
           f'tl.fromTo("#bgimg", {{scale:1.25}}, {{scale:1.04, duration:{dur - T:.3f}, ease:"power1.out"}}, {T:.3f});',
           f'tl.set("#ring", {{attr:{{r:0}}}}, 0);',
           f'tl.to("#ring", {{attr:{{r:{W * 0.09:.0f}}}, duration:0.12, ease:"back.out(3)"}}, {T:.3f});',
           f'tl.to("#ring", {{attr:{{r:{R_MAX}}}, duration:{P1 - P0:.3f}, ease:"power2.in"}}, {P0:.3f});',
           f'tl.to("#ringg", {{opacity:0, duration:0.25}}, {P1 - 0.25:.3f});',
           f'tl.set("#flash", {{opacity:0}}, 0);', f'tl.to("#flash", {{opacity:0.9, duration:0.04}}, {T:.3f});',
           f'tl.to("#flash", {{opacity:0, duration:0.4}}, {T + 0.04:.3f});',
           f'tl.set("#rim", {{opacity:0}}, 0);', f'tl.to("#rim", {{opacity:0.75, duration:1.0}}, {T + 0.4:.3f});']
    sp = []
    for i in range(48):
        a = i / 48 * 2 * math.pi + nz(i, 1) * 0.3; d = W * (0.22 + 0.5 * abs(nz(i, 2))); rad = W * (0.004 + 0.005 * abs(nz(i, 3)))
        col = '#FFF4CC' if i % 3 else f'rgb({rr},{rg},{rb})'
        sp.append(f'<circle id="sp{i}" cx="{HX}" cy="{HY}" r="{rad:.1f}" fill="{col}"/>')
        js.append(f'tl.fromTo("#sp{i}", {{x:0, y:0, opacity:1}}, {{x:{math.cos(a) * d:.0f}, y:{math.sin(a) * d + W * 0.12:.0f}, opacity:0, '
                  f'duration:{1.0 + 1.3 * abs(nz(i, 4)):.2f}, ease:"power2.out"}}, {T + 0.02 * (i % 5):.2f});')
    motes = []
    for i in range(36):
        x, y = W * (0.03 + 0.94 * abs(nz(i, 5))), H * (0.05 + 0.9 * abs(nz(i, 6)))
        sz = W * (0.006 + 0.012 * abs(nz(i, 7)))
        motes.append(f'<div id="mo{i}" class="mote" style="left:{x:.0f}px;top:{y:.0f}px;width:{sz:.0f}px;height:{sz:.0f}px"></div>')
        js.append(f'tl.fromTo("#mo{i}", {{y:0, x:0, opacity:0}}, {{y:{-H * (0.08 + 0.1 * abs(nz(i, 8))):.0f}, x:{W * 0.04 * nz(i, 9):.0f}, '
                  f'opacity:{0.5 + 0.5 * abs(nz(i, 10)):.2f}, duration:{dur - T:.2f}, ease:"sine.inOut"}}, {T:.3f});')
    # cinematic bars + title-less letterbox
    bar = round(H * (0.055 if H > W else 0.11))
    js += ['tl.set("#bar1, #bar2", {height:0}, 0);', f'tl.to("#bar1, #bar2", {{height:{bar}, duration:0.6, ease:"power3.out"}}, {T + 0.1:.3f});']
    S = lambda t, f, d, v: sounds.append((max(round(t, 3), 0), f, d, v))
    S(T - 1.5, snd['riser'], 1.6, 0.45); S(T - 0.8, snd['shimmer'], 2.0, 0.35); S(T, snd['boom'], 2.6, 0.7)
    S(T + 0.05, snd['whoosh'], 0.5, 0.5); S(P1 - 0.1, snd['shimmer'], 2.0, 0.3)

    cap_html, cap_js = '', []
    if captions:
        gs = [[dict(w=w['w'], t0=w['t0'], t1=w['t1']) for w in g] for g in groups(tlj['words'])]
        cap_html, cap_js = caption_markup(gs, dur, '#FFD27A', 30)
    js += cap_js
    css = f'''      #world {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; overflow:hidden; }}
      #wwrap {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; overflow:hidden; }}
      #bgimg {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; object-fit:cover; transform-origin:{HX}px {HY}px; }}
      .mote {{ position:absolute; border-radius:50%; background:radial-gradient(circle, rgba(255,250,230,.95) 0 20%, rgba({rr},{rg},{rb},.5) 45%, rgba(0,0,0,0) 70%); mix-blend-mode:screen; }}
      #rim {{ filter:brightness(0) invert(1) sepia(1) saturate(4) blur({W * 0.012:.0f}px) drop-shadow(0 0 {W * 0.03:.0f}px rgb({rr},{rg},{rb})); transform:scale(1.012); transform-origin:50% 60%; }}
      #tint {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; mix-blend-mode:soft-light; }}
      #orb {{ position:absolute; left:{HX - W * 0.15:.0f}px; top:{HY - W * 0.15:.0f}px; width:{W * 0.3:.0f}px; height:{W * 0.3:.0f}px; border-radius:50%;
              background:radial-gradient(circle, #fff 0 9%, rgba(255,240,200,.95) 20%, rgba({rr},{rg},{rb},.6) 42%, rgba(0,0,0,0) 70%); mix-blend-mode:screen; }}
      #vig {{ background:radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 55%, rgba(0,0,0,.5) 100%); }}
      #bar1, #bar2 {{ position:absolute; left:0; width:{W}px; background:#000; }} #bar1 {{ top:0; }} #bar2 {{ bottom:0; }}
{caption_css(W, H, 0.68 if H > W else 0.76) if captions else ''}'''
    FULL = f'position:absolute;left:0;top:0;width:{W}px;height:{H}px'
    body = f'''      <div id="world" data-layout-allow-overflow data-layout-allow-overlap>
        <video id="cam" class="clip full" src="assets/cam.mp4" data-start="0" data-media-start="0" data-duration="{dur:.3f}" data-track-index="1" data-has-audio="true"></video>
        <div id="wwrap"><img id="bgimg" src="assets/world.png"/>{''.join(motes)}</div>
        <svg id="ringg" class="clip" data-start="{T:.3f}" data-duration="{P1 - T:.3f}" data-track-index="5" width="{W}" height="{H}" style="{FULL};overflow:visible">
          <defs><filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{W * 0.01:.0f}"/></filter></defs>
          <circle id="ring" cx="{HX}" cy="{HY}" r="0" fill="none" stroke="rgb({rr},{rg},{rb})" stroke-width="{W * 0.03:.0f}" filter="url(#gl)"/>
          {''.join(sp)}
        </svg>
        <div id="orb" class="clip" data-start="{T - 0.8:.3f}" data-duration="{P1 - T + 0.8:.3f}" data-track-index="6"></div>
        <video id="rim" class="clip full" src="assets/cutout.webm" data-start="{T + 0.3:.3f}" data-media-start="{T + 0.3:.3f}" data-duration="{dur - T - 0.3:.3f}" data-track-index="7" muted data-layout-allow-occlusion></video>
        <video id="cut" class="clip full" src="assets/cutout.webm" data-start="0" data-media-start="0" data-duration="{dur:.3f}" data-track-index="8" muted data-layout-allow-occlusion></video>
        <div id="tint" class="clip" data-start="0" data-duration="{dur:.3f}" data-track-index="9"></div>
      </div>
      <div id="flash" class="clip" data-start="{T:.3f}" data-duration="0.5" data-track-index="12" style="{FULL};background:#fff"></div>
      <div id="vig" class="clip full" data-start="0" data-duration="{dur:.3f}" data-track-index="13"></div>
      <div id="bar1" class="clip" data-start="0" data-duration="{dur:.3f}" data-track-index="14"></div>
      <div id="bar2" class="clip" data-start="0" data-duration="{dur:.3f}" data-track-index="15"></div>
      {cap_html}
      {project.audio_tags(sounds, dur)}'''
    project.write(work, project.page(W, H, dur, css, body, js), 'reelfx-worldswap')
    return [round(t, 2) for t in (T - 0.4, T + 0.08, T + 0.5, P1 + 0.3, min(dur - 0.3, P1 + 3)) if 0 < t < dur]
