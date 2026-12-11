"""RAIL hook: a train of moments from the video rushes up a rail, brakes, and the live clip in the middle zooms forward
to become the edit. Used in the first ~1.5 s of a look (Glass: mini glass panes on light rails).

rail_hook(...) -> (html, js, sounds); the caller hides its own main video until `end` and lands the hero clip on `target`."""
import subprocess


def stills(cam, times, out_dir, w):
    paths = []
    for j, t in enumerate(times):
        p = f'{out_dir}/r{j}.jpg'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(t, 0):.3f}', '-i', cam, '-frames:v', '1', '-vf', f'scale={int(w)}:-2', '-q:v', '3', p], check=True)
        paths.append(p)
    return paths


def rail_hook(A, W, H, k, dur, target, radius, accent, glow, sounds, cue, style='glass'):
    """target = dict(x, y, w, h) where the hero clip must land (the look's screen). Returns (html list, js list, sounds list, end time)."""
    import os
    os.makedirs(f'{A}/rail', exist_ok=True)
    N, hero = 7, 3
    tw, th = target['w'] * 0.5, target['h'] * 0.5
    gap = th * 0.11
    step = th + gap
    # moments from across the clip for the other carriages
    others = [dur * f for f in (0.18, 0.3, 0.42, 0.55, 0.68, 0.82)]
    paths = stills(f'{A}/cam.mp4', others, f'{A}/rail', tw * 2)
    rest_cy = H * 0.46                                     # where the hero carriage stops
    top0 = rest_cy - (hero * step + th / 2)
    s = target['w'] / tw
    tcx, tcy = target['x'] + target['w'] / 2, target['y'] + target['h'] / 2
    run, brake, end = 1.0, 0.95, 1.55
    r_tile = radius / s
    edge = (f'box-shadow:inset 0 {max(1, round(2 * k))}px 0 rgba(255,255,255,.75), inset 0 0 0 {max(1, round(1.5 * k))}px rgba(255,255,255,.35), '
            f'0 {round(18 * k)}px {round(40 * k)}px rgba(0,0,0,.55), 0 0 {round(26 * k)}px {glow}')
    tiles, j_img = [], 0
    for j in range(N):
        y = j * step
        if j == hero:
            media = (f'<video id="railhero" class="clip" src="assets/cam.mp4" data-start="0" data-media-start="0" data-duration="{end + 0.05:.3f}" '
                     f'data-track-index="47" muted style="position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;object-position:50% 30%"></video>')
        else:
            media = f'<img src="assets/rail/r{j_img}.jpg" style="position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;object-position:50% 30%">'
            j_img += 1
        tiles.append(f'<div class="rtile{" hero" if j == hero else ""}" style="position:absolute;left:0;top:{y:.0f}px;width:{tw:.0f}px;height:{th:.0f}px;'
                     f'border-radius:{r_tile:.0f}px;overflow:hidden;{edge}">{media}'
                     f'<div style="position:absolute;inset:0;background:linear-gradient(128deg, rgba(255,255,255,.18), rgba(255,255,255,0) 38%)"></div></div>')
    rx = W / 2 - tw / 2
    rail_w = max(3, round(4 * k))
    rails = ''.join(f'<div class="rline" style="position:absolute;left:{x:.0f}px;top:-10%;width:{rail_w}px;height:120%;border-radius:9px;'
                    f'background:linear-gradient(180deg, rgba(255,255,255,0), {accent} 20%, #fff 50%, {accent} 80%, rgba(255,255,255,0));box-shadow:0 0 {round(18 * k)}px {glow}"></div>'
                    for x in (rx - 26 * k - rail_w, rx + tw + 26 * k))
    sleepers = ''.join(f'<div style="position:absolute;left:{rx - 40 * k:.0f}px;top:{y:.0f}px;width:{tw + 80 * k:.0f}px;height:{max(2, round(3 * k))}px;'
                       f'background:rgba(255,255,255,.12)"></div>' for y in range(-int(H * 0.1), int(H * 1.1), int(90 * k)))
    html = [f'      <div id="railwrap" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;perspective:{round(1600 * k)}px;'
            f'perspective-origin:{W / 2:.0f}px {rest_cy:.0f}px">'
            f'<div id="railtilt" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;transform-origin:{W / 2:.0f}px {rest_cy:.0f}px">'
            f'<div id="railtrack" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px">{rails}{sleepers}</div>'
            f'<div id="railblur" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px">'
            f'<div id="railtrain" style="position:absolute;left:{rx:.0f}px;top:{top0:.0f}px;width:{tw:.0f}px;height:{N * step:.0f}px;'
            f'transform-origin:{tw / 2:.0f}px {hero * step + th / 2:.0f}px">{"".join(tiles)}</div></div></div></div>']
    D = (N + 1) * step + H * 0.4
    js = [f'tl.fromTo("#railtilt", {{rotationX:24, rotationZ:-10, scale:0.92}}, {{rotationX:24, rotationZ:-10, scale:0.92, duration:0.01}}, 0);',
          f'tl.fromTo("#railtrain", {{y:{D:.0f}}}, {{y:0, duration:{run:.2f}, ease:"expo.out"}}, 0);',
          f'tl.fromTo("#railblur", {{filter:"blur({round(16 * k)}px)"}}, {{filter:"blur(0px)", duration:{run * 0.8:.2f}, ease:"power3.out"}}, 0);',
          f'tl.fromTo("#railtrack .rline", {{opacity:0}}, {{opacity:1, duration:0.2}}, 0);',
          # brake: a small overshoot settle, then the hero carriage zooms forward into place
          f'tl.to("#railtrain", {{y:{-8 * k:.0f}, duration:0.08, yoyo:true, repeat:1, ease:"power1.inOut"}}, {run - 0.12:.2f});',
          f'tl.to("#railtilt", {{rotationX:0, rotationZ:0, scale:1, duration:{end - brake:.2f}, ease:"power3.inOut"}}, {brake:.2f});',
          f'tl.to("#railtrain", {{x:{tcx - W / 2:.0f}, y:{tcy - rest_cy:.0f}, scale:{s:.3f}, duration:{end - brake:.2f}, ease:"power3.inOut"}}, {brake:.2f});',
          f'tl.to("#railtrain .rtile:not(.hero)", {{opacity:0, duration:0.3, ease:"power1.in"}}, {brake + 0.05:.2f});',
          f'tl.to("#railtrack", {{opacity:0, duration:0.3}}, {brake:.2f});',
          f'tl.to("#railtrain .hero", {{boxShadow:"0 0 0 0 rgba(0,0,0,0)", duration:{end - brake:.2f}}}, {brake:.2f});',
          f'tl.set("#railwrap", {{opacity:0, display:"none"}}, {end + 0.02:.3f});']
    snd = []
    for name, t, ln, v in (('slide', 0.0, 1.0, 0.45), ('chip', run - 0.1, 0.5, 0.4), ('slide', brake, 1.0, 0.3)):
        c = cue(name, int(t * 10), ln, v)
        if c:
            snd.append((t, *c))
    return html, js, snd, end
