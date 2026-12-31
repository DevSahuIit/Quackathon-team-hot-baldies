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
def enc(pts):
    out, last = '', (0, 0)
    for p in pts:
        now = tuple(round(x * 1e5) for x in p)
        for a, b in zip(now, last):
            v = (a - b) * 2 if a >= b else ~((a - b) * 2)
            while v >= 32: out += chr((v & 31 | 32) + 63); v >>= 5
            out += chr(v + 63)
        last = now
    return out
LINE = enc([(28.65, 77.23), (27.50, 77.67)])
way = lambda km, hours, points=LINE, details={'road_environment': [[0, 1, 'road']]}: {'paths': [dict(distance=km * 1000, time=hours * 3.6e6, points=points, details=details)]}
SAYS = {'liar': way(20, .3), 'down': None, 'good': way(160, 2.5), 'later': way(161, 2.6)}
def once(id, args, timeout): called.append(id.split(':')[0]); return SAYS[id.split(':')[0]]
F._ask, S.once = ask, once
import tempfile; F.LISTS = Path(tempfile.mkdtemp()) / 'x' / 'services.json'  # not the real one
AB = ((28.65, 77.23), (27.50, 77.67))
def fresh(): F.LISTS.unlink(missing_ok=True); F._down.clear(); F.FOUND.clear(); F.LOG.clear(); asked.clear(); called.clear()
r = F.best('road', AB); log = {x['service']: x for x in F.LOG}
ok('the first right answer', (r['km'], r['ferry'], r['service']), (160, 0, 'Good')); ok('order', called, ['liar', 'down', 'good'])
ok('every candidate says why', {k: v['state'] for k, v in log.items()}, dict(Locked='refused', Music='refused', Liar='failed', Down='failed', Good='chosen'))
ok('the reasons', ('account' in log['Locked']['why'], 'cannot take' in log['Music']['why'], 'shorter than the straight line' in log['Liar']['why'], log['Down']['why']), (True, True, True, 'no answer'))
asked.clear(); called.clear(); F.best('road', AB); ok('the winner is asked first, and nothing is looked up again', (called, asked), (['good'], []))
SAYS['good'] = way(5000, 60); called.clear(); r = F.best('road', AB); ok('a winner that goes wrong is replaced', (r['service'], called[0], 'four times' in {x['service']: x for x in F.LOG}['Good']['why']), ('Later', 'good', True))
SAYS.update(good=None, later=None); ok('nobody is right: None', F.best('road', AB), None)
fresh(); F._ask = lambda *a, **k: None; ok('Produck does not answer: None', F.best('road', AB), None); ok('and that is not kept', F.FOUND, {})
ok('the log says so', [(x['service'], x['state']) for x in F.LOG], [("Produck's search", 'failed')])
n_asked = []; F._ask = lambda *a, **k: n_asked.append(a); F.best('road', AB); ok('no new search during the pause', n_asked, [])
F._down.clear(); F._ask = ask; F.best('road', AB); ok('after the pause it is found, and the old failure is gone', [x['service'] for x in F.LOG if x['service'] == "Produck's search"], [])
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
for name, body in (('empty', {}), ('no way', {'paths': []}), ('a list', []), ('words', {'paths': 'x'}), ('no number', way(1, 1) and {'paths': [dict(way(1, 1)['paths'][0], distance=None)]}), ('no word about ferries', way(160, 2.5, details={})), ('a part without its kind', way(160, 2.5, details={'road_environment': [[0, 0, 'road']]})), ('no line', way(160, 2.5, points=''))): ok(f'unreadable: {name}', F._read_road(body), None)
ends = dict(km=160, ferry=0, hours=2.5, ends=((28.65, 77.23), (26.0, 77.67))); ok('ends far from a road', 'within 15 km' in F._check_road(ends, AB)); ok('too fast', 'cannot be right' in F._check_road(dict(ends, hours=.2, ends=AB), AB))
# the lookup is slow: one search for all who ask, and nobody waits long
def slow(goal, provider=None, timeout=6): time.sleep(.3); return ask(goal, provider)
import threading
SAYS['good'] = way(160, 2.5); fresh(); F._ask = slow; F._busy.clear(); threading.Thread(target=lambda: F.look('road', 15)).start(); time.sleep(.05)
F.WAIT, t0 = .1, time.time(); ok('the bill does not wait for a slow lookup', (F.look('road', .1), time.time() - t0 < .25), ([], True))
ok('and gets the services when they are there', (F.best('road', AB, 'Delhi to Mathura') or {}).get('service') if F.look('road', 5) else 'none', 'Good')
ok('all of them together searched once', len([x for x in asked if x[1] is None]), len(F.NEEDS['road']['goals'])); F._ask = ask
ok('the log names the way', [x['why'] for x in F.LOG if x['state'] == 'chosen'][0].startswith('Delhi to Mathura: 160 km by road'))
fresh(); F._busy.clear(); F._ask = slow; F.WAIT, F.SECONDS = 4, 1.3  # the lookup takes .6 seconds
ok('a slow lookup does not use up the time for the question', (F.best('road', AB) or {}).get('service'), 'Good'); F.SECONDS, F._ask = 7, ask
# in the bill: the found service, then our own choice, then nothing
import io, json, os, tempfile, urllib.request
os.environ['TRIPBILL'] = 'live'; real = urllib.request.urlopen; net = []
OSRM = json.dumps({'routes': [dict(distance=147000, duration=9000, legs=[dict(steps=[dict(mode='driving', distance=147000)])])], 'waypoints': [dict(distance=5), dict(distance=9)]}).encode()
urllib.request.urlopen = lambda r, timeout=0: net.append(r.full_url) or io.BytesIO(OSRM)
SAYS['good'] = way(160, 2.5); fresh(); r = S.road(*AB); ok('the found service gives the distance, OSRM is not asked', (r, net), (dict(km=160, ferry=0, hours=2.5, service='Good'), []))
SAYS.update(good=None, later=None); r = S.road(*AB); ok('else OSRM', (r['km'], r['service'], len(net)), (147, 'OpenStreetMap roads', 1))
ok('and it is not called a discovery', [x['state'] for x in F.LOG if x['service'] == 'OpenStreetMap roads'], ['fallback'])
SAYS['good'] = way(160, 2.5); ok('one failure does not lose the service: the next trip has it again', S.road(*AB)['service'], 'Good'); SAYS['good'] = None
def down(r, timeout=0): raise OSError
urllib.request.urlopen = down; ok('nobody answers: None', S.road(*AB), None); urllib.request.urlopen = real
SAYS['good'] = way(160, 2.5); os.environ['TRIPBILL'] = 'saved'; S.SAVED = Path(tempfile.mkdtemp()); called.clear(); asked.clear(); ok('saved answers call nobody', (S.road(*AB), called, asked), (None, [], [])); os.environ['TRIPBILL'] = 'live'
fresh(); F._ask = lambda *a, **k: {'providers': [{'title': 'no id'}]}; ok('a reply in another shape', (F.best('road', AB), [x['why'] for x in F.LOG]), (None, ['the reply could not be read'])); F._ask = ask
# the last list, when the search is down
fresh(); SAYS['good'] = way(160, 2.5); F.look('road', 5); F.FOUND.clear(); F.LOG.clear(); called.clear(); F._ask = lambda *a, **k: None
r = F.best('road', AB, 'Delhi to Mathura'); log = {x['service']: x for x in F.LOG}
ok('search down: the earlier list, still tried and checked now', (r['service'], 'liar' in called, log['Good']['state']), ('Good', True, 'chosen')); ok('the log says that the list is an earlier one', 'its list from' in log["Produck's search"]['why'])
F.LOG.clear(); ok('also during the pause', F.best('road', AB)['service'], 'Good')
for name, text in (('too old', json.dumps({'road': [time.time() - 8 * 86400, [dict(id='good:get:/route', name='Good', takes={})]]})), ('broken', '{x'), ('another shape', json.dumps({'road': [time.time(), ['good']]}))):
    fresh(); F.LISTS.write_text(text); ok(f'a list that is {name} is not used', F.best('road', AB), None)
