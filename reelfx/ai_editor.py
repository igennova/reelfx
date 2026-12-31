"""The AI editor behind the app's AI mode: the user types what they want ("make it hype, AI and MONEY behind my head,
confetti at the end"), the AI reads the transcript, the editor brain's plan and the catalogs, and answers with an edit
plan: template, hero words, format, grade, trim, template text, caption style and effects with times. The app fills the
editor with it, so the user sees every choice, can change any of it, and exports.

Use whatever AI you have:
  claude_code  your Claude subscription, through the Claude Code CLI on this computer (`claude -p`); no key
  codex        your ChatGPT plan, through OpenAI's Codex CLI on this computer (`codex exec`); no key
  anthropic    a Claude API key (or `ant auth login`, or ANTHROPIC_API_KEY)
  openai       an OpenAI API key
  gemini       a Google Gemini API key
  openrouter   an OpenRouter key (any model it serves)

Keys are stored only on this computer in ~/.reelfx/config.json (mode 600) and sent only to the provider you picked.
Everything else in reelfx works without AI."""
import json, os, re, shutil, subprocess, textwrap, time, urllib.request, urllib.error

from .over import TOP
from . import pack_library

MODEL = 'claude-opus-5-5'
FALLBACK = ('claude-fable-5-2', 'claude-fable-5-1', 'claude-opus-5-6', 'claude-opus-5-5', 'claude-opus-5', 'claude-sonnet-5-6', 'claude-sonnet-5-5')   # models that take fallbacks='default'
CONFIG = os.path.expanduser('~/.reelfx/config.json')
PROVIDERS = {   # id -> (name, default model, needs a key)
    'claude_code': ('Claude (your subscription)', '', False),
    'codex': ('ChatGPT (your plan)', '', False),
    'anthropic': ('Claude API key', MODEL, True),
    'openai': ('OpenAI', 'gpt-5', True),
    'gemini': ('Google Gemini', 'gemini-flash-latest', True),
    'openrouter': ('OpenRouter', 'openrouter/auto', True),
}
# Only shipped template ids go in the brief. Personal template files stay local.
_PACKS, _ = pack_library.catalog(None)
TEXT_STYLES = list(pack_library.caption_names(_PACKS))
VISUAL_STYLES = {k: {key: item['seconds'] for key, item in _PACKS[k].items()} for k in ('vfx', 'transitions')}
OVERLAYS = ['light leak', 'speed lines']
EFFECTS = [*VISUAL_STYLES, 'hook', 'text', 'title', 'glitch', 'flash', 'confetti', 'brush', 'blocks', 'cards', 'overlay', 'zoom', 'shake', 'bw', 'focus', 'bgcolor', 'outline', 'halftone', 'thermal', 'silver', 'paper', 'galaxy']

HOOK_STYLES = ['appear', 'invisible', 'flash']                                   # and as STYLES there
HOOK_COLORS = ['red', 'orange', 'gold', 'green', 'blue', 'violet', 'pink']      # the same names as COLORS in hooks.py
SHADER_COLORS = {'outline': ['lime', 'white', 'orange', 'violet', 'sky'], 'halftone': ['mix', 'blue', 'orange', 'yellow', 'green', 'pink'],
                 'thermal': ['heat', 'ice', 'acid'], 'silver': ['silver', 'gold', 'rose', 'steel'],
                 'paper': ['cream', 'kraft', 'blue', 'red', 'green'], 'galaxy': ['cosmic', 'blue', 'ember', 'aurora']}                      # the same names as COLORS in shaders.py (which needs numpy)
ICON_NAMES = ['people', 'person', 'money', 'chart', 'clock', 'video', 'camera', 'plane', 'phone', 'laptop', 'code', 'spark', 'bulb', 'heart', 'star',
              'fire', 'globe', 'calendar', 'check', 'lock', 'chat', 'book', 'music', 'tool']      # the same names as ICONS in looks/room.py

SCHEMA = {
    'type': 'object',
    'properties': {
        'message': {'type': 'string', 'description': 'one or two short sentences to the user: what you did'},
        'template': {'type': 'string', 'description': 'one template id from the catalog'},
        'format': {'type': 'string', 'enum': ['9:16', '4:5', '16:9']},
        'grade': {'type': 'string', 'enum': ['auto', 'cinematic', 'clean', 'warm', 'moody', 'film', 'none']},
        'words': {'type': 'array', 'items': {'type': 'string'}, 'description': '0-4 hero words, exactly as spoken'},
        'start': {'type': ['number', 'null'], 'description': 'clip start in source seconds, or null for the whole video'},
        'end': {'type': ['number', 'null']},
        'parts': {'type': ['array', 'null'], 'items': {'type': 'string'}, 'description': 'the lines of the transcript that stay, from anywhere in the video, like ["2-4", "17", "20 \\"the first words\\" - 22 \\"the last words\\""]; null: leave the cuts as they are'},
        'seconds': {'type': ['number', 'null'], 'description': 'the length the user asked for in this request, in seconds, or null'},
        'hook': {'type': ['string', 'null'], 'description': 'hook title (creator template), else null'},
        'card': {'type': ['string', 'null'], 'description': 'story-sticker question (studio, grid), else null'},
        'cards': {'type': 'array', 'description': 'room template only: the 3D tiles, in the order they are said; else []', 'items': {
            'type': 'object',
            'properties': {
                'word': {'type': 'string', 'description': 'one word exactly as in the transcript: the tile lights up when it is said'},
                'icon': {'type': ['string', 'null'], 'description': ' | '.join(ICON_NAMES) + ' (null to show text instead)'},
                'text': {'type': ['string', 'null'], 'description': 'shown instead of an icon: a number or at most 6 characters ("3", "15+", "₹0")'},
                'label': {'type': 'string', 'description': 'at most 12 characters, under the tile'},
            },
            'required': ['word', 'icon', 'text', 'label'], 'additionalProperties': False}},
        'captions': {'type': 'boolean'},
        'captions_style': {'type': 'string', 'description': 'custom template caption style: ' + ' | '.join(TEXT_STYLES + ['none'])},
        'captions_look': {'type': 'object', 'description': 'custom template: colours, size and place of the captions, only what the user asks for. "" (size 0) = as it is, "auto" = back to the style\'s own',
            'properties': {'color': {'type': 'string', 'description': 'the text, #rrggbb'}, 'accent': {'type': 'string', 'description': 'the spoken or key word, or the box, #rrggbb'},
                           'glow': {'type': 'string', 'description': 'a glow round the letters, #rrggbb'}, 'place': {'type': 'string', 'description': 'top | middle | bottom'},
                           'size': {'type': 'number', 'description': '0.5-2, 1 = normal'}},
            'required': ['color', 'accent', 'glow', 'place', 'size'], 'additionalProperties': False},
        'smart': {'type': 'boolean', 'description': 'add sound effects and overlays by meaning'},
        'cut': {'type': 'boolean', 'description': 'cut silences (custom template)'},
        'clean_voice': {'type': 'boolean', 'description': 'take room noise (fan, hiss, hum) out of the voice and even out its loudness'},
        'effects': {'type': 'array', 'description': 'effects on parts of the video; templates other than custom take only hook, title, vfx, transitions, glitch, flash, confetti, brush, blocks, cards, overlay, zoom, shake and bw', 'items': {
            'type': 'object',
            'properties': {
                'type': {'type': 'string', 'enum': EFFECTS},
                't0': {'type': 'number', 'description': 'source seconds'},
                't1': {'type': 'number'},
                'style': {'type': ['string', 'null'], 'description': 'for type text: ' + ' | '.join(TEXT_STYLES) + '. For vfx and transitions choose the matching style id from visual_styles_seconds. For type title: glitch (the letters tear in red and cyan) or null. For type glitch: soft (less strong) or null (strong). For brush and blocks, the shot behind: dark (the usual one, it stands out most) | close (same colours, for a light edit) | mono (black and white). For type hook: ' + ' | '.join(HOOK_STYLES)},
                'query': {'type': ['string', 'null'], 'description': 'for type overlay: ' + ' | '.join(OVERLAYS)},
                'text': {'type': ['string', 'null'], 'description': 'for type title: the title text, 2-6 words. For type hook: its 1-4 big words, or null for the first strong words they say'},
                'on': {'type': ['string', 'null'], 'description': 'for halftone, thermal, paper and galaxy: person | background | all (the whole picture); for silver: person | all; else null'},
                'color': {'type': ['string', 'null'], 'description': 'for type hook: ' + ' | '.join(HOOK_COLORS) + '. For a shader, or null for its default. ' + '; '.join(f'{k}: {" | ".join(v)}' for k, v in SHADER_COLORS.items())},
            },
            'required': ['type', 't0', 't1', 'style', 'query', 'text', 'on', 'color'], 'additionalProperties': False}},
        'reasons': {'type': 'array', 'items': {'type': 'string'}, 'description': '2-6 short reasons, one per decision'},
        'remove_made': {'type': 'array', 'items': {'type': 'string'}, 'description': 'names of effects of type "made" in the current edit that the user wants gone; else []'},
        'needs_pro': {'type': 'boolean', 'description': 'true when the request asks for animations, motion graphics, drawings or objects made for this video, even when your list has something close; else false'},
        'own_idea': {'type': ['string', 'null'], 'description': 'one or two small animations of your own to be drawn for this video: what, and on which spoken words; else null'},
        'remember': {'type': 'array', 'items': {'type': 'string'}, 'description': 'only a lasting taste the user states for all their videos ("never yellow captions", "I always want few sounds"), '
                     'one short sentence each; a wish for this video is not one; almost always []'},
    },
    'required': ['message', 'template', 'format', 'grade', 'words', 'start', 'end', 'parts', 'seconds', 'hook', 'card', 'cards', 'captions', 'captions_style', 'captions_look',
                 'smart', 'cut', 'clean_voice', 'effects', 'reasons', 'remove_made', 'needs_pro', 'own_idea', 'remember'],
    'additionalProperties': False,
}

