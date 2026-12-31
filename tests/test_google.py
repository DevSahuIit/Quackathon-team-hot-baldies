"""python3 tests/test_google.py : Google Flights as an extra source, offline. The rows are written like those of a real page read on 31 December 2026."""
import datetime as D, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import bill as B, fares as F, fit, loop, services as S
bad, DAY = [], D.date(2027, 1, 14)


def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)


def row(a, b, air, stop, rs, frm='DEL', to='GOX', day='Thu, Jan 14'):
    return f'\n- {a}\n{a}\xa0on\xa0{day}\n–\xa0{b}\n{b}\xa0on\xa0{day}\n\n\n{air}\n\n\n2 hr 45 min\n\n\n{frm}\nOne Airport\n\n–\n{to}\nOther Airport\n\n\n\n{stop}\n\n154 kg CO2e\n\n₹{rs}\n\nDeparture{day}\n\n₹{rs}\n'


HEAD = '## Search results\n\nCheapest\nfrom ₹7,785\n\n### Top flights\n'
ROWS = row('5:35 AM', '8:20 AM', 'Air India Express', 'Nonstop', '7,785') + row('2:30 PM', '5:10 PM', 'Akasa Air', 'Nonstop', '8,219') + row('1:40 PM', '9:25 PM', 'IndiGo', '1 stop', '7,195')
PAGE = HEAD + ROWS + '\n### Price insights\n\nPrices are currently low\n' + ROWS
URL = 'https://www.google.com/travel/flights?q=one%20way'
a, fl, level = F.google_table(PAGE, 'Delhi', 'Goa', DAY)
ok('every flight once', [x['rs'] for x in a] == [7785, 8219, 7195])
ok('times only of flights without a stop', [(f['leaves'], f['lands'], f['rs']) for f in fl] == [('05:35', '08:20', 7785), ('14:30', '17:10', 8219)])
ok('low, typical or high', level == 'low')
ok('another day is refused', not F.google_table(PAGE, 'Delhi', 'Goa', D.date(2027, 1, 15))[0])
ok('the other way is refused', not F.google_table(PAGE, 'Goa', 'Delhi', DAY)[0])
ok('another city is refused', not F.google_table(PAGE, 'Mumbai', 'Goa', DAY)[0])
ok('a wrong weekday is refused', not F.google_table(PAGE.replace('Thu', 'Fri'), 'Delhi', 'Goa', DAY)[0])
ok('a round trip is refused', not F.google_table('Round trip\n' + PAGE, 'Delhi', 'Goa', DAY)[0])
ok('no price, no row', not F.google_table(HEAD + ROWS.replace('₹', '$'), 'Delhi', 'Goa', DAY)[0])
c = F.choose([(URL, PAGE)], 'Delhi', 'Goa', DAY, 90)
ok('one seller, live, the cheapest first', (c['sellers'], c['likely'], c['live'], c['level']) == (1, 7195, True, 'low'))
ok('the words say it', 'Google Flights says prices for this day are low now' in B.deal(c))
back = [dict(f, frm='GOX', to='DEL') for f in fl]
p = fit.pick({'out': fl, 'back': back}, 'usual', False, {'GOX': 34})
ok('best value names a real flight with its price', p and p['out']['rs'] in (7785, 8219) and ' of ' not in p['out']['name'])

# an extra source: nothing changes when it fails or is slow
CAL = [('https://www.ixigo.com/delhi-goa-flights', 'Delhi to Goa ' + ' '.join(f'{d} Jan ₹{8000 + d}' for d in range(2, 31)))]
S.exa, S.tavily = lambda *a, **k: CAL, lambda *a, **k: CAL
free = threading.Event()


def run(google):
    S.google = google; loop.NOW.clear()
    with ThreadPoolExecutor(9) as pool:
        t = time.time(); r = loop.flight(('Delhi', 'Goa', DAY), lambda: 90, pool.submit); spent = time.time() - t; free.set()
    return r, spent


loop.LIMIT = .5
(pages0, whole0, _), _ = run(lambda *a: [])
(pages1, whole1, _), _ = run(lambda *a: None)
free.clear(); (pages2, whole2, _), spent = run(lambda *a: free.wait(5) and None)
ok('a failed page changes nothing', pages0 == pages1 and whole0 and whole1)
ok('a slow page changes nothing and is not waited for', pages0 == pages2 and whole2 and spent < 2)
(pages3, _, steps), _ = run(lambda *a: [(URL, PAGE)])
ok('with the page there is one seller more', F.choose(pages3, 'Delhi', 'Goa', DAY, 90)['sellers'] == 2)
print(len(bad), 'wrong'); sys.exit(bool(bad))
