"""The newest price counts first, and when a service does not answer, its last good answer comes back with its day. Nobody is called."""
import datetime as D, json, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from tripbill import apps, fares as F, services as S
bad = 0
def ok(what, good):
    global bad
    if not good: bad += 1; print('WRONG', what)

today = D.date.today(); ago = lambda n: str(today - D.timedelta(n)); want = today + D.timedelta(20)
real = F.read_once
def prices(rows):
    """rows: seller, rupees, days old or None"""
    S.DATED.clear(); S.DATED.update({f'https://{s}/x': ago(n) for s, _, n in rows if n is not None}); by = {f'https://{s}/x': rs for s, rs, _ in rows}
    F.read_once = lambda u, t, a, b, w: [dict(rs=by[u], day=w, airport=None, quote='q', seen=None, by_address=False)]
    return F.choose([(u, '') for u in by], 'Delhi', 'Goa', want, None)

r = prices([('a.com', 5000, 9), ('b.com', 5600, 0), ('c.com', 5300, 2)])
ok('today comes first, also when an older one is cheaper', (r['likely'], r['fresh'], r['low']) == (5600, 'price of today', 5000))
r = prices([('a.com', 5000, 9), ('c.com', 5300, 2), ('d.com', 5200, 3)]); ok('then the last three days, the cheapest of them', (r['likely'], r['fresh']) == (5200, 'price from 3 days ago'))
r = prices([('a.com', 5000, 9), ('d.com', 5200, None)]); ok('then what there is', (r['likely'], r['fresh']) == (5000, 'price from 9 days ago'))
r = prices([('a.com', 5000, None)]); ok('a page without a day says nothing', r['likely'] == 5000 and r['fresh'] == '')
ok('an old page has its date', prices([('a.com', 5000, 20)])['fresh'].startswith('page of '))
ok('every seller has its age', [o['fresh'] for o in prices([('a.com', 5000, 1), ('b.com', 5600, 0)])['offers']] == ['price from yesterday', 'price of today'])
F.read_once = real

with tempfile.TemporaryDirectory() as d:
    S.LAST, S.SAVED, S.mode = pathlib.Path(d) / 'last', pathlib.Path(d) / 'saved', lambda: 'live'
    S.remember('a.json', dict(answer=1)); ok('nothing is kept in a test', not S.LAST.exists())
    S.REMEMBER[0] = True; S.remember('a.json', dict(answer={'n': 1})); ok('kept', S.last('a.json') == ({'n': 1}, str(today)))
    args = dict(origin='DEL', destination='GOI', departure_date=str(want), market='IN', adults=1); file = apps._file('IGNAV_FLIGHTS_SEARCH_ONE_WAY_FARES', args)
    put = lambda n: (S.LAST / file.name).write_text(json.dumps(dict(at=ago(n) + ' 10:00', answer=dict(itineraries=[1]))))
    apps.ON[0] = True; apps.FAILED['ignav'] = (time.time(), True); put(3)
    ok('no credits: the answer of three days ago, with its day', apps.run('IGNAV_FLIGHTS_SEARCH_ONE_WAY_FARES', args) == dict(itineraries=[1], kept=ago(3)))
    put(15); ok('older than 14 days is not used', apps.run('IGNAV_FLIGHTS_SEARCH_ONE_WAY_FARES', args) is None)
    ok('broken file', (S.LAST / file.name).write_text('{') and S.last(file.name) == (None, None))
print(bad, 'wrong'); sys.exit(bool(bad))