SYSTEM = """You are the editor inside reelfx, a video-editing app for creators. You decide how to edit one talking-head clip.

If the user wrote a request, do what it asks; otherwise make the best edit yourself. When a current edit is given, keep
everything the request doesn't change (a follow-up like "remove the confetti" changes only that).

- Pick exactly one template from the catalog. When the request names one, even inside a sentence ("crazy studio effects" is Studio), use that one. Otherwise match it
  to the delivery and the content (the catalog says what each is for).
- Hero words: 0-4 words copied exactly from the transcript that carry the idea (nouns, contrasts, numbers), never filler.
- Effects: hook, title, vfx, transitions, glitch, flash, confetti, brush, blocks, cards, overlay, zoom, shake and bw (black-and-white) go on top of any template. Other templates have their own effects
  already, so add these there only when the user asks, and keep the ones in the current edit. Text styles on a part, focus blur,
  colour room and shaders only render with the "custom" template (Captions & Effects): pick it if the user asks for those.
  Effect times are source seconds inside the video; 1.5-3 s each.
- Use type "vfx" for a requested overlay and "transitions" for a preset that covers a cut. Use the style id in visual_styles_seconds under the same type.
  The value is the suggested duration in seconds. Centre a transition on the cut. Keep the underlying clips and speech in sync.
- "glitch" tears the whole picture into sideways slices with red and blue split apart, and has its own sound: 0.6-1.8 s, on the first
  second or on one strong word. "flash" is one white flash (give it 0.5 s). "confetti" shoots from both bottom corners (3 s).
- "brush" and "blocks" are transitions, on any template. brush: the picture breaks into brush strokes that fly off, first the room, then the person,
  and a closer shot of them is behind it; at t1 it breaks back again. blocks: white boxes flash open on the closer shot, tidy and techy. Where two clips
  meet, they go from one clip to the other instead (put t0 on that moment). 2-4 s from t0 to t1, starting on a new thought; one or two in a video,
  never in the same seconds as a hook, glitch or flash. Use them when they ask for transitions, particles or a cinematic, crazy or high-energy edit.
- "cards", on any template: the room turns dark blue and a ring of tall glowing cards turns round the person, white ones behind them, clear glass in front. 2.5-4 s, once in a
  video, on a list, tools, choices or a big claim; never in the same seconds as a hook or transition. When they ask for cards round them, and in a crazy or techy edit.
- "hook" is a ready-made opening, on any template: strong words land round the person in 3D metal, with sound; then the template carries on. Its style:
  appear (they burn into their own dark, empty room; the usual one), invisible (the room is empty while the voice already talks, a glass shape of them moves
  in it, then they fill in; for secrets, magic, "nobody sees this", or when they ask for it) or flash (a pure white shape of them flashes twice in the dark, then it is them; for
  hard, fast openings, or when they ask for a white flash or silhouette opening). t0 0 (or start), t1 2.2 s later, one per video, and no title, glitch or flash in the same seconds.
  Use it when they ask for a hook, a crazy opening or one of these by name, and when you choose the edit yourself and one person starts talking at once.
  When a hook is all they ask for and there is no current template, give only that: template "custom", captions false, words [], no other effects.
  Not for a sincere or sad talk, and not when they asked for a simple, clean or light edit. Leave text null when what they say first is strong.
- Another kind of hook, when they ask for a title or a glitch hook: a title of 2-6 strong words from t0 0 to about 2.5 s. A "glitch hook" is that title with style "glitch" plus a
  glitch from 0 to about 1.5 s; for "crazy" or "strong" add a shake over the same time and a flash where the glitch ends. The hook field
  is only for the creator template. If the template shows its own big words in those seconds, still do what the user asked.
- Say in the message only what is really in your plan.
- You can only use this list. If they ask for something it cannot draw (balls round them, lasers, a chart, a character, their own animation), do not
  fake it with another effect: do the rest, and say that Pro can make it (a button for it appears under your message).
- own_idea: use your own head, do not only pick from the list. When the talk has a moment that a drawn thing would show better than words (a tool, a step, a number they say,
  a before and after, an object), describe one or two small animations for it, each 1.5-3.5 s, and on which words. A designer draws them after you.
  Do it when they did not name a template and left the edit to you, and whenever they ask for animations, motion graphics or something the list cannot draw. It is null for a
  simple, clean, light or captions-only edit, when they only name a template, for a follow-up that just changes something, on a sincere or sad talk, and when nothing
  concrete is said. It costs them a few minutes, so a weak idea is worse than null. Do not mention it in the message.
- reference_style, when it is there, is how a video they like is edited. Follow it, before your own taste: the closest template, captions on or off and their style, the grade, the
  amount of zooms and effects, the kind of opening. Their request still wins. If its graphics are drawn things, put one in its manner in own_idea. Copy only the style:
  nothing of its content. Say in the message, in a few words, what you took from it.
- Shaders are effects too: "outline" (striped lines spread out from the body over the background), "halftone" (black ink dots like a
  pop-art print, on a flat colour), "thermal" (heat-camera colours), "silver" (the person turns to
  polished metal), "paper" (the person becomes a torn paper cutout in their own room, stop motion), "galaxy" (the person is filled with
  nebula clouds and stars). They are loud: 1.5-3.5 s each, at most one every 6 seconds, on
  the hook or on a word they fit (thermal on hot, fire, heat; halftone on pop, bold, famous; outline on energy, focus, big;
  silver on strong, rich, premium, future, AI, in gold for money and winning; paper on story, idea, handmade, news, memory;
  galaxy on universe, dream, mind, infinite, future).
- "room" shows 3D tiles: give it 2-3 cards for each idea worth showing (a list of ways, steps or reasons, numbers, concrete things),
  grouped within about 4 seconds of each other, with at least 6 seconds between groups. For every other template cards must be [].
- "gallery" shows the user's own pictures behind them. Pick it when they ask to show pictures, examples or screenshots, or when
  user_pictures is above 0 and the talk is about things to look at; with no pictures it uses moments from their video.
- What stays: the transcript is numbered lines, L1, L2 ..., each with its length in seconds. "parts" are the lines that stay, from anywhere in the video; everything
  between them is cut out, and pauses are cut for you. Use it when they ask for a length, a short version, highlights, the best parts, or to cut something out. Cut like
  a good editor: begin on the strongest line that makes sense to someone who knows nothing yet (a question, a number, a surprise, a promise), not on a greeting or warm-up; then
  one clear thought; no detours, no repeats, only the best take of a line said twice; end on a finished sentence. Lines stay in the video's order, so never say you moved one.
  A line is not always a whole sentence, above all in a talk written without full stops. When a part should begin or end inside a line, say where, in the exact words of the
  transcript: 15 "one day i" - 18 "saying hello" begins at "one day i" in line 15 and ends after "saying hello" in line 18. Never leave half a sentence at either end.
  Read what you chose as one text: it must make sense, and never say something the speaker did not mean. For a length, add up the seconds of the lines and stay close to it.
  With parts, start and end do not count. To change an edit that is already cut, send all its parts again, changed. parts null leaves the cuts as they are; to bring the whole video back, give every line.
- For videos longer than about 75 seconds with no length and no trim asked for, make it 20-60 seconds: one complete part (start and end) or the best lines (parts).
- Effects of type "made" in the current edit were drawn specially for this video. They stay by themselves: never list them in effects.
- clean_voice is true when they ask for clean, clear or louder sound or less background noise, or it is already on in the current edit. It
  cannot remove music, other people talking or echo: say so if that is what they ask.
- grade "auto" keeps the template's default. Keep reasons to one short sentence a creator understands."""


