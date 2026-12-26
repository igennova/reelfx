"""Subtitle files in and out, and the voice cleaner. Usage: test-srt.py"""
import os, random, sys, tempfile, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from reelfx import srt, voice

texts = lambda b: [c['text'] for c in srt.parse(b)]
assert texts(b'1\r\n00:00:01,000 --> 00:00:02,500\r\nHello <i>there</i>\r\nfriend\r\n\r\n2\r\n00:00:03,000 --> 00:00:04,000\r\n{\\an8}A &amp; B\r\n') == ['Hello there friend', 'A & B']
assert texts(b'1\n0:00:01.5 --> 0:00:02.0\nIn\n2024\n\n2\n00:00:03,000 --> 00:00:04,000\nend\n') == ['In 2024', 'end']
assert texts(b'WEBVTT\n\nintro\n00:01.000 --> 00:02.000 align:start\n<v Bob>Hi\n\nNOTE no\n\n00:03.000 --> 00:04.000\n- Yes\n- No\n') == ['Hi', 'Yes No']
assert texts('1\n00:00:01,000 --> 00:00:02,000\nनमस्ते\n'.encode('utf-16')) == ['नमस्ते']
for b in (b'', b'hello', b'1\n00:00:01,000 --> 00:00:02,000\n[Music]\n'):
    try:
        srt.parse(b); raise SystemExit(f'{b!r} was read as subtitles')
    except ValueError:
        pass

random.seed(1)
for _ in range(200):                                      # every word stays, in order, each with its own time
    t, cues, heard = 0, [], []
    for _ in range(12):
        ws, d, x = [random.choice('a b dog cat the is'.split()) for _ in range(random.randint(1, 9))], random.uniform(.05, 3), t
        cues.append(dict(t0=round(t, 3), t1=round(t + d, 3), text=' '.join(ws)))
        for w in ws:
            y = random.uniform(.05, .4); heard.append(dict(w=w, t0=x, t1=x + y)); x += y
        t += d
    heard.sort(key=lambda w: w['t0']); out = srt.fit(cues, heard)
    assert [w['w'] for w in out] == ' '.join(c['text'] for c in cues).split()
    assert all(w['t1'] > w['t0'] for w in out) and all(a['t0'] < b['t0'] and a['t1'] <= b['t0'] + 1e-6 for a, b in zip(out, out[1:]))
assert ' '.join(texts(srt.text(out).encode())).split() == [w['w'] for w in out]

sr, n = 48000, 48000 * 6                                  # one second of "voice", one of only noise, and so on
t = np.arange(n) / sr; on = (t.astype(int) % 2 == 0)
x = (0.1 * np.sin(2 * np.pi * 300 * t) + 0.05 * np.sin(2 * np.pi * 900 * t)) * on + 0.008 * np.random.default_rng(1).standard_normal(n)
d = tempfile.mkdtemp(); a, b = os.path.join(d, 'a.wav'), os.path.join(d, 'b.wav')
with wave.open(a, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype('<i2').tobytes())
voice.clean(a, b)
with wave.open(b) as w:
    assert w.getnframes() == n, 'the length changed'
    y = np.frombuffer(w.readframes(n), '<i2').reshape(-1, 2)[:, 0] / 32768
gap = lambda s: 20 * np.log10(np.std(s[sr // 4:sr * 3 // 4]) / np.std(s[sr * 5 // 4:sr * 7 // 4]))
print(f'voice over noise: {gap(x):.0f} dB before, {gap(y):.0f} dB after')
assert gap(y) > gap(x) + 8
# Tamil: a letter keeps its vowel signs, small words are no hero words, and every caption language can be picked in the app
from reelfx import prep as P
from reelfx.looks import common as C
assert C.letters('கொண்டு') == ['கொ', 'ண்', 'டு'] and C.letters('क्या') == ['क्या'] and C.clean('சொல்றேன்!') == 'சொல்றேன்', C.letters('கொண்டு')
assert {'naan', 'oru', 'நான்'} <= C.STOP and not {'software', 'video', 'pudhu'} & C.STOP
assert set(P.MIXED.values()) == set(P.LIKE) and set(P.LIKE) | set(P.MIXED) - {'ur'} <= set(P.LANGS)
menu = open(os.path.join(os.path.dirname(P.__file__), 'app', 'static', 'index.html'), encoding='utf-8').read()
assert all(f'<option value="{x}">' in menu for x in P.LANGS), 'a caption language is missing in the app'
print('subtitles and clean voice: OK')