F._ask = ask
# the exchange rate: two services with different request shapes must agree
B, Q, Y = (dict(name=x, type='string') for x in ('base', 'quote', 'symbol'))
WORLD = {'euro': [dict(route('euro:get:/rates', []), auth_policy='public'), route('euro:get:/rate/{base}/{quote}', [B, Q])], 'desk': [route('desk:get:/exchange_rate', [Y])], 'shares': [route('shares:get:/price', [Y])]}
today, sent = time.strftime('%Y-%m-%d'), []
SAYS = {'euro': dict(rate=93.57, date=today), 'desk': dict(rate=93.63, timestamp=time.time())}
S.RATES = Path(tempfile.mkdtemp()) / 'x' / 'rates.json'  # not the real one
direct = 'frankfurter:get:/rate/{base}/{quote}'
def once(id, args, timeout): sent.append((id, args)); return {'rate': 90.0} if id == direct else SAYS[id.split(':')[0]]
S.once = once
def rates(**k):
    SAYS.update(dict(euro=dict(rate=93.57, date=today), desk=dict(rate=93.63, timestamp=time.time())), **k); fresh(); F.look('rate', 5); sent.clear()
    r = S.rate('USD'); return r, {x['service']: x['state'] for x in F.LOG}, any(x[0] == direct for x in sent)