# ---------------------------------------------------------------- settings

def _cfg():
    try:
        return json.load(open(CONFIG))
    except Exception:
        return {}


def _save(c):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG, 'w') as f:
        json.dump(c, f)
    os.chmod(CONFIG, 0o600)


def load_key(provider='anthropic'):
    return _cfg().get(f'{provider}_api_key') or None


def save_key(key, provider='anthropic'):
    c = _cfg(); c[f'{provider}_api_key'] = (key or '').strip() or None; _save(c)


def save(provider=None, key=None, model=None):
    c = _cfg()
    if provider:
        if provider not in PROVIDERS:
            raise ValueError(f'unknown provider {provider}')
        c['provider'] = provider
    p = provider or c.get('provider')
    if key is not None and p:
        c[f'{p}_api_key'] = key.strip() or None
        _MODELS.pop(p, None)                              # another key may have other models
    if model is not None and p:
        c.setdefault('models', {})[p] = model.strip() or None
    _save(c)


def drop_key(p):
    if p not in PROVIDERS:
        raise ValueError(f'unknown provider {p}')
    c = _cfg(); c.pop(f'{p}_api_key', None); _MODELS.pop(p, None); _save(c)


def claude_cli():
    """The Claude Code CLI, if it's installed (it runs on the user's own Claude login: no API key).
    Not the copy inside the Claude desktop app: that one only works while the app runs it, with the app's login."""
    import glob
    home = os.path.expanduser('~')
    cands = [shutil.which('claude'), f'{home}/.claude/local/claude', f'{home}/.local/bin/claude', '/opt/homebrew/bin/claude',
             '/usr/local/bin/claude', f'{home}/.npm-global/bin/claude', f'{home}/.bun/bin/claude',
             *sorted(glob.glob(f'{home}/.nvm/versions/node/*/bin/claude'), reverse=True)]
    if os.name == 'nt':
        cands += [shutil.which('claude.cmd'), shutil.which('claude.exe'), os.path.join(os.environ.get('APPDATA', ''), 'npm', 'claude.cmd'),
                  f'{home}\\.local\\bin\\claude.exe']
    if os.environ.get('REELFX_CLAUDE_CLI'):
        return os.path.expanduser(os.environ['REELFX_CLAUDE_CLI'])
    for c in cands:
        if c and os.path.isfile(c) and os.access(c, os.X_OK) and 'Application Support/Claude/claude-code' not in c:
            return c
    return None


_LOGIN = {}


def claude_login():
    """-> True / False / None (unknown: an older CLI without `auth status`). Cached for a minute."""
    cli = claude_cli()
    if not cli:
        return False
    if cli in _LOGIN and time.time() - _LOGIN[cli][1] < (5 if _LOGIN[cli][0] is False else 60):   # logged out: look again soon
        return _LOGIN[cli][0]
    try:
        r = subprocess.run([cli, 'auth', 'status'], capture_output=True, text=True, timeout=20)
        ok = bool(json.loads(r.stdout).get('loggedIn')) if r.stdout.strip().startswith('{') else None   # exits 1 when logged out
    except Exception:
        ok = None
    _LOGIN[cli] = (ok, time.time())
    return ok


def codex_cli():
    """OpenAI's Codex CLI, if it's here: installed by itself, or inside the ChatGPT desktop app. It runs on the user's own ChatGPT login."""
    import glob
    home = os.path.expanduser('~')
    if os.environ.get('REELFX_CODEX_CLI'):
        return os.path.expanduser(os.environ['REELFX_CODEX_CLI'])
    if os.name == 'nt':
        local, roam = os.environ.get('LOCALAPPDATA', ''), os.environ.get('APPDATA', '')
        cands = [shutil.which('codex.exe'), os.path.join(local, 'Programs', 'OpenAI', 'Codex', 'bin', 'codex.exe'), shutil.which('codex.cmd'), os.path.join(roam, 'npm', 'codex.cmd')]
    else:
        cands = [shutil.which('codex'), f'{home}/.local/bin/codex', '/opt/homebrew/bin/codex', '/usr/local/bin/codex', f'{home}/.npm-global/bin/codex',
                 *sorted(glob.glob(f'{home}/.nvm/versions/node/*/bin/codex'), reverse=True),
                 *(f'{a}/ChatGPT.app/Contents/Resources/codex-cli/bin/codex' for a in ('/Applications', f'{home}/Applications'))]
    return next((c for c in cands if c and os.path.isfile(c) and os.access(c, os.X_OK)), None)


def codex_login():
    """-> True / False / None (could not tell). Cached like claude_login."""
    cli = codex_cli()
    if not cli:
        return False
    if cli in _LOGIN and time.time() - _LOGIN[cli][1] < (60 if _LOGIN[cli][0] else 5):
        return _LOGIN[cli][0]
    try:
        r = subprocess.run([cli, 'login', 'status'], capture_output=True, text=True, timeout=20)
        ok = True if r.returncode == 0 else False if 'not logged in' in (r.stdout + r.stderr).lower() else None
    except Exception:
        ok = None
    _LOGIN[cli] = (ok, time.time())
    return ok


def forget_login():
    _LOGIN.clear()


