# Pro's whole edit: what the AI answers is checked before it is used. No AI and no rendering here.
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from reelfx import own as d

idea = dict(name='Manga', line='A comic page.', plan='Black and white.', moments=['a', 'b', 'c', 'd'], colors=['#101010', 'red', '#ffffff', 5])
got = d.tidy_ideas(dict(kind='whole', ideas=[idea, dict(name='', plan='x'), 'no', dict(name='B', plan='y', moments='z', colors=None)]))
assert got['kind'] == 'whole' and [x['name'] for x in got['ideas']] == ['Manga', 'B'], got
assert got['ideas'][0]['colors'] == ['#101010', '#ffffff'] and len(got['ideas'][0]['moments']) == 3 and got['ideas'][1]['moments'] == []
assert d.tidy_ideas(dict(kind='part')) == dict(kind='part') and d.tidy_ideas(dict(kind='whole', ideas=[])) == dict(kind='part')

# a change is used only where its old text is there exactly once
page = dict(body='<div use="you"></div><p>one</p>', css='p{color:red}', js='const a=1;')
new, wrong = d.change(page, dict(changes=[dict(old='red', new='blue'), dict(old='nothing like it', new='x'), dict(old='o', new='x'), 'no']))
assert new['css'] == 'p{color:blue}' and new['js'] == page['js'] and len(wrong) == 2 and page['css'] == 'p{color:red}'
assert d.change(page, dict(js='const b=2;'))[0]['js'] == 'const b=2;'

# code that goes online, or shows nobody, is refused
assert d.problem(page) is None, d.problem(page)
assert 'fetch' in d.problem(dict(page, js='fetch("/x")')) and 'fetch' in d.problem(dict(page, js='//' + 'x' * 70000 + '\nfetch("/x")'))
assert 'body uses' in d.problem(dict(page, body='<div use="you"></div><script>1</script>')) and 'person' in d.problem(dict(page, body='<p>hi</p>'))
assert d.problem(dict(page, js='const = 3'))

h = d.html(dict(page, body='<div class="a" use="room"></div><div use="cam"></div><div use=\'you\'></div>'), 1080, 1920, 5, [dict(w='</script>', t0=0, t1=1)], [[540, 300, 900, 700]])
assert 'assets/room.jpg' in h and h.count('<video ') == 2 and 'id="media2"' in h and 'id="media3"' in h and h.count('</script>') == 2 and 'three@' not in h.split('</head>')[1]
assert 'examples/jsm' in d.html(dict(page, js='const s = new THREE.Scene()'), 1080, 1920, 5, [], [[540, 300, 900, 700]])
assert d._sounds([dict(key='k', t=1, vol=9), dict(key='x', t=1), dict(key='k', t=99), dict(key='k')], {'k'}, 5) == [dict(key='k', t=1.0, len=1.0, vol=0.7)]
from reelfx import pictures as p
got = p.wanted([dict(name='ball', search='red ball; <b>', cut=1), dict(name='ball', search='again'), dict(name='../x', search='a'), 'no', dict(name='sky')])
assert got == [dict(name='ball', search='red ball   b', cut=True)], got
assert d.tidy_ideas(dict(kind='whole', ideas=[dict(idea, pictures=[dict(name='ball', search='ball')])]))['ideas'][0]['pictures'][0]['name'] == 'ball'
p.key = lambda site: 'k'                                   # the three sites are asked in turn, and one that fails is left out
p._get = lambda url, most, _real=p._get, **h: _real(url, most, **h) if 'example' in url or '127' in url else json.dumps(
    dict(hits=[dict(webformatURL='https://pixabay.com/s', largeImageURL='https://pixabay.com/l', tags='ball', pageURL='https://pixabay.com/p')] * 9) if 'pixabay' in url else
    dict(photos=[dict(src=dict(medium='https://images.pexels.com/s', large2x='https://images.pexels.com/l'), alt='a ball', photographer='Ann', url='https://www.pexels.com/p')] * 9)).encode()
got = p.search('ball'); assert [x['license'] for x in got] == ['Pixabay', 'Pexels'] * 3 and 'Ann' in got[1]['title'], got
for bad in ('http://127.0.0.1/x', 'https://example.com/a.jpg'):
    try:
        p._get(bad, 10); raise SystemExit('fetched ' + bad)
    except ValueError:
        pass
h = d.html(dict(page, body='<div use="you"></div><i use="pic:ball"></i><i use="pic:gone"></i>'), 1080, 1920, 5, [], [[540, 300, 900, 700]], pics=[dict(name='ball', file='ball.png')])
assert h.count('assets/pics/') == 1 and 'assets/pics/ball.png' in h
print('ok: ideas, changes, what is refused, the page')
