"""GLASS look: premium frosted-glass editing (tech, AI, business, podcasts).

The kit (all drawn in code):
  backdrop   the clip itself, enlarged and heavily blurred, with soft colour light orbs drifting over it
  pane       the clip inside a floating rounded glass pane (rim light, reflection, a light sweep on entry)
  slab       the speaker cut out in front of a big frosted glass slab (the blurred room shows through it)
  full       the clip full frame
  shatter    the outgoing frame cracks from an impact point and breaks into glass shards that fly apart
  slide      the next scene glides up out of a blur
  words      hero words as glass letters (clear body, white rim, sheen) behind the head in slab scenes,
             or on a frosted glass card above the pane
  pills      captions in a frosted glass pill, words brightening as they are spoken
  chips      small glass chapter chips ("01")
  stats      numbers that are said become a glass card that counts up
  icons      floating glass app-style tiles with the thing being talked about (money, AI, idea, zombie...)
  sounds     glass break, swooshes, soft clicks, split-flap, coins (from your asset library)

Plan (editable, OUTPUT seconds): <work>/build/plan_glass.json
  palette  aurora | clear | gold
  beats    [{t0, t1, scene: pane|slab|full, in: cut|slide|shatter}]
  words    [{text, t0, t1, place: behind|top}]
  chips    [{text, t0, t1}]
  stats    [{text, label, t0, t1, side}]
  icons    [{emoji, t0, t1, side}]
  captions true/false"""
import html, json, math, os, random, re, subprocess
from .. import project, sfx as SFX
from ..util import log
from .common import clean, groups
from . import papercut

PALETTES = {
    'aurora': dict(orbs=['#7c5cff', '#ff5ec8', '#3df0c6'], accent='#d2c2ff', glow='rgba(170,140,255,.85)'),
    'clear': dict(orbs=['#5cc8ff', '#8f9bff', '#d8f3ff'], accent='#a8e8ff', glow='rgba(120,210,255,.85)'),
    'gold': dict(orbs=['#ffb347', '#ff7a59', '#ffe29a'], accent='#ffd68a', glow='rgba(255,200,110,.85)'),
}
ICONS = {   # emoji -> words that bring the tile in
    '💰': {'money', 'cash', 'dollars', 'dollar', 'million', 'millions', 'billion', 'billions', 'rich', 'paid', 'salary', 'price', 'expensive'},
    '🤖': {'ai', 'robot', 'robots', 'chatgpt', 'gpt', 'claude', 'automation'},
    '💡': {'idea', 'ideas', 'creative', 'creativity', 'innovation', 'invent'},
    '🧠': {'brain', 'mind', 'minds', 'smart', 'intelligence', 'genius', 'iq'},
    '🧟': {'zombie', 'zombies', 'undead'},
    '🔥': {'fire', 'viral', 'insane', 'crazy', 'hot'},
    '🚀': {'rocket', 'launch', 'startup', 'startups', 'scale', 'growth'},
    '📈': {'chart', 'stock', 'stocks', 'market', 'invest', 'investing', 'revenue', 'profit'},
    '📱': {'phone', 'iphone', 'app', 'apps', 'instagram', 'tiktok'},
    '🎥': {'video', 'videos', 'camera', 'film', 'movie', 'movies', 'youtube', 'cgi', 'scripted', 'unscripted'},
    '⏰': {'time', 'hours', 'deadline', 'late', 'clock'},
    '🌍': {'world', 'earth', 'planet', 'global', 'country', 'countries'},
    '🎮': {'game', 'games', 'gaming', 'simulation'},
    '🏆': {'win', 'winner', 'champion', 'trophy'},
    '💀': {'kill', 'kills', 'killed', 'dead', 'death', 'die'},
    '😱': {'scary', 'scared', 'scare', 'terrifying', 'horror', 'haunt'},
    '🏙️': {'city', 'town', 'village', 'buildings'},
    '❤️': {'love', 'heart'},
}
SOUNDS = {
    'shatter': ['glass break', 'glass', 'break'],
    'slide': ['swoosh'],
    'chip': ['soft click', 'click'],
    'icon': ['pop soft', 'soft click', 'pop'],
    'stat': ['split flap', 'flap'],
    'coin': ['coin drop', 'coin'],
}
UNITS = {'million', 'millions', 'billion', 'billions', 'thousand', 'percent', '%', 'k', 'm', 'x', 'times', 'dollars', 'bucks', 'years', 'days', 'hours'}


def layout(W, H):
    port = H > W
    pane = dict(x=W * 0.07, y=H * 0.1, w=W * 0.86, h=H * 0.56) if port else dict(x=W * 0.2, y=H * 0.08, w=W * 0.6, h=H * 0.74)
    slab = dict(x=W * 0.06, y=H * 0.15, w=W * 0.88, h=H * 0.5) if port else dict(x=W * 0.18, y=H * 0.1, w=W * 0.64, h=H * 0.7)
    return dict(port=port, k=W / 1080 if port else H / 1080, pane=pane, slab=slab, cap_y=H * (0.74 if port else 0.87))