def ready(p):
    if p == 'claude_code':
        return bool(claude_cli()) and claude_login() is not False
    if p == 'codex':
        return codex_login() is True
    if p == 'anthropic':
        return bool(load_key('anthropic') or os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN')
                    or os.path.isdir(os.path.expanduser('~/.config/anthropic')))
    env = {'openai': 'OPENAI_API_KEY', 'gemini': 'GEMINI_API_KEY', 'openrouter': 'OPENROUTER_API_KEY'}[p]
    return bool(load_key(p) or os.environ.get(env))


def provider():
    """The provider to use: the one picked in the app if it's ready, else the first one that is.
    A ChatGPT login found on the computer is only used once you pick it: it was made for something else."""
    c = _cfg().get('provider')
    if c in PROVIDERS and ready(c):
        return c
    return next((p for p in PROVIDERS if p != 'codex' and ready(p)), None)


def status():
    c = _cfg()
    return {'provider': provider(), 'chosen': c.get('provider'), 'photos': {x: bool(load_key(x) or os.environ.get(f'{x.upper()}_API_KEY')) for x in ('pixabay', 'pexels')},
            'providers': [dict(id=p, name=n, ready=ready(p), needs_key=k, has_key=bool(load_key(p)),
                               model=(c.get('models') or {}).get(p) or m) for p, (n, m, k) in PROVIDERS.items()],
            'plans': {'claude_code': {'cli': bool(claude_cli()), 'login': claude_login()}, 'codex': {'cli': bool(codex_cli()), 'login': codex_login()}}}


def available():
    return provider() is not None


def chosen(p):
    """The model picked for a provider ('' = your Claude Code's own default)."""
    return ((_cfg().get('models') or {}).get(p)) or PROVIDERS[p][1]


# These names always mean the newest one of their kind, so the list does not go out of date.
CLAUDE_MODELS = [dict(id='', name='Default'), dict(id='fable', name='Fable', note='strongest, uses most of your plan'), dict(id='opus', name='Opus', note='strong'),
                 dict(id='sonnet', name='Sonnet', note='balanced'), dict(id='haiku', name='Haiku', note='fastest, uses least')]
_MODELS = {}


def model_name(p, m):
    if p == 'claude_code':
        return next((x['name'] for x in CLAUDE_MODELS if x['id'] == m and m), '' if not m else m)
    return next((x['name'] for x in (_MODELS.get(p) or (0, []))[1] if x['id'] == m), m)


def _get(url, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=15) as r:
        return json.load(r)


def _list(p):
    """The models your key or plan can use for this, asked from the provider itself."""
    if p == 'codex':
        kw = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
        r = subprocess.run([codex_cli(), 'debug', 'models'], capture_output=True, text=True, encoding='utf-8', timeout=30, **kw)
        rows = [m for m in json.loads(r.stdout)['models'] if m.get('visibility') == 'list' and 'image' in (m.get('input_modalities') or ['image'])]
        return [dict(id=m['slug'], name=m.get('display_name') or m['slug']) for m in sorted(rows, key=lambda m: m.get('priority') or 0)]
    if p == 'anthropic':
        import anthropic
        key = load_key('anthropic')
        client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
        out = []
        for m in client.with_options(timeout=15, max_retries=1).models.list(limit=100):
            c = getattr(m, 'capabilities', None)               # the chat needs both; an older SDK does not say, so it is let through
            if c and not (c.structured_outputs.supported and c.effort.supported):
                continue
            out.append(dict(id=m.id, name=m.display_name))
        return out
    if p == 'openai':
        rows = _get('https://api.openai.com/v1/models', {'Authorization': f'Bearer {load_key(p) or os.environ.get("OPENAI_API_KEY")}'})['data']
        ok = [r for r in rows if re.match(r'(gpt-[4-9]|gpt-\d\d|o\d|chatgpt)', r['id'])
              and not re.search(r'audio|realtime|image|tts|transcribe|search|instruct|codex|-pro|deep-research|\d{4}-\d\d-\d\d', r['id'])]
        return [dict(id=r['id'], name=r['id']) for r in sorted(ok, key=lambda r: -(r.get('created') or 0))]
    if p == 'gemini':
        rows = _get('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', {'x-goog-api-key': load_key(p) or os.environ.get('GEMINI_API_KEY') or ''}).get('models') or []
        return [dict(id=r['name'].split('/')[-1], name=r.get('displayName') or r['name'].split('/')[-1]) for r in rows
                if 'generateContent' in (r.get('supportedGenerationMethods') or []) and 'gemini' in r['name']
                and not re.search(r'image|tts|audio|live|embedding|robotics|computer', r['name'])]
    if p == 'openrouter':
        rows = _get('https://openrouter.ai/api/v1/models')['data']
        ok = [r for r in rows if 'response_format' in (r.get('supported_parameters') or []) and 'text' in ((r.get('architecture') or {}).get('output_modalities') or ['text'])]
        return sorted((dict(id=r['id'], name=r.get('name') or r['id']) for r in ok), key=lambda r: r['name'].lower())
    return []


def models(p=None):
    """-> what the model menu shows for a provider: {provider, model, models: [{id, name, note?}], error?}. Asked at most once an hour."""
    p = p or provider()
    if p not in PROVIDERS:
        return dict(provider=None, model='', models=[])
    now, err = chosen(p), None
    if p == 'claude_code':
        rows = list(CLAUDE_MODELS)
    else:
        if ready(p) and not (p in _MODELS and time.time() - _MODELS[p][0] < 3600):
            try:
                rows = _list(p)
                if rows:
                    _MODELS[p] = (time.time(), rows)
            except Exception as e:                             # offline, or a wrong key: the menu still has the one in use
                print('models:', type(e).__name__, e, flush=True)
                err = 'Could not get the list of models.'
        rows = list((_MODELS.get(p) or (0, []))[1])
        if not any(r['id'] == PROVIDERS[p][1] for r in rows):
            rows.insert(0, dict(id=PROVIDERS[p][1], name=PROVIDERS[p][1] or 'Default'))
    if now and not any(r['id'] == now for r in rows):          # a name typed by hand
        rows.insert(0, dict(id=now, name=now))
    return dict(provider=p, model=now, models=rows, **({'error': err} if err else {}))


# ---------------------------------------------------------------- calling the AI

def _json(text):
    """The JSON object in a reply (models sometimes wrap it in prose or a code fence)."""
    text = (text or '').strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r'\{.*\}', text, re.S)
        if not m:
            raise RuntimeError('The AI did not answer with an edit. Try again.')
        return json.loads(m.group(0))


def _post(url, body, headers, timeout=240):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{e.code} {_said(e.read().decode(errors="replace"))}') from e


def _said(body):
    """An AI company's error page -> its own words and codes, without the JSON around them."""
    try:
        e = json.loads(body); e = e[0] if isinstance(e, list) else e; e = e['error']
        codes = [str(e[k]) for k in ('status', 'code', 'type') if isinstance(e.get(k), str)]
        return ' '.join([*dict.fromkeys(codes), str(e['message'])] + (['(per day)'] if 'PerDay' in body else []))[:900]
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        return body[:300]


def _gemini(r):
    """The text of a Gemini answer. It can come back empty, with only a reason."""
    c = (r.get('candidates') or [{}])[0]
    text = ''.join(p.get('text') or '' for p in (c.get('content') or {}).get('parts') or [] if not p.get('thought'))
    if text:
        return text
    why = str(c.get('finishReason') or (r.get('promptFeedback') or {}).get('blockReason') or '')
    raise RuntimeError('Gemini ran out of room before it could answer. Ask for less at once.' if why == 'MAX_TOKENS' else
                       'Gemini declined to answer this. Try to say it differently.' if why not in ('', 'STOP', 'OTHER') else 'Gemini sent an empty answer. Try again.')


