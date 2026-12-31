"""python3 tests/test_agent.py : the tool for other agents, offline, with made-up prices."""
import datetime as D, json, os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT)]
from tripbill import agent as A, bill as B, services as S
from tripbill import services as _s; _s.famous = lambda name: None; _s.road = lambda a, b: None  # offline: no map service
bad, asked = [], []
from tripbill import world
PLACES = json.loads((ROOT / 'tests' / 'world_places.json').read_text())
S.call = lambda route, a, timeout=20: {'results': PLACES.get(f"{a['query']['name']}|{a['query'].get('countryCode', '')}", [])} if 'geocoding' in route else None


def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)


GO = D.date.today() + D.timedelta(20)
BACK = GO + D.timedelta(4)


def pages(q):
    asked.append(q); S.CALLS.append(dict(service='test', ok=True, status=200, why=None))
    if 'hotel' in q: return []
    a, b = ('goa', 'delhi') if q.lower().startswith('goa') else ('delhi', 'goa')
    return [(f'https://www.ixigo.com/{a}-{b}-flights', ' '.join(f'{GO + D.timedelta(k):%-d %b} ₹{8000 + k:,}' for k in range(-2, 9)))]


S.exa = lambda q, n=5, chars=0, domains=None: pages(q)
S.google = lambda frm, to, day: []  # no live page in a test
S.tavily = lambda q, n=8, domains=None: pages(q)
S.rate, S.locate = lambda c: 90.0, lambda p, near=None: (15.54, 73.75)
call = lambda **a: A.answer(dict(jsonrpc='2.0', id=1, method='tools/call', params=dict(name='trip_bill', arguments=a)))['result']
TRIP = {'from': 'Delhi', 'to': 'Goa', 'go': str(GO), 'back': str(BACK), 'people': 2}

r = call(**TRIP); b = json.loads(r['content'][0]['text']); real = B.make('Delhi', 'Goa', GO, BACK, 2)
ok('a bill', not r['isError'] and b['total'] == real['total'] and b['total']['likely'] > 0)
ok('a missing price is not found, never 0', not b['complete'] and any('Room' in n for n in b['not_found']) and all(l.get('likely') != 0 for l in b['lines'] if l['label'] == 'not found'))
ok('every line has a label', all(l['label'] in ('found', 'calculated', 'assumed', 'not found') for l in b['lines']))
ok('a line that is not counted says so', any(l.get('counted') is False for l in b['lines']))
ok('the lines that count add up', all(sum(l.get(k, 0) for l in b['lines'] if l.get('counted', True) and (l['label'] == 'assumed') == est) == b[part][k] for part, est in (('total', False), ('plan', True)) for k in ('low', 'likely', 'high')) and b['plan']['likely'] > 0)
ok('with an unknown price the budget is not judged', json.loads(call(**TRIP, budget=500000)['content'][0]['text'])['budget']['fits'] is None)