# ---------------------------------------------------------------- planner: the Paper Cut editor brain, mapped to glass pieces

def plan(tl, dur, trk, W, H, palette='aurora', words=None, rolls=()):
    P = papercut.plan(tl, dur, trk, W, H, 'kraft', words, rolls)
    scene = {'card': 'pane', 'sticker': 'slab', 'full': 'full'}
    trans = {'scissors': 'shatter', 'stack': 'slide', 'cut': 'cut'}
    beats = [dict(t0=b['t0'], t1=b['t1'], scene=scene[b['scene']], **{'in': trans.get(b.get('in'), 'cut')}) for b in P['beats']]
    chips = [dict(text=l['text'].replace('No. ', ''), t0=l['t0'], t1=l['t1']) for l in P['labels']]
    ws = tl['words']
    head_x = lambda t: (min(trk, key=lambda r: abs(r[0] - t))[1] / W) if trk else 0.5
    # numbers that are said -> stat cards
    stats, last = [], -9.0
    for k, w in enumerate(ws):
        c = clean(w['w'])
        if not re.search(r'\d', c) or w['t0'] - last < 4 or w['t0'] > dur - 1.2:
            continue
        nxt = clean(ws[k + 1]['w']).lower() if k + 1 < len(ws) else ''
        unit = nxt if nxt in UNITS else ''
        label = ' '.join(clean(x['w']).lower() for x in ws[k + 1 + (1 if unit else 0):k + 4 + (1 if unit else 0)] if clean(x['w']))[:24]
        stats.append(dict(text=c + ({'million': 'M', 'millions': 'M', 'billion': 'B', 'billions': 'B', 'thousand': 'K', 'percent': '%'}.get(unit, ' ' + unit if unit else '')),
                          label=label, t0=round(w['t0'] - 0.05, 3), t1=round(min(w['t0'] + 2.6, dur - 0.05), 3), side='L' if head_x(w['t0']) > 0.5 else 'R'))
        last = w['t0']
    # the things being talked about -> floating glass icon tiles (not on top of a stat card or a hero word)
    busy = [(s['t0'] - 0.5, s['t1']) for s in stats] + [(x['t0'] - 0.3, x['t1']) for x in P['words'] if x['place'] == 'top']
    icons, last = [], -9.0
    for w in ws:
        lc = clean(w['w']).lower()
        em = next((e for e, keys in ICONS.items() if lc in keys), None)
        if not em or w['t0'] - last < 3.2 or w['t0'] > dur - 1.0 or any(a <= w['t0'] <= z for a, z in busy):
            continue
        icons.append(dict(emoji=em, t0=round(max(w['t0'] - 0.1, 0), 3), t1=round(min(w['t0'] + 2.2, dur - 0.05), 3),
                          side='L' if head_x(w['t0']) > 0.5 else 'R'))
        last = w['t0']
    return dict(palette=palette, captions=True, beats=beats, words=P['words'], chips=chips, stats=stats, icons=icons)


# ---------------------------------------------------------------- builder

def blurred(src, out, W, H):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', f'scale={int(W * 1.12)}:{int(H * 1.12)},crop={W}:{H},boxblur=38:3,'
                    'eq=brightness=-0.18:saturation=1.3', '-q:v', '3', out], check=True)