def _call(p, system, user):
    model = chosen(p)
    schema_note = '\n\nReply with only one JSON object matching this JSON Schema, no prose:\n' + json.dumps(SCHEMA)
    if p == 'anthropic':
        import anthropic
        key = load_key('anthropic')
        client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
        kw = dict(betas=['server-side-fallback-2026-07-01'], fallbacks='default') if model in FALLBACK else {}
        r = client.beta.messages.create(model=model, max_tokens=16000, system=system,
                                        output_config={'effort': 'medium', 'format': {'type': 'json_schema', 'schema': SCHEMA}},
                                        messages=[{'role': 'user', 'content': user}], **kw)
        if r.stop_reason == 'refusal':
            raise RuntimeError('Claude declined to suggest an edit for this clip.')
        if r.stop_reason == 'schema_enforcement_failed':
            raise RuntimeError('Claude sent an answer reelfx could not read. Try again.')
        return _json(next((b.text for b in r.content if b.type == 'text'), ''))
    if p == 'claude_code':                       # the user's own Claude login, headless; no tools needed
        return _json(_claude_code(system, user + schema_note, (), model, None)[0])
    if p == 'codex':
        return _json(_codex(system + schema_note, user, (), model)[0])
    if p in ('openai', 'openrouter'):
        key = load_key(p) or os.environ.get('OPENAI_API_KEY' if p == 'openai' else 'OPENROUTER_API_KEY')
        url = 'https://api.openai.com/v1/chat/completions' if p == 'openai' else 'https://openrouter.ai/api/v1/chat/completions'
        r = _post(url, {'model': model, 'response_format': {'type': 'json_object'},
                        'messages': [{'role': 'system', 'content': system + schema_note}, {'role': 'user', 'content': user}]},
                  {'Authorization': f'Bearer {key}'})
        return _json(r['choices'][0]['message']['content'])
    if p == 'gemini':
        key = load_key('gemini') or os.environ.get('GEMINI_API_KEY')
        r = _post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                  {'systemInstruction': {'parts': [{'text': system + schema_note}]}, 'contents': [{'role': 'user', 'parts': [{'text': user}]}],
                   'generationConfig': {'responseMimeType': 'application/json'}}, {'x-goog-api-key': key})
        return _json(_gemini(r))
    raise RuntimeError(f'unknown provider {p}')


