"""python3 tests/test_freeter.py : the lowest price, offline."""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import freeter as F
from tripbill import services as _s; _s.famous = lambda name: None; _s.road = lambda a, b: None  # offline: no map service
bad = []
def ok(name, a, b=True):
    if a != b: bad.append(name); print('FAIL', name, '| wanted', b, '| got', a)
ok('the fares worked out by hand', [F.fare(k) for k in (500, 1000, 1500, 2174, 2201)], [335, 540, 690, 885, 895])
ok('a longer way never costs less', all(F.fare(k) <= F.fare(k + 20) for k in range(200, 3500, 20)))
rs = lambda v: f'₹{v}'
trip = lambda to, n=2, go='2027-01-08', elder=False: dict(trip={'from': 'Delhi', 'to': to, 'go': go, 'nights': 4, 'people': n, 'elder': elder}, total=dict(likely=86570), missing=[])
L, hours, known = F.cost(trip('Goa')['trip'])
ok('Goa', (L[0][1:], hours, known), ((1770, 1770, 1770), 40, True)); ok('low, likely, high in order', all(a <= b <= c for _, a, b, c in L))
total = sum(l[2] for l in L); t = F.say(trip('Goa'), rs)
ok('the sums', f'₹{total} a person' in t and f'₹{2 * total} for both of you' in t and f'₹{86570 - 2 * total} less' in t); ok('it stays honest', 'did not check if a berth' in t and 'Your bill stays' in t)
ok('no train to Leh', 'no direct sleeper train' in F.say(trip('Leh'), rs)); ok('not with an elder', 'would not do this' in F.say(trip('Goa', elder=True), rs))
ok('a guessed distance is said', 'distance I estimated' in F.say(trip('Udaipur'), rs))
print('freeter tests: ' + ('all passed' if not bad else f'{len(bad)} failed')); sys.exit(bool(bad))
