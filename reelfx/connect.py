"""Connect the AI plan you already pay for, from the app, with no terminal: Claude (through Claude Code) or ChatGPT (through Codex).
Installs the company's own tool with its own installer if it is missing, then runs its login. The login opens in the browser on this
computer and that tool keeps it: reelfx never sees the account or a password."""
import os, re, signal, subprocess, threading, time
from . import ai_editor

LOCK = threading.RLock()
STATE = dict(who=None, step='idle', url=None, error=None)          # step: idle | installing | login | done | error
PROC = {}
LOGIN_MINUTES = 10
WHO = {
    'claude_code': dict(tool='Claude Code', cli=ai_editor.claude_cli, login=ai_editor.claude_login, args=['auth', 'login'],
                        page=r'https://(?:claude\.ai|claude\.com|platform\.claude\.com|console\.anthropic\.com)/\S+(?=\s)',
                        sh='https://claude.ai/install.sh', ps='https://claude.ai/install.ps1'),
    'codex': dict(tool='Codex', cli=ai_editor.codex_cli, login=ai_editor.codex_login, args=['login'], page=r'https://auth\.openai\.com/\S+(?=\s)',
                  sh='https://chatgpt.com/codex/install.sh', ps='https://chatgpt.com/codex/install.ps1'),
}


def state():
    with LOCK:
        return dict(STATE)


def _set(**kw):
    with LOCK:
        STATE.update(kw)


def _installer(w):
    if os.name == 'nt':
        return ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', f'$ErrorActionPreference="Stop"; irm {w["ps"]} | iex']
    return ['bash', '-c', f'set -o pipefail; curl -fsSL {w["sh"]} | {"bash" if w["tool"] == "Claude Code" else "sh"}']


def _open(args):
    kw = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session': True}      # (no terminal to ask questions in)
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=os.path.expanduser('~'), **kw)
    with LOCK:
        PROC['p'] = p
    return p


def _kill(p):
    """The process and what it started (npm's codex is a small script around the real one, which would keep the login open)."""
    try:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True, timeout=10) if os.name == 'nt' else os.killpg(p.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        p.kill()


def _plain(text):
    return re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', text).replace('\r', '\n')


def _last(text, fallback):
    lines = [re.sub(r'^Paste code here[^>]*>', '', x.strip()).strip() for x in _plain(text).split('\n')]
    lines = [x for x in lines if x]
    lines = [x for x in lines if not x.startswith(('http', 'Opening browser', 'If the browser', 'If your browser', 'Starting local', 'On a remote'))]
    return lines[-1][:300] if lines else fallback


def _work(run, who):
    w = WHO[who]
    mine = lambda: PROC.get('run') is run                  # cancelled or started again: this one has nothing more to say
    try:
        if not w['cli']():
            _set(step='installing')
            p = _open(_installer(w))
            out = p.communicate(timeout=600)[0].decode(errors='replace')
            if not mine():
                return
            if p.returncode != 0 or not w['cli']():
                raise RuntimeError(f'Could not install {w["tool"]}. ' + _last(out, 'Check your internet connection and try again.'))
        cli = w['cli']()
        ai_editor.forget_login()
        if w['login']() is not True:
            p = _open([cli, *w['args']])
            if not mine():
                return _kill(p)
            _set(step='login')
            stop = threading.Timer(LOGIN_MINUTES * 60, _kill, (p,)); stop.daemon = True; stop.start()
            out = ''
            while True:
                b = os.read(p.stdout.fileno(), 4096)
                if not b:
                    break
                out += b.decode(errors='replace')
                m = re.search(w['page'], _plain(out))
                if m and mine():
                    _set(url=m.group(0))
            p.wait(); late = not stop.is_alive(); stop.cancel()
            if not mine():
                return
            ai_editor.forget_login()
            if w['login']() is not True:
                raise RuntimeError('The login took too long. Try again.' if late else _last(out, 'The login did not finish. Try again.'))
        ai_editor.save(who)
        _set(step='done', url=None)
    except subprocess.TimeoutExpired:
        _kill(PROC['p'])
        if mine():
            _set(step='error', url=None, error='The install took too long. Check your internet connection and try again.')
    except Exception as e:
        if mine():
            _set(step='error', url=None, error=str(e))


def start(who='claude_code'):
    if who not in WHO:
        raise ValueError('That AI connects with a key.')
    with LOCK:
        if STATE['step'] in ('installing', 'login') and STATE['who'] != who:       # you changed your mind: the other login stops
            cancel()
        if STATE['step'] not in ('installing', 'login'):
            run = PROC['run'] = object()
            STATE.update(who=who, step='login' if WHO[who]['cli']() else 'installing', url=None, error=None)
            threading.Thread(target=_work, args=(run, who), daemon=True).start()
    return state()


def code(text):
    """The code the login page shows when the browser could not come back by itself."""
    text = re.sub(r'\s+', '', str(text or ''))
    p = PROC.get('p')
    if not text or len(text) > 500:
        raise ValueError('Paste the code from the login page.')
    if state()['step'] != 'login' or not p or p.poll() is not None:
        raise ValueError('That login is over. Press Sign in again.')
    p.stdin.write(text.encode() + b'\n'); p.stdin.flush()
    return state()


def cancel():
    with LOCK:
        PROC['run'] = None
        p = PROC.get('p')
        if p and p.poll() is None:
            _kill(p)
        STATE.update(step='idle', url=None, error=None)
    return state()