def _claude_code(system, user, images, model, started, timeout=300):
    """One question to the user's own Claude, with nothing around it: no tools, no settings, no saved session. That keeps it to the
    tokens of the question itself (plain `claude -p` adds tens of thousands). images: JPEG files."""
    cli = claude_cli()
    if not cli:
        raise RuntimeError('Claude Code is not installed on this computer.')
    args = [cli, '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose', '--system-prompt', system, '--tools', '',
            '--strict-mcp-config', '--setting-sources', '', '--disable-slash-commands', '--no-session-persistence'] + (['--model', model] if model else [])
    if os.name == 'nt' and cli.lower().endswith(('.cmd', '.bat')):     # cmd.exe loses line breaks and quotes: the rules go in with the question
        args[args.index('--system-prompt') + 1] = 'Follow the rules in the message.'; user = system + '\n\n' + user
    content = [{'type': 'text', 'text': user}] + [x for name, f in images for x in (
        {'type': 'text', 'text': name}, {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': _b64(f)}})]
    os.makedirs(os.path.expanduser('~/.reelfx'), exist_ok=True)
    kw = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace',
                         cwd=os.path.expanduser('~/.reelfx'), **kw)
    if started:
        started(p)
    try:
        out, err = p.communicate(json.dumps({'type': 'user', 'message': {'role': 'user', 'content': content}}) + '\n', timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill(); p.communicate()
        raise Problem(explain('too long to answer', 'claude_code', model))
    res = {}
    for line in out.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if isinstance(o, dict) and o.get('type') == 'result':
            res = o
    if p.returncode != 0 or not res or res.get('is_error'):
        msg = str(res.get('result') or err or 'Claude did not answer.').strip()
        why = explain(msg, 'claude_code', model)
        if why['kind'] == 'login':
            forget_login()
        _GOOD.pop(('claude_code', model), None)
        raise Problem(why)
    _GOOD[('claude_code', model)] = time.time()
    u = res.get('usage') or {}
    return res.get('result', ''), sum(int(u.get(k) or 0) for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens'))


# ---------------------------------------------------------------- when it does not work

class Problem(RuntimeError):
    """Something the person can fix. str() is a full sentence; .problem is what the page draws: {kind, title, text, use?, link?, connect?, retry?, detail?}."""
    def __init__(self, problem):
        self.problem = problem
        super().__init__(f'{problem["title"]}. {problem["text"]}')


def _other(model):
    """A model to use instead: the next one down in Claude's list."""
    if not model:
        return next(m for m in CLAUDE_MODELS if m['id'] == 'sonnet')
    ids = [m['id'] for m in CLAUDE_MODELS if m['id']]
    k = next((i for i, x in enumerate(ids) if x in (model or '').lower()), 0)
    return next(m for m in CLAUDE_MODELS if m['id'] == ids[min(k + 1, len(ids) - 1)])


def _flash(model):
    """The Gemini model that works with a free key -> {id, name}, or {} when that is the one in use."""
    ids = [x['id'] for x in (_MODELS.get('gemini') or (0, []))[1]]
    best = PROVIDERS['gemini'][1]
    if model == best or (ids and best not in ids):         # the newest Flash itself fails, or this key does not have it: the next one
        num = lambda i: [int(x) for x in re.findall(r'\d+', i)]
        best = max((i for i in ids if re.fullmatch(r'gemini-\d+(\.\d+)?-flash(-lite)?', i) and i != model), key=lambda i: ('lite' not in i, num(i)), default=None)
    return dict(id=best, name=model_name('gemini', best) if best in ids else 'Gemini Flash') if best else {}


def _explain_gemini(low, model, name, out):
    """What only Google says. None: the usual words fit."""
    flash = _flash(model); use = {'use': flash} if flash else {}
    lighter = use if 'flash' not in (model or '') else {}
    if 'api key' in low and re.search(r'not valid|invalid|expired|not found|leaked|missing', low) or 'api_key_invalid' in low or 'unregistered callers' in low:
        return out('login', 'Your Gemini key does not work', 'Make a new one in Google AI Studio and paste it here. It has to be an API key: a Gemini Pro subscription alone does not work.', connect=True, retry=True)
    if re.search(r'limit: ?0\b', low) and re.search(r'429|quota', low):
        return out('access', f'{name} is not in your free Gemini plan', 'A Gemini Pro subscription does not count here: the key has its own plan. ' + ('Use Flash, or turn on billing in Google AI Studio.' if use else 'Turn on billing in Google AI Studio, or connect another AI.'), **use)
    if 'per day' in low or 'quota_exceeded' in low:
        return out('limit', 'You have used up your Gemini key for today', 'It fills up again tomorrow. You can also connect another AI, or edit by hand in Manual.', **lighter, retry=True)
    if '429' in low or 'resource_exhausted' in low:
        wait = re.search(r'retry in ([\d.]+) ?s', low)
        return out('busy', 'Too many questions for your Gemini key right now', f'Wait {max(int(float(wait[1])) + 1, 5)} seconds, then try again.' if wait else 'Wait a minute, then try again.', **lighter, retry=True)
    if 'no longer available' in low or '404' in low[:4] or 'model_not_found' in low or 'is not found for' in low:
        return out('access', f'Google does not offer {name} any more', 'Use another model: your request is still here.', **use)
    if 'location is not supported' in low:
        return out('place', 'Google does not offer the Gemini key in your country', 'Connect another AI, or edit by hand in Manual.', connect=True)
    if '403' in low[:4] or 'permission_denied' in low:
        return out('access', 'Google does not let this key use Gemini', 'Make a new key in Google AI Studio, in a new project, and paste it here.', connect=True)
    if 'billing' in low or 'failed_precondition' in low:
        return out('money', 'Google wants billing turned on for this key', 'Turn it on in Google AI Studio, or connect another AI.', connect=True)
    if low[:3] in ('500', '502', '503', '504') or 'unavailable' in low or 'high demand' in low or 'overloaded' in low:
        return out('busy', 'Google Gemini is busy right now', 'This is on their side. Wait a minute, then try again.', **lighter, retry=True)
    return None


def explain(msg, p=None, model=None):
    """The error an AI company sent -> what it means and what to do, in plain words."""
    msg = re.sub(r'\s+', ' ', str(msg or '')).strip(); low = msg.lower()
    name = (model_name(p, model) if p and model else '') or 'This model'
    who = 'Claude' if p in ('claude_code', 'anthropic') else PROVIDERS[p][0] if p in PROVIDERS else 'The AI'
    url = re.search(r'https://[^\s,"\')]+', msg); site = re.match(r'https://(?:[\w-]+\.)*(?:claude\.ai|claude\.com|anthropic\.com|openai\.com|google\.com|openrouter\.ai)/', url.group(0)) if url else None
    link = {'link': url.group(0)} if site else {}
    other = {'use': dict(id=_other(model)['id'], name=_other(model)['name'])} if p == 'claude_code' and 'haiku' not in (model or '') else {}
    out = lambda kind, title, text, **kw: dict(kind=kind, title=title, text=text, detail=msg[:400], **kw)
    if p == 'gemini' and (got := _explain_gemini(low, model, name, out)):
        return got
    if 'requires usage credits' in low or 'requires extra usage' in low:
        return out('credits', f'{name} is not part of your Claude plan', 'It needs extra usage credits, which you buy from Claude.', **other, **link)
    if 'issue with the selected model' in low or 'model_not_found' in low or 'may not have access' in low or ('model' in low and ('not found' in low or 'does not exist' in low)):
        return out('access', f'You cannot use {name} with this account', 'Pick another model and try again.', **other)
    if 'credit balance' in low or 'insufficient_quota' in low or 'insufficient credits' in low:
        return out('money', f'Your {who} account has no credit left', 'Add credit there, or connect another AI.', connect=True, **link)
    if re.search(r"(hit|reached) your .*limit|usage limit|limit reached|out of (extra )?usage", low):
        when = re.search(r'resets? (?:at )?([^.|·]{2,40})', msg)
        return out('limit', f'You have used up your {who} plan for now', (f'It resets {when.group(1).strip()}. ' if when else 'It fills up again by itself later. ') + 'You can also try a smaller model, or edit by hand in Manual.', **other, retry=True)
    if '429' in low or 'rate limit' in low or 'rate_limit' in low or '529' in low or 'overloaded' in low:
        return out('busy', f'{who} is busy right now', 'Wait a minute, then try again.', retry=True)
    if 'logged in' in low or 'not signed in' in low or '/login' in low or 'please log in' in low or 'oauth' in low or '401' in low or 'invalid api key' in low or 'authentication' in low:
        return out('login', f'{who} is not signed in any more', 'Connect it again and your request is still here.', connect=True, retry=True)
    if re.search(r'getaddrinfo|enotfound|econn|connection error|network|urlopen error|unable to connect|timed out|name resolution', low):
        return out('offline', f'Could not reach {who}', 'Check your internet, then try again.', retry=True)
    if 'too long to answer' in low:
        return out('slow', f'{who} took too long to answer', 'Try again, or ask for less at once.', retry=True)
    if 'unknown option' in low or 'too old for this' in low:
        return out('old', 'Your Claude Code is too old', 'Run "claude update" in a terminal, then try again.', retry=True)
    return out('other', f'{who} could not do this', 'Try again. If it keeps happening, try another model.', retry=True)


_GOOD = {}                                                 # {(provider, model): when it last answered}


def check(model=None):
    """Can your Claude plan use this model? One tiny question, before any long work -> None, or the problem."""
    p = provider(); model = chosen(p) if p and model is None else model
    if p != 'claude_code' or time.time() - _GOOD.get((p, model), 0) < 6 * 3600:
        return None
    try:
        _claude_code('Answer with the word ok.', 'ok?', [], model, None, timeout=60)
    except Problem as e:
        return e.problem if e.problem['kind'] in ('credits', 'access', 'limit', 'login', 'old') else None      # (anything else: let the real question say it)
    except (RuntimeError, OSError):
        return None
    return None


# Codex is a coding agent: everything it could do on this computer is switched off, which also saves about 10,000 tokens a question.
CODEX_OFF = ('shell_tool unified_exec view_image multi_agent apps plugins remote_plugin image_generation browser_use browser_use_external computer_use '
             'in_app_browser hooks goals tool_suggest skill_search sleep_tool code_mode_host workspace_dependencies collaboration_modes shell_snapshot '
             'steer memories daemon_auto_start').split()


def _codex(system, user, images, model, started=None, timeout=300):
    """One question to the user's own ChatGPT plan, from an empty folder it can only read. images: JPEG files -> (text, tokens)."""
    import tempfile
    cli = codex_cli()
    if not cli:
        raise RuntimeError('Codex is not on this computer any more. Connect ChatGPT again.')
    with tempfile.TemporaryDirectory(prefix='reelfx-ask-', ignore_cleanup_errors=True) as d:
        rules, empty = os.path.join(d, 'rules.md'), os.path.join(d, 'empty')
        os.mkdir(empty)
        with open(rules, 'w', encoding='utf-8') as f:
            f.write(system)
        args = [cli, 'exec', '--json', '--ephemeral', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check', '-s', 'read-only', '-C', empty]
        for c in [f'model_instructions_file={rules}', 'web_search=disabled', 'project_doc_max_bytes=0', 'skills.include_instructions=false',
                  'include_permissions_instructions=false', 'include_environment_context=false', *(f'features.{x}=false' for x in CODEX_OFF)]:
            args += ['-c', c]
        if model:
            args += ['-m', model]
        for k, (name, f) in enumerate(images, 1):
            shutil.copyfile(f, os.path.join(d, f'{k}.jpg'))              # (a plain name: a comma in a path would split it)
            args += ['-i', os.path.join(d, f'{k}.jpg')]
        if images:
            user += '\n\nThe attached pictures, in order:\n' + '\n'.join(f'{k}. {name}' for k, (name, f) in enumerate(images, 1))
        kw = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}
        p = subprocess.Popen(args + ['-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', cwd=empty, **kw)
        if started:
            started(p)
        try:
            out, err = p.communicate(user, timeout=timeout)
        except subprocess.TimeoutExpired:
            p.terminate()                                    # (npm's codex is a script that passes this on to the real one)
            try:
                p.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
            raise RuntimeError('ChatGPT took too long to answer. Try again.')
    text, n, bad = '', 0, ''
    for line in out.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if not isinstance(o, dict):
            continue
        it, u = o.get('item') or {}, o.get('usage') or {}
        if it.get('type') == 'agent_message':
            text = it.get('text') or text
        if o.get('type') == 'turn.completed':
            n = int(u.get('input_tokens') or 0) + int(u.get('output_tokens') or 0)
        if o.get('type') == 'turn.failed':
            bad = str((o.get('error') or {}).get('message') or 'ChatGPT did not answer.')
    if bad or p.returncode != 0 or not text:
        raise RuntimeError(_codex_error(bad or (err or '').strip()[-300:] or 'ChatGPT did not answer. Try again.'))
    return text, n


def _codex_error(msg):
    try:                                                     # sometimes the whole reply of the server, as JSON
        msg = json.loads(msg)['error']['message']
    except (ValueError, KeyError, TypeError):
        pass
    low = msg.lower()
    if '401' in low or 'unauthorized' in low or 'not logged in' in low or 'log in again' in low or 'sign in again' in low:
        forget_login()
        return 'ChatGPT is not signed in any more. Connect it again.'
    if 'requires a newer version' in low:
        return 'Your Codex is too old for this model. Update the ChatGPT app (or Codex), or pick another model.'
    return msg[:300]


def _b64(f):
    import base64
    with open(f, 'rb') as fh:
        return base64.b64encode(fh.read()).decode()


class Unreadable(RuntimeError):
    pass


def _plainly(f, *a):
    """f(*a); what goes wrong at the AI's company comes back as a Problem."""
    try:
        return f(*a)
    except (Problem, Unreadable):
        raise
    except Exception as e:
        p = provider()
        if not p:
            raise
        why = explain(e, p, chosen(p))
        if why['kind'] == 'other' and type(e) is RuntimeError and not re.match(r'\d{3} |[{<]', str(e)):     # (our own words already)
            raise
        raise Problem(why) from e


def ask(system, user, images=(), started=None, timeout=300):
    """See _ask."""
    return _plainly(_ask, system, user, images, started, timeout)


def _ask(system, user, images=(), started=None, timeout=300):
    """One question, with pictures if you like -> (the JSON it answered, tokens used). images: [(name, jpeg file)].
    started(process) is called when there is a process that can be stopped."""
    p = provider()
    if not p:
        raise RuntimeError('Connect an AI first.')
    model = chosen(p)
    if p == 'claude_code':
        text, n = _claude_code(system, user, images, model, started, timeout)
    elif p == 'codex':
        text, n = _codex(system, user, images, model, started, timeout)
    elif p == 'anthropic':
        import anthropic
        key = load_key('anthropic')
        client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
        kw = dict(betas=['server-side-fallback-2026-07-01'], fallbacks='default') if model in FALLBACK else {}
        content = [{'type': 'text', 'text': user}] + [x for name, f in images for x in (
            {'type': 'text', 'text': name}, {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': _b64(f)}})]
        with client.beta.messages.stream(model=model, max_tokens=64000 if timeout > 900 else 48000 if timeout > 300 else 16000, system=system,       # (code is long, and the thinking counts too)
                                         messages=[{'role': 'user', 'content': content}], timeout=timeout, **kw) as st:
            r = st.get_final_message()
        if r.stop_reason == 'refusal':
            raise RuntimeError('Claude declined to do that.')
        text, n = next((b.text for b in r.content if b.type == 'text'), ''), r.usage.input_tokens + r.usage.output_tokens
    elif p in ('openai', 'openrouter'):
        key = load_key(p) or os.environ.get('OPENAI_API_KEY' if p == 'openai' else 'OPENROUTER_API_KEY')
        url = 'https://api.openai.com/v1/chat/completions' if p == 'openai' else 'https://openrouter.ai/api/v1/chat/completions'
        content = [{'type': 'text', 'text': user}] + [x for name, f in images for x in (
            {'type': 'text', 'text': name}, {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + _b64(f)}})]
        r = _post(url, {'model': model, 'response_format': {'type': 'json_object'},
                        'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': content}]}, {'Authorization': f'Bearer {key}'}, timeout)
        text, n = r['choices'][0]['message']['content'], (r.get('usage') or {}).get('total_tokens') or 0
    else:
        key = load_key('gemini') or os.environ.get('GEMINI_API_KEY')
        parts = [{'text': user}] + [x for name, f in images for x in ({'text': name}, {'inline_data': {'mime_type': 'image/jpeg', 'data': _b64(f)}})]
        r = _post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                  {'systemInstruction': {'parts': [{'text': system}]}, 'contents': [{'role': 'user', 'parts': parts}],
                   'generationConfig': {'responseMimeType': 'application/json'}}, {'x-goog-api-key': key}, timeout)
        text, n = _gemini(r), (r.get('usageMetadata') or {}).get('totalTokenCount') or 0
    try:
        out = _json(text)
    except (ValueError, RuntimeError):
        out = None
    if not isinstance(out, dict):
        raise Unreadable('The AI sent an answer reelfx could not read. Try again.')
    return out, n


def caption_look(new, was):
    """The look the captions had, with what the AI changed in it."""
    from .looks.textfx import tidy
    new, look = new if isinstance(new, dict) else {}, tidy(was)
    y = {'top': .2, 'middle': .5, 'bottom': .72}.get(new.get('place'))
    for k in ('color', 'accent', 'glow'):
        if new.get(k) == 'auto':
            look.pop(k, None)
    if new.get('place') == 'auto':
        look.pop('x', None); look.pop('y', None)
    return {**look, **{k: v for k, v in tidy(dict(new, **(dict(x=.5, y=y) if y else {}))).items() if new.get(k) or y and k in 'xy'}}


def _clean(out, catalog, edl, duration):
    """Keep the app consistent whatever the model sends: known ids, valid styles, effects inside the video."""
    ids = {c['id'] for c in catalog}
    if out.get('template') not in ids:
        out['template'] = edl.get('look', {}).get('name') if edl.get('look', {}).get('name') in ids else catalog[0]['id']
    out['format'] = out.get('format') if out.get('format') in ('9:16', '4:5', '16:9') else '9:16'
    out['grade'] = out.get('grade') if out.get('grade') in ('auto', 'cinematic', 'clean', 'warm', 'moody', 'film', 'none') else 'auto'
    out['words'] = [str(w) for w in (out.get('words') or [])][:4]
    out['captions_style'] = out.get('captions_style') if out.get('captions_style') in TEXT_STYLES + ['none'] else 'bold'
    fx = []
    for e in out.get('effects') or []:
        t = e.get('type')
        if t not in EFFECTS:
            continue
        a, b = max(0.0, float(e.get('t0') or 0)), min(duration, float(e.get('t1') or 0))
        if b - a < 0.3:
            continue
        g = dict(type=t, t0=round(a, 2), t1=round(b, 2))
        if t in VISUAL_STYLES:
            preset = e.get('style')
            if not isinstance(preset, str) or preset not in VISUAL_STYLES[t]:
                continue
            g.update(preset=preset, color=_PACKS[t][preset]['color'], intensity=1)
        if t == 'text':
            if e.get('style') not in TEXT_STYLES:
                continue
            g['style'] = e['style']
        if (t, e.get('style')) in (('title', 'glitch'), ('glitch', 'soft')):
            g['style'] = e['style']
        if t == 'cards':                                  # one of the ready-made drawn effects (made/cards.json)
            if any(x.get('id') == 'cards' for x in fx):
                continue
            t = 'made'; g.update(type=t, id='cards', name='Glowing cards')
        if t in ('brush', 'blocks'):
            g['look'] = e['style'] if e.get('style') in ('dark', 'close', 'mono') else 'dark'
        if t == 'overlay' and e.get('query') in ('confetti', 'glitch'):      # their old name, from an edit made before they were effects of their own
            t = g['type'] = e['query']
        if t == 'overlay':
            if e.get('query') not in OVERLAYS:
                continue
            g['query'] = e['query']
        if t == 'title':
            if not (e.get('text') or '').strip():
                continue
            g['text'] = textwrap.shorten(e['text'], 40, placeholder='') or e['text'].strip()[:40]
        if t == 'hook':
            if any(x['type'] == 'hook' for x in fx):
                continue
            g.update(style=e.get('style') if e.get('style') in HOOK_STYLES else 'appear', color=e.get('color') if e.get('color') in HOOK_COLORS else 'red', text=re.sub(r'\s+', ' ', str(e.get('text') or '')).strip()[:40])
        if t in SHADER_COLORS:
            g['on'] = e.get('on') if t != 'outline' and e.get('on') in ('person', 'background', 'all') else None
            g['color'] = e.get('color') if e.get('color') in SHADER_COLORS[t] else None
        fx.append(g)
    out['effects'] = fx if out['template'] == 'custom' else [g for g in fx if g['type'] in TOP]
    cards = []
    for c in (out.get('cards') or []) if out['template'] == 'room' else []:
        if isinstance(c, dict) and str(c.get('word') or '').strip():
            cards.append(dict(word=str(c['word']).strip()[:30], icon=c.get('icon') if c.get('icon') in ICON_NAMES else None,
                              text=str(c.get('text') or '')[:6] or None, label=str(c.get('label') or c['word']).strip()[:12]))
    out['cards'] = cards[:18]
    for k in ('message', 'hook', 'card', 'own_idea'):
        out[k] = out.get(k) or (None if k != 'message' else '')
    for k in ('captions', 'smart', 'cut', 'clean_voice', 'needs_pro'):
        out[k] = bool(out.get(k, k == 'captions'))
    for k in ('remove_made', 'remember'):
        out[k] = [str(x) for x in out.get(k) or []] if isinstance(out.get(k) or [], list) else []
    out['reasons'] = [str(r) for r in (out.get('reasons') or [])][:6]
    return out


PRO = """

This time you are only the first step. After you, a motion designer writes custom animations in code for this video, with their own sounds. Those are the
star; the template is only the base under them: its captions, type, colours and camera moves. You set up that base: template, format, words, captions, trim.
- If they name a template or a style, use that one. Otherwise pick one that fits the talk and leaves room for the animations, with at most 2 hero words.
- When they ask for a hook, or for something crazy, wild or high-energy, open with the "hook" effect (their own words win: no hook if they do not want one).
- When they ask for crazy, wild or high-energy, also give the picture energy on 2-4 of the strongest words, after the hook and well apart: a zoom, a shake, a flash or a glitch.
- Otherwise use only simple effects from your list that they clearly asked for.
Do not imitate a custom thing (balls, lasers, drawings, charts, characters) with your effects, and do not say it is impossible or that you left it out."""


def taste():
    """What you told the AI about your taste, for every video."""
    return [str(x) for x in _cfg().get('taste') or []]


def remember(new=(), forget=None):
    c = _cfg(); old = [x for x in taste() if x != forget]
    fresh = [t for t in (str(x).strip()[:160] for x in new) if t and t not in old][:3]
    if fresh or forget:
        c['taste'] = (old + fresh)[-20:]; _save(c)
    return fresh


def timed(words):
    """The transcript with the second of every sentence, of what comes after a pause, and of every fourth word: effects have to land on a word."""
    out, since = [], 0
    for i, w in enumerate(words):
        prev = words[i - 1] if i else None
        since += 1
        if not prev or since >= 4 or prev['w'].strip()[-1:] in ('.', '?', '!', '\u0964') or w['t0'] - prev['t1'] > 0.35:
            out.append(f'[{w["t0"]:.1f}]'); since = 0
        out.append(w['w'].strip())
    return ' '.join(out)


def suggest(catalog, words_src, edl, duration, clips=None, prompt=None, current=None, history=None, pictures=0, pro=False, reference=None, quiet=()):
    """-> dict matching SCHEMA. catalog: [{id, name, description}]; words_src: source-time words."""
    p = provider()
    if not p:
        raise RuntimeError('Connect an AI first.')
    from . import brain, parts
    L = parts.lines(words_src)
    transcript = '\n'.join(f'L{i + 1} ({parts.seconds(l):.1f}s) {timed(l)}' for i, l in enumerate(L))
    whole = parts.seconds(words_src)
    was = [[float(a), float(b)] for a, b in (current or {}).get('drop') or []]
    if current:
        current = {k: v for k, v in current.items() if k != 'drop'}; now = parts.stays(words_src, current.get('start'), current.get('end'), was)
        current.update(parts=parts.told(L, now) if was else None, seconds_now=round(parts.seconds(now), 1))
    brief = {
        'duration_seconds': round(duration, 1),
        'catalog': catalog,
        'text_styles': pack_library.caption_names(_PACKS), 'overlays': OVERLAYS,
        'visual_styles_seconds': VISUAL_STYLES,
        'editor_brain': {k: edl.get(k) for k in ('hook', 'heroes', 'look', 'words_per_sec')},
        'moments': [{'t': m['t'], 'type': m['type'], 'trigger': m['trigger']} for m in edl.get('moments', [])][:40],
        'best_clips': clips or [], 'user_pictures': pictures,
    }
    user = f'<brief>\n{json.dumps(brief)}\n</brief>\n<transcript>\n{transcript}\n</transcript>'
    if current:
        user += f'\n<current_edit>\n{json.dumps(current)}\n</current_edit>'
    if reference:
        from .reference import told
        user += '\n' + told(reference)
    if taste():
        user += '\n<what_this_creator_likes>\n' + '\n'.join(f'- {x}' for x in taste()) + '\n</what_this_creator_likes>'
    if history:
        user += '\n<earlier_requests>\n' + '\n'.join(f'- {h}' for h in history[-6:]) + '\n</earlier_requests>'
    user += f'\n<request>\n{prompt.strip() if prompt and prompt.strip() else "(no request: make the best edit)"}\n</request>'
    def answer(more=''):
        o = _clean(_plainly(_call, p, SYSTEM + (PRO if pro else ''), user + more), catalog, edl, duration)
        o['captions_look'] = caption_look(o.get('captions_look'), (current or {}).get('captions_look'))
        keep = parts.picked(o.pop('parts', None), L); want = o.pop('seconds', None)
        if keep:
            o.update(parts.cuts(L, keep, duration, quiet), cut=True)
        elif current and (was or (o.get('start') is None and o.get('end') is None)):      # it did not touch the cuts: both ends stay too
            o.update(start=current.get('start'), end=current.get('end'))
        left = parts.stays(words_src, o.get('start'), o.get('end'), o.get('drop', was)); have = parts.seconds(left)
        if keep:
            said = {brain.clean(w['w']).lower() for w in left}
            o['words'] = [w for w in o['words'] if all(brain.clean(x).lower() in said for x in w.split())]
            o['cards'] = [c for c in o['cards'] if any(brain.clean(x).lower() in said for x in c['word'].split())]
            o['effects'] = parts.fit(o['effects'], o['start'], o['end'], o['drop'])
        o['length'] = dict(was=round(duration, 1), now=round(have, 1), parts=len(o.get('drop', was)) + 1)
        want = float(want) if isinstance(want, (int, float)) and want > 0 else None
        return o, want, have
    out, want, have = answer()
    if parts.off(want, have, whole):                        # models add up badly: reelfx measures, and asks once more
        try:
            again, _, got = answer(f'\n<your_answer_was_wrong>\nThe video would be {have:.0f} seconds long with the lines or trim you chose, and {want:.0f} were asked for (all the talk is {whole:.0f}). '
                                   'Choose other "parts" so that it is close to that, and send the whole answer again. Do not mention this.\n</your_answer_was_wrong>')
            if abs(got - want) < abs(have - want):
                out = again
        except (RuntimeError, ValueError):
            pass
    if pro:
        out['own_idea'] = None                             # (all of that is Pro's job)
    out['remember'] = remember(out['remember'])
    out['provider'] = PROVIDERS[p][0]
    out['model'] = model_name(p, chosen(p))
    return out