ok('an agent can say wishes', not call(**TRIP, wishes='no early morning flight')['isError'])
ok('wishes that are not understood are refused', call(**TRIP, wishes='purple elephants')['isError'] and 'did not understand' in call(**TRIP, wishes='purple elephants')['content'][0]['text'])
ok('wishes must be text', call(**TRIP, wishes=5)['isError'])
from tripbill import find
find.LOG[:] = [dict(need=find.NEEDS[k]['say'], service=s, state='chosen', why='w', seconds=1) for k, s in (('road', 'R'), ('rate', 'M'))]
ok('the agent learns who gave the rate, and nothing about a road that this trip does not use', [x['service'] for x in A.trip_bill(TRIP)['services_found']] == ['M'])
ok('and about the road when it does', [x['service'] for x in A.chosen({'way_by': 'R'})] == ['R', 'M'])
n = len(asked)
for name, a, word in (('no dates', {k: TRIP[k] for k in ('from', 'to', 'people')}, 'go, back'), ('unknown place', dict(TRIP, to='Zyxwville'), 'do not know a place'), ('a list as place', dict(TRIP, to=['Goa']), 'must be the name of a city'), ('a shared name', dict(TRIP, to='Birmingham'), 'more than one'), ('a country', dict(TRIP, to='Vietnam'), 'whole country'), ('past', dict(TRIP, go='2020-01-01'), 'past'),
                      ('back before go', dict(TRIP, back=str(GO)), 'way back'), ('not a date', dict(TRIP, go='soon'), 'dates like'), ('a number as date', dict(TRIP, go=5), 'dates like'), ('0 people', dict(TRIP, people=0), '1 to 12'), ('true people', dict(TRIP, people=True), 'whole number'),
                      ('text people', dict(TRIP, people='2'), 'whole number'), ('low budget', dict(TRIP, budget=5), '1000 or more'), ('style', dict(TRIP, style='royal'), 'one of'), ('elder', dict(TRIP, elder='yes'), 'true or false'), ('same city', dict(TRIP, to='Delhi'), 'same place'), ('extra', dict(TRIP, card='x'), 'do not know card')):
    r = call(**a); ok((name, r['content'][0]['text']), r['isError'] and word in r['content'][0]['text'])
ok('a wrong request searches nothing', len(asked) == n)
B_make, B.make = B.make, lambda *a: 1 / 0
r = call(**TRIP); ok('a crash gives a plain sentence', r['isError'] and 'division' not in r['content'][0]['text']); B.make = B_make

env = {k: v for k, v in os.environ.items() if k not in ('PRODUCK_API_KEY', 'TRIPBILL')}
p = subprocess.run([sys.executable, '-m', 'tripbill.agent'], input=json.dumps(dict(jsonrpc='2.0', id=1, method='tools/call', params=dict(name='trip_bill', arguments=TRIP))) + '\n', capture_output=True, text=True, timeout=20, cwd=ROOT, env={**env, 'HOME': '/nonexistent'})
ok('no key: a sentence, no crash', p.returncode == 0 and 'key' in json.loads(p.stdout)['result']['content'][0]['text'])

say = [dict(jsonrpc='2.0', id=1, method='initialize', params=dict(protocolVersion='2025-03-26')), dict(jsonrpc='2.0', method='notifications/initialized'), 'junk', dict(jsonrpc='2.0', id=2, method='tools/list'), dict(jsonrpc='2.0', id=3, method='nope'), [1], dict(jsonrpc='2.0', id='x', method='ping'),
       dict(jsonrpc='2.0', id=4, method='tools/call', params=dict(name='other')), dict(jsonrpc='2.0', id=5, method='tools/call', params=dict(name='trip_bill', arguments=[]))]
p = subprocess.run([sys.executable, '-m', 'tripbill.agent'], input='\n'.join(m if isinstance(m, str) else json.dumps(m) for m in say) + '\n', capture_output=True, text=True, timeout=20, cwd=ROOT, env={**os.environ, 'TRIPBILL': 'saved'})
R = [json.loads(l) for l in p.stdout.splitlines()]
ok('one reply for each message, none for a notification', len(R) == 8 and p.returncode == 0)
ok('initialize', R[0]['result']['protocolVersion'] == '2025-03-26' and 'tools' in R[0]['result']['capabilities'])
ok('errors have their codes', [r['error']['code'] for r in (R[1], R[3], R[4], R[6])] == [-32700, -32601, -32600, -32602])
ok('the tool is listed', R[2]['result']['tools'][0]['name'] == 'trip_bill' and 'enum' not in R[2]['result']['tools'][0]['inputSchema']['properties']['to'])
ok('ping keeps its id', R[5] == dict(jsonrpc='2.0', id='x', result={}))
ok('a list as arguments', R[7]['result']['isError'])
print('agent tests: ' + ('all passed' if not bad else f'{len(bad)} failed'))
sys.exit(bool(bad))
