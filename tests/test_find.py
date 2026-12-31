"""python3 tests/test_find.py : services found while the app runs. Made-up Produck answers, offline."""
import sys, time
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import find as F, services as S
bad, n = [], [0]
def ok(name, got, want=True):
    n[0] += 1
    if got != want: bad.append(name); print('FAIL', name, '| wanted', want, '| got', got)
def route(id, params, policy='instant'): return dict(routeId=id, method='GET', auth_policy=policy, card=dict(requiredParams=params))
POINT = [dict(name='point', type='array')]
WORLD = {'locked': [route('locked:get:/route', POINT, 'managed')], 'music': [route('music:get:/song', [dict(name='q', type='string')], 'public')],
         'liar': [route('liar:get:/route', POINT)], 'down': [route('down:get:/route', POINT)], 'good': [route('good:get:/route', POINT)], 'later': [route('later:get:/route', POINT)]}
asked, called = [], []
def ask(goal, provider=None, timeout=6):
    asked.append((goal, provider)); return {'candidates': WORLD[provider]} if provider else {'providers': [dict(id=k, name=k.title()) for k in WORLD]}
way = lambda km, hours, **k: {'paths': [dict(distance=km * 1000, time=hours * 3.6e6, **k)]}
SAYS = {'liar': way(20, .3), 'down': None, 'good': way(160, 2.5), 'later': way(161, 2.6)}
def once(id, args, timeout): called.append(id.split(':')[0]); return SAYS[id.split(':')[0]]
F._ask, S.once = ask, once
AB = ((28.65, 77.23), (27.50, 77.67))
def fresh(): F.FOUND.clear(); F.LOG.clear(); asked.clear(); called.clear()
r = F.best('road', AB); log = {x['service']: x for x in F.LOG}
ok('the first right answer', (r['km'], r['ferry'], r['service']), (160, 0, 'Good')); ok('order', called, ['liar', 'down', 'good'])
ok('every candidate says why', {k: v['state'] for k, v in log.items()}, dict(Locked='refused', Music='refused', Liar='failed', Down='failed', Good='chosen'))
ok('the reasons', ('account' in log['Locked']['why'], 'cannot take' in log['Music']['why'], 'shorter than the straight line' in log['Liar']['why'], log['Down']['why']), (True, True, True, 'no answer'))
asked.clear(); called.clear(); F.best('road', AB); ok('the winner is asked first, and nothing is looked up again', (called, asked), (['good'], []))
SAYS['good'] = way(5000, 60); called.clear(); r = F.best('road', AB); ok('a winner that goes wrong is replaced', (r['service'], called[0], 'four times' in {x['service']: x for x in F.LOG}['Good']['why']), ('Later', 'good', True))
SAYS.update(good=None, later=None); ok('nobody is right: None', F.best('road', AB), None)
fresh(); F._ask = lambda *a, **k: None; ok('Produck does not answer: None', F.best('road', AB), None); ok('and that is not kept', F.FOUND, {})
F._ask = ask; SAYS['good'] = way(160, 2.5); fresh(); ok('next time it asks again', F.best('road', AB)['service'], 'Good')
fresh(); F.SECONDS = .5; ok('no time left: nobody is called', (F.best('road', AB), called), (None, [])); F.SECONDS = 7
fresh(); empty = {'candidates': [route('good:get:/geocode', [])]}
F._ask = lambda goal, provider=None, timeout=6: empty if provider == 'good' and goal != F.NEEDS['road']['goals'][-1] else {'candidates': []} if provider and provider != 'good' else ask(goal, provider)
ok('a route that only one of our goals brings is found', F.best('road', AB)['service'], 'Good'); F.best('road', AB)
ok('one line for each service in the log', len(F.LOG), len({x['service'] for x in F.LOG})); F._ask = ask
# reading
ok('a known encoded line', F._line('_p~iF~ps|U_ulLnnqC_mqNvxq`@'), [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)])
x = F._read_road(way(1000, 12, points='_p~iF~ps|U_ulLnnqC_mqNvxq`@', details={'road_environment': [[0, 1, 'road'], [1, 2, 'ferry']]}))
ok('the ferry is not road', (500 < x['ferry'] < 560, x['km'] + x['ferry']), (True, 1000))
for name, body in (('empty', {}), ('no way', {'paths': []}), ('a list', []), ('words', {'paths': 'x'}), ('no number', {'paths': [dict(distance=None, time=1)]})): ok(f'unreadable: {name}', F._read_road(body), None)
ends = dict(km=160, ferry=0, hours=2.5, ends=((28.65, 77.23), (26.0, 77.67))); ok('ends far from a road', 'within 15 km' in F._check_road(ends, AB)); ok('too fast', 'cannot be right' in F._check_road(dict(ends, hours=.2, ends=None), AB))
# in the bill: the found service, then our own choice, then nothing
import io, json, os, tempfile, urllib.request
os.environ['TRIPBILL'] = 'live'; real = urllib.request.urlopen; net = []
OSRM = json.dumps({'routes': [dict(distance=147000, duration=9000, legs=[dict(steps=[dict(mode='driving', distance=147000)])])], 'waypoints': [dict(distance=5), dict(distance=9)]}).encode()
urllib.request.urlopen = lambda r, timeout=0: net.append(r.full_url) or io.BytesIO(OSRM)
SAYS['good'] = way(160, 2.5); fresh(); r = S.road(*AB); ok('the found service gives the distance, OSRM is not asked', (r, net), (dict(km=160, ferry=0, hours=2.5, service='Good'), []))
SAYS.update(good=None, later=None); r = S.road(*AB); ok('else OSRM', (r['km'], r['service'], len(net)), (147, 'OpenStreetMap roads', 1))
ok('and it is not called a discovery', [x['state'] for x in F.LOG if x['service'] == 'OpenStreetMap roads'], ['fallback'])
def down(r, timeout=0): raise OSError
urllib.request.urlopen = down; ok('nobody answers: None', S.road(*AB), None); urllib.request.urlopen = real
SAYS['good'] = way(160, 2.5); os.environ['TRIPBILL'] = 'saved'; S.SAVED = Path(tempfile.mkdtemp()); called.clear(); asked.clear(); ok('saved answers call nobody', (S.road(*AB), called, asked), (None, [], [])); os.environ['TRIPBILL'] = 'live'
src = (Path(__file__).parent.parent / 'tripbill' / 'find.py').read_text().split('"""', 2)[2].lower()
ok('no service is named in the code', [w for w in ('graphhopper', 'exa:', 'tavily', 'osrm', 'mapbox') if w in src], [])
print(f'find tests: {n[0] - len(bad)} of {n[0]} passed'); sys.exit(bool(bad))