def build(r, replan=False, captions=True, words=None, palette=None):
    from .fx3d import track
    W, H, dur, work, A, b = r['W'], r['H'], r['dur'], r['work'], r['assets'], r['build']
    tl = json.load(open(f'{b}/timeline.json'))
    trk_f = f'{b}/track.json'
    if not os.path.exists(trk_f) or os.path.getmtime(trk_f) < os.path.getmtime(f'{A}/cutout.webm') or len(json.load(open(trk_f))[0]) < 5:
        json.dump(track(f'{A}/cutout.webm', W, H, dur), open(trk_f, 'w'))
    trk = json.load(open(trk_f))
    rf = f'{b}/broll.json'
    if not os.path.exists(rf) or os.path.getmtime(rf) < os.path.getmtime(f'{A}/cutout.webm'):
        json.dump(papercut.rolls_from(f'{A}/cutout.webm', W, H, dur), open(rf, 'w'))
    rolls = json.load(open(rf))
    pf = f'{b}/plan_glass.json'
    if replan or words or palette or not os.path.exists(pf):
        json.dump(plan(tl, dur, trk, W, H, palette or 'aurora', words, rolls), open(pf, 'w'), indent=1, ensure_ascii=False)
    P = json.load(open(pf))
    pal = PALETTES.get(P.get('palette'), PALETTES['aurora'])
    L = layout(W, H); k = L['k']; Pn, Sb = L['pane'], L['slab']
    snd = papercut.library_sounds(A, SFX.write_all(A), SOUNDS, 'glass')
    cue = lambda name, i, length, vol: papercut.cue(snd, name, i, length, vol) if name in snd else None
    os.makedirs(f'{A}/gl', exist_ok=True)
    beats = sorted(P['beats'], key=lambda x: x['t0'])
    scene_at = lambda t: next((bt['scene'] for bt in beats if bt['t0'] <= t < bt['t1']), beats[-1]['scene'])
    head = lambda t: min(trk, key=lambda row: abs(row[0] - t))
    rad = round(46 * k)
    glass_bg = 'linear-gradient(160deg, rgba(255,255,255,.26), rgba(255,255,255,.07) 55%, rgba(255,255,255,.14))'
    css = f'''      @font-face {{ font-family:"Unbounded"; src:url("assets/fonts/Unbounded.ttf"); font-weight:200 900; }}
      .layer {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; }}
      #bgv {{ position:absolute; left:-6%; top:-6%; width:112%; height:112%; object-fit:cover; filter:blur({round(40 * k)}px) brightness(.62) saturate(1.35); }}
      .orb {{ position:absolute; border-radius:50%; mix-blend-mode:screen; opacity:.55; filter:blur({round(60 * k)}px); }}
      #panebox {{ position:absolute; left:{Pn["x"]:.0f}px; top:{Pn["y"]:.0f}px; width:{Pn["w"]:.0f}px; height:{Pn["h"]:.0f}px; border-radius:{rad}px; overflow:hidden;
                  box-shadow:0 {round(34 * k)}px {round(90 * k)}px rgba(0,0,0,.5); }}
      #panebox video, .pimg {{ position:absolute; left:0; top:0; width:100%; height:100%; object-fit:cover; object-position:50% 30%; }}
      .rim {{ position:absolute; inset:0; border-radius:inherit; pointer-events:none;
              box-shadow:inset 0 0 0 {max(2, round(2.5 * k))}px rgba(255,255,255,.42), inset 0 {max(2, round(3 * k))}px 0 rgba(255,255,255,.55), inset 0 -{round(40 * k)}px {round(60 * k)}px rgba(0,0,0,.18);
              background:linear-gradient(135deg, rgba(255,255,255,.22) 0%, rgba(255,255,255,0) 36%, rgba(255,255,255,0) 72%, rgba(255,255,255,.10) 100%); }}
      .sweep {{ position:absolute; top:-20%; height:140%; width:28%; left:0; transform:skewX(-18deg); opacity:0; pointer-events:none;
                background:linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.38), rgba(255,255,255,0)); }}
      .slab {{ position:absolute; left:{Sb["x"]:.0f}px; top:{Sb["y"]:.0f}px; width:{Sb["w"]:.0f}px; height:{Sb["h"]:.0f}px; border-radius:{round(56 * k)}px; overflow:hidden;
               background:linear-gradient(160deg, rgba(255,255,255,.42), rgba(255,255,255,.12) 50%, rgba(255,255,255,.24));
               backdrop-filter:blur({round(26 * k)}px) saturate(1.6) brightness(1.15); -webkit-backdrop-filter:blur({round(26 * k)}px) saturate(1.6) brightness(1.15);
               box-shadow:0 {round(30 * k)}px {round(80 * k)}px rgba(0,0,0,.4), inset 0 0 0 {max(2, round(3 * k))}px rgba(255,255,255,.6), inset 0 {max(2, round(4 * k))}px 0 rgba(255,255,255,.8); }}
      .frost {{ background:rgba(22,20,34,.30); backdrop-filter:blur({round(18 * k)}px) saturate(1.6); -webkit-backdrop-filter:blur({round(18 * k)}px) saturate(1.6);
                box-shadow:inset 0 0 0 {max(1, round(1.5 * k))}px rgba(255,255,255,.38), inset 0 {max(1, round(2 * k))}px 0 rgba(255,255,255,.45), 0 {round(14 * k)}px {round(40 * k)}px rgba(0,0,0,.3); }}
      .gword {{ position:absolute; left:0; width:{W}px; text-align:center; white-space:nowrap; font-family:"Unbounded", sans-serif; font-weight:800; line-height:1; letter-spacing:-0.02em;
                filter:drop-shadow(0 {round(12 * k)}px {round(22 * k)}px rgba(0,0,0,.35)); }}
      .gword .c {{ display:inline-block; color:transparent; -webkit-text-stroke:{max(2, round(3 * k))}px rgba(255,255,255,.88);
                   background:linear-gradient(170deg, rgba(255,255,255,.85) 0%, rgba(255,255,255,.22) 42%, rgba(255,255,255,.06) 55%, rgba(255,255,255,.42) 100%);
                   background-size:100% 200%; -webkit-background-clip:text; background-clip:text; }}
      .gcard {{ position:absolute; left:0; width:{W}px; text-align:center; }}
      .gcard .in {{ display:inline-block; padding:{round(18 * k)}px {round(40 * k)}px; border-radius:{round(34 * k)}px; color:#fff; font-family:"Unbounded", sans-serif; font-weight:700;
                    letter-spacing:0.01em; text-shadow:0 2px 14px rgba(0,0,0,.35); }}
      .pill {{ position:absolute; left:0; width:{W}px; text-align:center; top:{L["cap_y"]:.0f}px; }}
      .pill .in {{ display:inline-block; max-width:{round(W * 0.88)}px; padding:{round(14 * k)}px {round(34 * k)}px; border-radius:{round(30 * k)}px;
                   font-family:"Montserrat", sans-serif; font-weight:700; font-size:{round((50 if L["port"] else 42) * k)}px; line-height:1.15; color:#fff; }}
      .pill .w {{ opacity:.5; }}
      .chip {{ position:absolute; left:{round(W * 0.06)}px; top:{round(H * 0.035)}px; padding:{round(10 * k)}px {round(24 * k)}px {round(10 * k)}px {round(20 * k)}px; border-radius:99px;
               font-family:"Unbounded", sans-serif; font-weight:600; font-size:{round(26 * k)}px; color:#fff; letter-spacing:0.08em; }}
      .chip i {{ display:inline-block; width:{round(14 * k)}px; height:{round(14 * k)}px; border-radius:50%; background:{pal["accent"]}; box-shadow:0 0 {round(14 * k)}px {pal["glow"]};
                 margin-right:{round(12 * k)}px; vertical-align:middle; }}
      .stat {{ position:absolute; width:{round(W * (0.4 if L["port"] else 0.24))}px; padding:{round(26 * k)}px {round(28 * k)}px; border-radius:{round(34 * k)}px; color:#fff; }}
      .stat .n {{ font-family:"Unbounded", sans-serif; font-weight:800; font-size:{round(84 * k)}px; line-height:1; letter-spacing:-0.03em;
                  background:linear-gradient(180deg, #fff, {pal["accent"]}); -webkit-background-clip:text; background-clip:text; color:transparent; }}
      .stat .l {{ font-family:"Montserrat", sans-serif; font-weight:600; font-size:{round(28 * k)}px; opacity:.85; margin-top:{round(10 * k)}px; }}
      .icon {{ position:absolute; width:{round(W * (0.19 if L["port"] else 0.11))}px; height:{round(W * (0.19 if L["port"] else 0.11))}px; border-radius:{round(46 * k)}px;
               display:flex; align-items:center; justify-content:center; font-size:{round(W * (0.11 if L["port"] else 0.065))}px; }}
      .shard {{ position:absolute; left:0; top:0; width:{W}px; height:{H}px; }}
      .shard .in {{ position:absolute; inset:0; }}'''

    def scene_still(sc, i, T):
        """The outgoing scene as images, laid out exactly like the live one (for the shatter)."""
        papercut.still(f'{A}/cam.mp4', T - 0.04, f'{A}/gl/cam{i}.jpg')
        if sc == 'full':
            return f'<img src="assets/gl/cam{i}.jpg" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px">'
        blurred(f'{A}/gl/cam{i}.jpg', f'{A}/gl/bg{i}.jpg', W, H)
        bg = f'<img src="assets/gl/bg{i}.jpg" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px">'
        if sc == 'pane':
            return bg + (f'<div style="position:absolute;left:{Pn["x"]:.0f}px;top:{Pn["y"]:.0f}px;width:{Pn["w"]:.0f}px;height:{Pn["h"]:.0f}px;border-radius:{rad}px;overflow:hidden">'
                         f'<img class="pimg" src="assets/gl/cam{i}.jpg"><div class="rim"></div></div>')
        papercut.still(f'{A}/cutout.webm', T - 0.04, f'{A}/gl/cut{i}.png', alpha=True)
        return bg + f'<div class="slab" style="backdrop-filter:none;-webkit-backdrop-filter:none"><div class="rim"></div></div>' \
                    f'<img src="assets/gl/cut{i}.png" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px">'

    body = ['      <div id="stage" class="layer" data-layout-allow-overflow data-layout-allow-overlap>',
            f'      <video id="bgv" class="clip" src="assets/cam.mp4" data-start="0" data-media-start="0" data-duration="{dur:.3f}" data-track-index="1" muted></video>']
    js, late, sounds = [], [], []
    for j, c in enumerate(pal['orbs']):                     # light orbs drifting over the blurred room
        sz = W * (0.9 - j * 0.15)
        body.append(f'      <div id="orb{j}" class="clip orb" data-start="0" data-duration="{dur:.3f}" data-track-index="{2 + j}" '
                    f'style="width:{sz:.0f}px;height:{sz:.0f}px;left:{W * (-0.25 + 0.5 * (j % 2)):.0f}px;top:{H * (0.05 + 0.3 * j):.0f}px;background:radial-gradient(circle, {c}, transparent 65%)"></div>')
        js.append(f'tl.to("#orb{j}", {{x:{W * (0.25 if j % 2 == 0 else -0.25):.0f}, y:{H * (0.08 if j else -0.06):.0f}, duration:{dur:.3f}, ease:"sine.inOut"}}, 0);')
    body.append(f'      <div id="slabbox" class="layer"><div class="slab" id="slab"><div class="rim"></div><div class="sweep" id="slabsweep"></div></div></div>')
    # glass words behind the head (between slab and cutout)
    for i, wd in enumerate(P.get('words', [])):
        place = wd.get('place', 'top')
        if place == 'behind' and (scene_at(wd['t0'] + 0.05) != 'slab' or any(a - 0.2 < wd['t0'] < z for a, z in rolls)):
            place = 'top'
        n = max(len(wd['text']), 1)
        chars = ''.join(f'<span class="c">{html.escape(ch)}</span>' if ch != ' ' else ' ' for ch in wd['text'])
        a, z = wd['t0'], wd['t1']
        if place == 'behind':
            fs = min(H * (0.13 if L['port'] else 0.2), W * 0.9 / (n * 0.86))
            top = max(head(a + 0.3)[2] - fs * 0.42, H * 0.03)
            body.append(f'      <div id="gw{i}" class="clip gword" data-start="{a:.3f}" data-duration="{z - a:.3f}" data-track-index="{5 + i % 2}" style="top:{top:.0f}px;font-size:{fs:.0f}px">{chars}</div>')
            js += [f'tl.fromTo("#gw{i} .c", {{opacity:0, y:{round(40 * k)}, filter:"blur(14px)"}}, {{opacity:1, y:0, filter:"blur(0px)", duration:0.5, ease:"power3.out", stagger:{min(0.05, 0.4 / n):.3f}}}, {a:.3f});',
                   f'tl.fromTo("#gw{i} .c", {{backgroundPosition:"0% 0%"}}, {{backgroundPosition:"0% 100%", duration:{z - a:.3f}, ease:"none"}}, {a:.3f});',
                   *([] if z >= dur - 0.05 else [f'tl.to("#gw{i}", {{opacity:0, filter:"blur(12px)", duration:0.3}}, {max(z - 0.3, a + 0.5):.3f});'])]
        else:
            fs = min((70 if L['port'] else 60) * k, W * 0.78 / (n * 0.78))
            top = max(Pn['y'] - fs * 0.9, H * 0.012) if L['port'] else H * 0.03
            late.append(f'      <div id="gw{i}" class="clip gcard" data-start="{a:.3f}" data-duration="{z - a:.3f}" data-track-index="{30 + i % 2}" style="top:{top:.0f}px">'
                        f'<div class="in frost" style="font-size:{fs:.0f}px">{html.escape(wd["text"])}</div></div>')
            js += [f'tl.fromTo("#gw{i} .in", {{opacity:0, y:{round(24 * k)}, scale:0.92, filter:"blur(10px)"}}, {{opacity:1, y:0, scale:1, filter:"blur(0px)", duration:0.42, ease:"power3.out"}}, {a:.3f});',
                   *([] if z >= dur - 0.05 else [f'tl.to("#gw{i} .in", {{opacity:0, y:-{round(16 * k)}, filter:"blur(8px)", duration:0.28}}, {max(z - 0.28, a + 0.5):.3f});'])]
        if cue('icon', i, 0.6, 0.35):
            sounds.append((a, *cue('icon', i, 0.6, 0.3)))
    body.append(f'      <div id="panewrap" class="layer"><div id="panebox"><video id="cam" class="clip" src="assets/cam.mp4" data-start="0" data-media-start="0" data-duration="{dur:.3f}" '
                f'data-track-index="8" data-has-audio="true"></video><div class="rim" id="panerim"></div><div class="sweep" id="panesweep"></div></div></div>')
    body.append(f'      <div id="cutwrap" class="layer" style="filter:drop-shadow(0 {round(24 * k)}px {round(40 * k)}px rgba(0,0,0,.35))">'
                f'<video id="cut" class="clip" src="assets/cutout.webm" data-start="0" data-media-start="0" data-duration="{dur:.3f}" data-track-index="10" muted '
                f'style="position:absolute;left:0;top:0;width:{W}px;height:{H}px" data-layout-allow-occlusion></video></div>')
    body.append('      </div>')
    pane_set = f'{{left:{Pn["x"]:.0f}, top:{Pn["y"]:.0f}, width:{Pn["w"]:.0f}, height:{Pn["h"]:.0f}, borderRadius:{rad}}}'
    full_set = f'{{left:0, top:0, width:{W}, height:{H}, borderRadius:0}}'
    for i, bt in enumerate(beats):
        a, z, sc = bt['t0'], bt['t1'], bt['scene']
        js += [f'tl.set("#panewrap", {{opacity:{0 if sc == "slab" else 1}, y:0, scale:1, filter:"blur(0px)"}}, {a:.3f});',
               f'tl.set("#panebox", {pane_set if sc == "pane" else full_set}, {a:.3f});',
               f'tl.set("#panerim", {{opacity:{1 if sc == "pane" else 0}}}, {a:.3f});',
               f'tl.set("#slabbox, #cutwrap", {{opacity:{1 if sc == "slab" else 0}, y:0, scale:1, filter:"blur(0px)"}}, {a:.3f});']
        tgt = '#slabbox, #cutwrap' if sc == 'slab' else '#panewrap'
        if bt.get('in') == 'slide' or (i == 0 and bt.get('in') != 'cut'):
            js.append(f'tl.fromTo("{tgt}", {{y:{round(H * 0.05)}, scale:0.96, opacity:0, filter:"blur(18px)"}}, {{y:0, scale:1, opacity:1, filter:"blur(0px)", duration:0.5, ease:"power3.out", immediateRender:false}}, {a:.3f});')
            if cue('slide', i, 1, 0.4):
                sounds.append((max(a - 0.08, 0), *cue('slide', i, 1.0, 0.35)))
        if sc in ('pane', 'slab'):
            sw, bw = ('#panesweep', Pn['w']) if sc == 'pane' else ('#slabsweep', Sb['w'])
            js.append(f'tl.fromTo("{sw}", {{x:{-bw * 0.4:.0f}, opacity:1}}, {{x:{bw * 1.3:.0f}, opacity:1, duration:0.95, ease:"power2.inOut", immediateRender:false}}, {a + 0.2:.3f});')
            js.append(f'tl.set("{sw}", {{opacity:0}}, {a + 1.16:.3f});')
        if bt.get('in') == 'shatter' and i > 0:
            js_s, html_s, snd_s = shatter(i, scene_still(beats[i - 1]['scene'], i, a), a, W, H, k, cue)
            js += js_s; late += html_s; sounds += snd_s
    # stat cards that count up
    for i, st in enumerate(P.get('stats', [])):
        a, z = st['t0'], st['t1']
        x = round(W * 0.06) if st.get('side', 'R') == 'L' else round(W * (0.54 if L['port'] else 0.7))
        y = round(Pn['y'] + Pn['h'] * 0.52) if L['port'] else round(H * 0.5)
        m = re.match(r'([^\d]*)([\d,.]+)(.*)', st['text'])
        late.append(f'      <div id="st{i}" class="clip stat frost" data-start="{a:.3f}" data-duration="{z - a:.3f}" data-track-index="{32 + i % 2}" style="left:{x}px;top:{y}px">'
                    f'<div class="n" id="stn{i}">{html.escape(st["text"])}</div><div class="l">{html.escape(st.get("label", ""))}</div></div>')
        js.append(f'tl.fromTo("#st{i}", {{opacity:0, y:{round(30 * k)}, scale:0.9, filter:"blur(10px)"}}, {{opacity:1, y:0, scale:1, filter:"blur(0px)", duration:0.45, ease:"back.out(1.6)"}}, {a:.3f});')
        if m:
            pre, num, post = m.group(1), m.group(2), m.group(3)
            try:
                val = float(num.replace(',', '')); dec = len(num.split('.')[1]) if '.' in num else 0
                js.append(f'(function(){{const o={{v:0}};const el=document.getElementById("stn{i}");tl.to(o,{{v:{val},duration:0.9,ease:"power2.out",'
                          f'onUpdate:()=>{{el.textContent={json.dumps(pre)}+o.v.toFixed({dec}).replace(/\\B(?=(\\d{{3}})+(?!\\d))/g,",")+{json.dumps(post)};}}}},{a + 0.1:.3f});'
                          f'tl.set(o,{{v:0}},0);}})();')
            except ValueError:
                pass
        js.append(f'tl.to("#st{i}", {{opacity:0, y:-{round(20 * k)}, filter:"blur(8px)", duration:0.3}}, {z - 0.3:.3f});')
        if cue('stat', i, 1, 0.3):
            sounds.append((a + 0.1, *cue('stat', i, 0.9, 0.3)))
    # floating glass icon tiles
    for i, ic in enumerate(P.get('icons', [])):
        a, z = ic['t0'], ic['t1']
        side = ic.get('side', 'R')
        tile = W * (0.19 if L['port'] else 0.11)
        x = round(W * 0.07) if side == 'L' else round(W * 0.93 - tile)
        y = round(Pn['y'] + Pn['h'] * (0.18 + 0.22 * (i % 2))) if L['port'] else round(H * 0.25)
        late.append(f'      <div id="ic{i}" class="clip icon frost" data-start="{a:.3f}" data-duration="{z - a:.3f}" data-track-index="{34 + i % 2}" style="left:{x}px;top:{y}px">{ic["emoji"]}</div>')
        js += [f'tl.fromTo("#ic{i}", {{opacity:0, scale:0.4, rotation:{-14 if side == "L" else 14}, filter:"blur(10px)"}}, {{opacity:1, scale:1, rotation:{-6 if side == "L" else 6}, filter:"blur(0px)", duration:0.5, ease:"back.out(2)"}}, {a:.3f});',
               f'tl.to("#ic{i}", {{y:-{round(16 * k)}, duration:{max((z - a - 0.8) / 2, 0.3):.3f}, ease:"sine.inOut", yoyo:true, repeat:1}}, {a + 0.5:.3f});',
               f'tl.to("#ic{i}", {{opacity:0, scale:0.8, filter:"blur(8px)", duration:0.3}}, {z - 0.3:.3f});']
        name = 'coin' if ic['emoji'] == '💰' and 'coin' in snd else 'icon'
        if cue(name, i, 0.8, 0.3):
            sounds.append((a, *cue(name, i, 0.8, 0.3)))
    # chapter chips
    for i, ch in enumerate(P.get('chips', [])):
        late.append(f'      <div id="ch{i}" class="clip chip frost" data-start="{ch["t0"]:.3f}" data-duration="{ch["t1"] - ch["t0"]:.3f}" data-track-index="{36 + i % 2}"><i></i>{html.escape(ch["text"])}</div>')
        js += [f'tl.fromTo("#ch{i}", {{opacity:0, x:-{round(30 * k)}, filter:"blur(8px)"}}, {{opacity:1, x:0, filter:"blur(0px)", duration:0.4, ease:"power3.out"}}, {ch["t0"]:.3f});',
               f'tl.to("#ch{i}", {{opacity:0, filter:"blur(8px)", duration:0.3}}, {ch["t1"] - 0.3:.3f});']
        if cue('chip', i, 0.5, 0.3):
            sounds.append((ch['t0'], *cue('chip', i, 0.5, 0.25)))
    # captions in a frosted glass pill
    if P.get('captions', True) and captions and tl['words']:
        gs = groups(tl['words'], max_words=4, max_chars=24)
        for g_i, g in enumerate(gs):
            t0 = g[0]['t0']
            t1 = min(g[-1]['t1'] + 0.3, gs[g_i + 1][0]['t0'] - 0.03) if g_i + 1 < len(gs) else min(g[-1]['t1'] + 0.5, dur)
            if t1 - t0 < 0.08:
                continue
            spans = ' '.join(f'<span class="w" data-t="{w["t0"]:.3f}">{html.escape(w["w"].strip())}</span>' for w in g)
            late.append(f'      <div id="cp{g_i}" class="clip pill" data-start="{max(t0 - 0.03, 0):.3f}" data-duration="{t1 - t0:.3f}" data-track-index="{40 + g_i % 2}"><div class="in frost">{spans}</div></div>')
            js.append(f'tl.fromTo("#cp{g_i} .in", {{opacity:0, y:{round(10 * k)}}}, {{opacity:1, y:0, duration:0.16, ease:"power2.out"}}, {max(t0 - 0.03, 0):.3f});')
        js.append(f'document.querySelectorAll(".pill .w").forEach((w) => tl.to(w, {{opacity:1, textShadow:"0 0 {round(18 * k)}px {pal["glow"]}", duration:0.12}}, Math.max(+w.dataset.t - 0.02, 0)));')
    body += late
    body.append('      ' + project.audio_tags(sounds, dur))
    project.write(work, project.page(W, H, dur, css, '\n'.join(body), js), 'reelfx-glass')
    n_sh = sum(1 for bt in beats if bt.get('in') == 'shatter')
    log(f'glass: palette {P.get("palette")}, {len(beats)} beats ({", ".join(bt["scene"] for bt in beats)}), {n_sh} shatters, '
        f'{len(P.get("words", []))} glass words, {len(P.get("stats", []))} stats, {len(P.get("icons", []))} icons')
    times = [0.6] + [bt['t0'] + 0.7 for bt in beats] + [bt['t0'] - 0.06 for bt in beats if bt.get('in') == 'shatter'] \
            + [bt['t0'] + 0.25 for bt in beats if bt.get('in') == 'shatter'] + [w['t0'] + 0.8 for w in P.get('words', [])] \
            + [x['t0'] + 0.9 for x in P.get('icons', []) + P.get('stats', [])] + [dur - 0.3]
    return sorted({round(min(max(t, 0.1), dur - 0.1), 2) for t in times})


