"""'Edit with Claude': Claude reads the transcript and the editor brain's plan, then picks the template, hero words,
format, grade, trim and any template text, with a short reason for each choice.

Credentials: the zero-arg client resolves ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN or an `ant auth login` profile;
a key pasted in the app is stored in ~/.reelfx/config.json (mode 600) and passed explicitly.
Everything else in reelfx works without Claude."""
import json, os

MODEL = 'claude-opus-5-5'
CONFIG = os.path.expanduser('~/.reelfx/config.json')

SCHEMA = {
    'type': 'object',
    'properties': {
        'template': {'type': 'string', 'description': 'one template id from the catalog'},
        'format': {'type': 'string', 'enum': ['9:16', '4:5', '16:9']},
        'grade': {'type': 'string', 'enum': ['cinematic', 'clean', 'warm', 'moody', 'film', 'none']},
        'words': {'type': 'array', 'items': {'type': 'string'}, 'description': '2-4 hero words, exactly as spoken'},
        'start': {'type': ['number', 'null'], 'description': 'clip start in source seconds, or null for the whole video'},
        'end': {'type': ['number', 'null']},
        'hook': {'type': ['string', 'null'], 'description': 'hook title for the creator template, else null'},
        'card': {'type': ['string', 'null'], 'description': 'story-sticker question for the studio template, else null'},
        'smart': {'type': 'boolean', 'description': 'add sound effects and overlays by meaning'},
        'reasons': {'type': 'array', 'items': {'type': 'string'}, 'description': '3-6 short reasons, one per decision'},
    },
    'required': ['template', 'format', 'grade', 'words', 'start', 'end', 'hook', 'card', 'smart', 'reasons'],
    'additionalProperties': False,
}

SYSTEM = """You are the editor inside reelfx, a video-editing app for creators. You choose how to edit one talking-head clip.
Pick exactly one template from the catalog, 2-4 hero words copied exactly from the transcript, the format, the colour grade,
and, for videos longer than about 75 seconds, a 20-60 second window that is one complete thought opening on a strong line.
Match the template to the delivery and content (the catalog says what each is for). Prefer words that carry the idea
(nouns, contrasts, numbers), never filler. Keep each reason to one short sentence a creator understands."""


def load_key():
    try:
        return json.load(open(CONFIG)).get('anthropic_api_key') or None
    except Exception:
        return None


def save_key(key):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    c = {}
    if os.path.exists(CONFIG):
        try:
            c = json.load(open(CONFIG))
        except Exception:
            c = {}
    c['anthropic_api_key'] = key.strip() or None
    with open(CONFIG, 'w') as f:
        json.dump(c, f)
    os.chmod(CONFIG, 0o600)


def available():
    """True when a credential is configured (saved key, env vars, or an `ant auth login` profile on disk)."""
    if load_key() or os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN'):
        return True
    return os.path.isdir(os.path.expanduser('~/.config/anthropic'))


def suggest(catalog, words_src, edl, duration, clips=None):
    """-> dict matching SCHEMA. catalog: [{id, name, description}]; words_src: source-time words."""
    import anthropic
    key = load_key()
    client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
    transcript = ' '.join(f'[{w["t0"]:.1f}] {w["w"].strip()}' if i % 12 == 0 else w['w'].strip() for i, w in enumerate(words_src))
    brief = {
        'duration_seconds': round(duration, 1),
        'catalog': catalog,
        'editor_brain': {k: edl.get(k) for k in ('hook', 'heroes', 'look', 'words_per_sec')},
        'moments': [{'t': m['t'], 'type': m['type'], 'trigger': m['trigger']} for m in edl.get('moments', [])][:40],
        'best_clips': clips or [],
    }
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=['server-side-fallback-2026-07-01'],
        fallbacks='default',
        system=SYSTEM,
        output_config={'effort': 'medium', 'format': {'type': 'json_schema', 'schema': SCHEMA}},
        messages=[{'role': 'user', 'content': f'<brief>\n{json.dumps(brief)}\n</brief>\n<transcript>\n{transcript}\n</transcript>'}],
    )
    if response.stop_reason == 'refusal':
        raise RuntimeError('Claude declined to suggest an edit for this clip.')
    text = next((b.text for b in response.content if b.type == 'text'), None)
    if not text:
        raise RuntimeError(f'No suggestion returned (stop reason: {response.stop_reason}).')
    out = json.loads(text)
    ids = {c['id'] for c in catalog}
    if out.get('template') not in ids:                  # keep the app consistent even if the id is off
        out['template'] = edl.get('look', {}).get('name') if edl.get('look', {}).get('name') in ids else catalog[0]['id']
    return out
