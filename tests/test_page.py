"""python3 tests/test_page.py : the server behind the page, with made-up services, offline."""
import json, sys, threading, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent.parent / 'examples')]
from tripbill import serve, services as S
from tripbill import services as _s; _s.famous = lambda name: None; _s.road, _s.rate = lambda a, b, name='': None, lambda c: 90.0  # offline: no map service and no exchange rate
bad = []
def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)
def fake(route, args, timeout=20):
    S.CALLS.append(dict(service=route.split(':')[0], seconds=0, ok=True, status=200, why=None))
    if 'rate' in route: return {'rate': 90.0}
    if 'geocoding' in route: return {'results': [{'country_code': 'IN', 'latitude': 15.54, 'longitude': 73.75}]}
    q = args['body']['query']; import make_layout
    if 'hotel' in q: u, t = make_layout.pages(q)[0]
    else: u, t = f"https://www.ixigo.com/{'goa-new-delhi' if q.startswith('Goa') else 'new-delhi-goa'}-flights", ' '.join(f'{d} {m} ₹8,000' for m in ('Jan', 'Feb') for d in range(1, 29))
    return {'results': [{'url': u, 'text': t, 'content': t}]}
serve.real_call = fake
S.google = lambda frm, to, day: []  # no live page in a test
import importlib; keep = S.exa, S.tavily, S.rate, S.locate
import make_layout; S.exa, S.tavily, S.rate, S.locate = keep  # the example puts its own in place, take them out again
srv = ThreadingHTTPServer(('127.0.0.1', 0), serve.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{srv.server_port}'
def ask(path, body=None, **h):
    r = urllib.request.Request(base + path, None if body is None else json.dumps(body).encode(), {'Content-Type': 'application/json', **h})
    try:
        with urllib.request.urlopen(r) as a: return a.status, a.read()
    except urllib.error.HTTPError as e: return e.code, b'{}'
say = lambda text, chat='a', off=(): json.loads(ask('/say', dict(text=text, chat=chat, off=list(off)))[1])
ok('the page', b'real trip bill' in ask('/')[1]); ok('no files outside web', ask('/../README.md')[0] == 404 and ask('/%2e%2e/README.md')[0] == 404)
ok('another site cannot ask', ask('/say', {}, **{'Content-Type': 'text/plain'})[0] == 404 and ask('/', Host='evil.example')[0] == 403)
r = say('Goa from 15 to 18 January'); ok('a bill', r['bill']['total']['likely'] > 0 and r['bill']['trip']['go'].endswith('01-15')); ok('services are named', {x['service'] for x in r['services']} >= {'exa', 'tavily'})
say('planning Goa for 5 people', 'b'); ok('two chats do not mix', say('hm', 'a')['bill']['trip']['people'] == 2); r = say('what if we are 3?'); ok('3 people', r['bill']['trip']['people'] == 3 and not r['services'])
r = say('what if we are 3?', off=['exa']); x = {s['service']: s for s in r['services']}; ok('Exa off, Tavily answers', x['exa']['answered'] == 0 and x['exa']['why'] == 'switched off' and x['tavily']['answered'] > 0 and r['bill']['lines'][0]['likely'])
r = say('what if we are 3?', off=[]); ok('service on again', r['unsure'] is False and ' more' not in r['text'] and ' less' not in r['text'])
def first(text): return json.loads(ask('/say', dict(text=text, chat='first', off=[], first=True))[1])
S.CALLS.clear(); q = [first(x) for x in ('I want to go to Goa', 'from Mumbai', '15 to 18 January', 'A couple')]
ok('the page asks four things before it searches', [r['question'] for r in q] == ['from', 'dates', 'people', 'budget'] and not any(r['bill'] or r['services'] for r in q))
r = first('80000'); ok('then one search with all of it', r['bill'] and r['services'] and (r['known']['from'], r['known']['to'], r['known']['go'][5:], r['known']['people'], r['known']['budget']) == ('Mumbai', 'Goa', '01-15', 2, 80000))
r = json.loads(ask('/say', dict(text='Goa from Mumbai 15 to 18 January, 2 people, budget 80000', chat='all', off=[], first=True))[1]); ok('all in one sentence: nothing is asked first', bool(r['bill']))
from tripbill import find
one = dict(need=find.NEEDS['road']['say'], service='GraphHopper', state='chosen', why='146 km by road', seconds=2.6); other = dict(one, need='another need'); find.LOG[:] = [one, other]
ok('no road in the bill, no road service shown', say('hm', 'a')['found'] == [other])
_s.road = lambda a, b, name='': dict(km=146, ferry=0, hours=2, service='GraphHopper'); r = say('Delhi to Agra 15 to 18 January', 'd'); road = next(l for l in r['bill']['lines'] if l['id'] == 'road_out')
ok('the bill names the service that was found', r['found'] == [one, other] and '146 km by GraphHopper' in road['note'] and r['bill']['trip']['way_by'] == 'GraphHopper'); find.LOG.clear()
ok('nonsense is safe', say('<script>', 'c')['bill'] is None and ask('/say', [])[0] == 200)
print('page tests:', 'all passed' if not bad else f'{len(bad)} failed'); sys.exit(bool(bad))