def shatter(i, inner, T, W, H, k, cue):
    """Cracks spread from an impact point for 0.15 s, then the frame breaks into shards that fly apart."""
    rr = random.Random(100 + i)
    ix, iy = W * rr.uniform(0.42, 0.58), H * rr.uniform(0.36, 0.48)
    D = max(W, H)
    S, rings = 8, [0.11, 0.3, 0.62, 1.2]
    ang0 = [s * 2 * math.pi / S + rr.uniform(-0.22, 0.22) for s in range(S)]
    pts = [[(ix + math.cos(ang0[s] + rr.uniform(-0.08, 0.08)) * D * r * rr.uniform(0.86, 1.14),
             iy + math.sin(ang0[s] + rr.uniform(-0.08, 0.08)) * D * r * rr.uniform(0.86, 1.14)) for s in range(S)] for r in rings]
    polys = []
    for s in range(S):
        polys.append([(ix, iy), pts[0][s], pts[0][(s + 1) % S]])
        for q in range(len(rings) - 1):
            polys.append([pts[q][s], pts[q][(s + 1) % S], pts[q + 1][(s + 1) % S], pts[q + 1][s]])
    dur_f = 0.75
    html_s, js = [], []
    for n, poly in enumerate(polys):
        cx = sum(x for x, _ in poly) / len(poly); cy = sum(y for _, y in poly) / len(poly)
        cp = 'polygon(' + ','.join(f'{x / W * 100:.2f}% {y / H * 100:.2f}%' for x, y in poly) + ')'
        html_s.append(f'      <div id="sh{i}_{n}" class="clip shard" data-start="{T:.3f}" data-duration="{dur_f:.3f}" data-track-index="{50 + n % 6}" '
                      f'style="transform-origin:{cx:.0f}px {cy:.0f}px"><div class="in" style="clip-path:{cp}">{inner}</div></div>')
        dx, dy = cx - ix, cy - iy; d = math.hypot(dx, dy) or 1
        far = D * rr.uniform(0.25, 0.6) * (0.6 + min(d / D, 1))
        js += [f'tl.to("#sh{i}_{n}", {{x:{dx / d * far:.0f}, duration:{dur_f:.2f}, ease:"power2.out"}}, {T:.3f});',
               f'tl.to("#sh{i}_{n}", {{y:{dy / d * far + D * 0.25:.0f}, duration:{dur_f:.2f}, ease:"power2.in"}}, {T:.3f});',
               f'tl.to("#sh{i}_{n}", {{rotation:{rr.uniform(25, 110) * rr.choice((-1, 1)):.0f}, scale:{rr.uniform(0.85, 1.12):.2f}, duration:{dur_f:.2f}, ease:"power1.in"}}, {T:.3f});',
               f'tl.to("#sh{i}_{n}", {{opacity:0, duration:0.25}}, {T + dur_f - 0.27:.3f});']
    # the cracks, drawn just before the break (over the live scene)
    def jag(a, b, n=5, amp=0.06):                       # a crack is never straight: split it and kick each point sideways
        (x0, y0), (x1, y1) = a, b
        L_ = math.hypot(x1 - x0, y1 - y0) or 1; nx, ny = -(y1 - y0) / L_, (x1 - x0) / L_
        out = []
        for m in range(1, n + 1):
            t = m / n; off = rr.uniform(-amp, amp) * L_ if m < n else 0
            out.append((x0 + (x1 - x0) * t + nx * off, y0 + (y1 - y0) * t + ny * off))
        return out
    lines = []
    for s in range(S):
        path, prev = [(ix, iy)], (ix, iy)
        for q in range(len(rings) - 1):
            path += jag(prev, pts[q][s], 4 + q * 2); prev = pts[q][s]
        lines.append('M' + ' L'.join(f'{x:.0f},{y:.0f}' for x, y in path))
    for q in range(2):
        ring = []
        for s in range(S):
            ring += jag(pts[q][s], pts[q][(s + 1) % S], 4, 0.08)
        lines.append(f'M{pts[q][0][0]:.0f},{pts[q][0][1]:.0f} L' + ' L'.join(f'{x:.0f},{y:.0f}' for x, y in ring))
    t_c = T - 0.16
    sw = max(1.5, round(2.2 * k, 1))
    html_s.append(f'      <svg id="ck{i}" class="clip" data-start="{t_c:.3f}" data-duration="{T - t_c + 0.05:.3f}" data-track-index="58" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
                  f'style="position:absolute;left:0;top:0;overflow:visible">'
                  + ''.join(f'<path d="{d}" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100" fill="none" stroke="rgba(255,255,255,.88)" stroke-width="{sw}" stroke-linejoin="round" '
                            f'style="filter:drop-shadow(0 0 {sw * 2}px rgba(255,255,255,.8))"/>' for d in lines)
                  + f'<circle cx="{ix:.0f}" cy="{iy:.0f}" r="{round(60 * k)}" fill="rgba(255,255,255,.9)" style="filter:blur({round(20 * k)}px)" opacity="0"/></svg>')
    js += [f'tl.to("#ck{i} path", {{strokeDashoffset:0, duration:0.12, ease:"power2.out", stagger:0.004}}, {t_c:.3f});',
           f'tl.fromTo("#ck{i} circle", {{opacity:0}}, {{opacity:1, duration:0.05, yoyo:true, repeat:1}}, {T - 0.06:.3f});']
    snd = []
    c = cue('shatter', i, 1.5, 0.5)
    if c:
        snd.append((t_c, *c))
    return js, html_s, snd
