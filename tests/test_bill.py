"""python3 tests/test_bill.py : the bill and the gate with made-up services, offline. Uses BILLS-like and CHANGES cases."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
import bad_inputs as B, gate
from tripbill import bill, services as S
from tripbill import services as _s; _s.famous = lambda name: None; _s.road = lambda a, b: None  # offline: no map service
down, asked, bad = set(), [], []
def pages(kind, q):
    asked.append(kind)
    if kind in down: return None
    if kind == 'room':
        return [('https://www.expedia.co.in/Calangute-Hotels', ' '.join(f'The price is ₹{4000 + i:,} ₹{round((4000 + i) * 1.05):,} total includes taxes & fees {d} Jan - {d + 1} Jan 2027' for i, d in enumerate(range(7, 21))))]
    a, b = ('goa', 'delhi') if q.lower().startswith('goa') else ('delhi', 'goa')
    return [(f'https://www.ixigo.com/{a}-{b}-flights', ' '.join(f'{d} Jan ₹{8000 + d:,}' for d in range(7, 21)))]
S.exa = lambda q, n=5, chars=0, domains=None: pages('room' if 'hotel' in q else 'fare', q)
S.google = lambda frm, to, day: []  # no live page in a test
S.tavily = lambda q, n=8, domains=None: pages('room' if 'hotel' in q else 'fare', q)
S.rate = lambda c: 90.0
S.locate = lambda p: (15.54, 73.75)
def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)
T = dict(frm='Delhi', to='Goa', go='2027-01-08', back='2027-01-12', people=2)
b = bill.make(**T); ok('a full bill passes', not gate.check(b, 5))
asked.clear(); c = bill.make(**{**T, 'people': 3}); ok('3 people asks nothing', not asked and not gate.check_change(b, c, 0))
for i in ('ride_there', 'food', 'room'):
    d = bill.make(**{**T, 'people': 3}); next(l for l in d['lines'] if l['id'] == i)['likely'] = 1
    ok(f'the gate sees a wrong {i}', gate.check_change(b, d, 0))
asked.clear(); bill.make(**{**T, 'go': '2027-01-15', 'back': '2027-01-19'}); ok('a week later asks for both fares and the room', asked.count('fare') == 12 and asked.count('room') == 4)
asked.clear(); bill.make(**{**T, 'back': '2027-01-13'}); ok('one more night asks for the way back and the room', asked.count('fare') == 6 and asked.count('room') == 4)
for k in ('room', 'fare'):
    bill.MEMO.clear(); down.add(k); m = bill.make(**T); ok(f'{k} missing: the gate fails', gate.check(m, 5) and m['missing'])
    down.clear(); asked.clear(); m = bill.make(**T); ok(f'{k} is asked again after a failure', set(asked) == {k} and not m['missing'])
d = bill.make(**{**T, 'people': 3}); d['total']['likely'] = 1; ok('the gate sees a wrong total for 3', gate.check_change(b, d, 0))
d = bill.make(**{**T, 'people': 3}); d['lines'][0]['high'] += 500; ok('the gate sees a wrong high for 3', gate.check_change(b, d, 0))
from tripbill import rooms as R
day, today = D.date.fromisoformat, D.date(2026, 12, 31)
def stay(go, back, price, place='Goa', url='https://x.in/Goa-Hotels', first=None):
    t, x = [], day(first or go)
    while x < day(back):
        y = x + D.timedelta(1); p = price(x); t.append(f'price is ₹{p:,} ₹{round(p * 1.05):,} total includes taxes & fees {x.day} {x:%b} {x.year} - {y.day} {y:%b} {y.year}'); x = y
    return R.choose([(url, ' '.join(t))], day(go), day(back), today, (place,))
ok('a trip that starts at New Year keeps its later nights', stay('2027-01-05', '2027-01-12', lambda x: 7000 if x <= day('2027-01-05') else 3000)['likely'] == 3000)
ok('a trip that runs into Christmas keeps those nights', stay('2027-12-19', '2027-12-27', lambda x: 3000 if x < day('2027-12-20') else 7000)['likely'] == 7000)
ok('a New Year price nearby is left out', stay('2027-01-08', '2027-01-12', lambda x: 7000 if x <= day('2027-01-05') else 3000, first='2027-01-02')['high'] == 3000)
ok('Visakhapatnam is not Patna', stay('2027-01-08', '2027-01-12', lambda x: 3000, 'Patna', 'https://x.in/Visakhapatnam-Hotels') is None)
bill.MEMO.clear(); m = bill.make('Goa', 'Mumbai', '2027-01-08', '2027-01-12', 2); ok('a trip without fares does not crash', 'flight_out' in m['missing'])
print('bill tests:', 'all passed' if not bad else f'{len(bad)} failed'); sys.exit(bool(bad))