why = lambda name: {x['service']: x for x in F.LOG}[name]['why']
ok('they agree', rates(), (93.57, dict(Shares='refused', Euro='chosen', Desk='chosen'), False)); ok('the log says so on both', ('Desk agrees: 93.63' in why('Euro'), 'Euro agrees: 93.57' in why('Desk')), (True, True))
ok('each gets its own shape', sorted(sent, key=str), [('desk:get:/exchange_rate', {'query': {'symbol': 'USD/INR'}}), ('euro:get:/rate/{base}/{quote}', {'path_params': {'base': 'USD', 'quote': 'INR'}})])
r, l, d = rates(desk=dict(rate=95.0, timestamp=time.time())); ok('more than 1% apart: our own choice', (r, l['Euro'], l['Desk'], l['Frankfurter']), (90.0, 'failed', 'failed', 'fallback'))
r, l, d = rates(euro=None); ok('one is down: the other counts, and we say so', (r, d, 'only one answered' in why('Desk')), (93.63, False, True))
ok('an old rate is refused', rates(euro=dict(rate=80, date='2020-01-01'))[0], 93.63)
r, l, d = rates(euro=None, desk=None); ok('nobody answers: our own choice', (r, l['Frankfurter']), (90.0, 'fallback'))
fresh(); F._busy.clear(); F._ask = slow; t0 = time.time(); r = S.rate('USD'); ok('the list is not there yet: nobody waits for it', (r, time.time() - t0 < .25), (90.0, True)); F._busy['rate'].join(); F._ask = ask
# nobody answers at all: the last good rate, when it is not too old
def none(id, args, timeout): return None
S.once = none; fresh(); day = lambda n: time.strftime('%Y-%m-%d', time.localtime(time.time() - n * 86400))
ok('the last good rate, with its day', (S.rate('USD'), S.RATE_FROM, F.LOG[-1]['state'], day(0) in F.LOG[-1]['why']), (90.0, {'USD': day(0)}, 'fallback', True))
ok('another currency has none', S.rate('EUR'), None)
for n_, want in ((7, 88.0), (9, None), (-2, None)): S.RATES.write_text(json.dumps({'USD': [88.0, day(n_)]})); ok(f'{n_} days old', S.rate('USD'), want)
S.RATES.write_text('{broken'); ok('a broken file: None, no crash', S.rate('USD'), None)
S.once = once; ok('a new answer repairs the file and clears the old day', (S.rate('USD'), S.RATE_FROM, json.loads(S.RATES.read_text())), (90.0, {}, {'USD': [90.0, day(0)]}))
for name, body in (('empty', {}), ('a list', []), ('no date', dict(rate=5)), ('words', dict(rate='x', date=today))): ok(f'unreadable rate: {name}', F._read_rate(body), None)
# a famous place: the main article, with a position
WORLD = {'pages': [route('pages:get:/page/html/{title}', [dict(name='title', type='string')], 'public'), route('pages:get:/page/summary/{title}', [dict(name='title', type='string')], 'public')], 'firms': [route('firms:get:/records', [], 'public')]}
ART = dict(type='standard', title='Machu Picchu', description='Inca citadel in Peru', coordinates=dict(lat=-13.16, lon=-72.54)); SAYS, sent = {'pages': ART}, []
def once(id, args, timeout): sent.append((id, args)); return SAYS['pages']
S.once = once; fresh(); urllib.request.urlopen = down
ok('a famous place', S.famous('machu picchu'), dict(name='Machu Picchu', what='Inca citadel in Peru', lat=-13.16, lon=-72.54, service='Pages')); ok('asked once, for data', sent, [('pages:get:/page/summary/{title}', {'path_params': {'title': 'machu_picchu'}})])
for name, body in (('a person', dict(ART, coordinates=None)), ('several meanings', dict(ART, type='disambiguation')), ('no position', {'type': 'standard', 'title': 'Dinner'}), ('off the map', dict(ART, coordinates=dict(lat=95, lon=5))), ('a list', []), ('refused', None)):
    SAYS['pages'] = body; ok(f'no place: {name}', S.famous('x'), None)
urllib.request.urlopen = lambda r, timeout=0: net.append(r.full_url) or io.BytesIO(json.dumps(ART).encode()); net.clear()
ok('the service refuses: asked directly', (S.famous('Machu Picchu')['service'], net, {x['service']: x['state'] for x in F.LOG}['Wikipedia']), ('Wikipedia', ['https://en.wikipedia.org/api/rest_v1/page/summary/Machu_Picchu'], 'fallback')); urllib.request.urlopen = real
src = (Path(__file__).parent.parent / 'tripbill' / 'find.py').read_text().split('"""', 2)[2].lower()
ok('no service is named in the code', [w for w in ('graphhopper', 'exa:', 'tavily', 'osrm', 'mapbox', 'frankfurter', 'twelve', 'wikipedia') if w in src], [])
print(f'find tests: {n[0] - len(bad)} of {n[0]} passed'); sys.exit(bool(bad))
