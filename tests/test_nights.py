"""python3 tests/test_nights.py : hotels for exactly the nights, with made-up answers, offline."""
import datetime as D, os, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
os.environ['TRIPBILL'] = 'saved'
from tripbill import apps, bill as B, nights as N, services as S
bad = []


def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)


S.exa = S.tavily = lambda *a, **k: []
go = D.date.today() + D.timedelta(40); back = go + D.timedelta(3); asked = []
H = {'a': ('Good Stay', 4000, 12000, 4.4, 22.72, 75.86), 'b': ('Cheap Stay', 1500, 4500, 4.1, 22.72, 75.86), 'c': ('Grand Stay', 9000, 27000, 4.7, 22.72, 75.86), 'd': ('Odd Sum', 2000, 9000, 4.5, 22.72, 75.86), 'e': ('Far Stay', 2000, 6000, 4.5, 28.6, 77.2), 'f': ('Bad Stay', 1200, 3600, 2.9, 22.72, 75.86)}


def run(tool, args, seconds=9):
    if not tool.startswith('SERPAPI'): return None
    asked.append(args)
    if 'property_token' not in args: return dict(properties=[dict(name=H[k][0], property_token=k) for k in ('cde' if args['min_price'] == 7500 else 'bf' if 'sort_by' in args else 'a')])
    n, night, total, r, lat, lon = H[args['property_token']]
    return dict(property_details=dict(name=n, overall_rating=r, rate_per_night=dict(extracted_lowest=night), total_rate=dict(extracted_lowest=total), gps_coordinates=dict(latitude=lat, longitude=lon)))


apps.run = run
B.make('Delhi', 'Indore', go, back, 2); ok('nothing is asked while it is off', not asked)
B.MEMO.clear(); apps.ON[0] = True
room = lambda style: next(l for l in B.make('Delhi', 'Indore', go, back, 2, style=style)['lines'] if l['id'] == 'room')
l = room('usual'); ok('a hotel with its name and the price for the nights', l['name'].startswith('Cheap Stay, 3 nights') and l['likely'] == l['high'] == 4500 and l['label'] == 'calculated' and l['nearby'] is None and '₹4,500 for 3 nights' in l['quote'])
ok('it says where the rating is from, and that the tax is added', '8.2 out of 10 on Google' in l['note'] and 'we add it' in l['note'])
k = len(asked); ok('the cheapest', room('saving')['name'].startswith('Cheap Stay')); ok('comfort', room('comfort')['name'].startswith('Grand Stay')); ok('asked once for all kinds', len(asked) == k)
names = [h['name'] for h in B.make('Delhi', 'Indore', go, back, 2)['hotels']['all']]; ok('no price that does not add up, and no other city', not {'Odd Sum', 'Far Stay'} & set(names))
apps.run = lambda *a: None; B.MEMO.clear(); ok('no answer: the bill stands', B.make('Delhi', 'Indore', go, back, 2)['lines'])
import json
full = json.dumps(dict(day='x', itineraries=[dict(a=dict(b=[1, 2]), n=i) for i in range(5)]))
ok('a whole answer', len(apps.whole(full)['itineraries']) == 5 and 'cut' not in apps.whole(full))
ok('an answer that was cut keeps its complete entries', [r['n'] for r in apps.whole(full[:-20] + '\n[Produck cut this result at 50,000 characters.]')['itineraries']] == [0, 1, 2, 3])
try: apps.whole(full[:-20]); ok('broken without the mark is no answer', False)
except ValueError: pass
print(len(bad), 'wrong'); sys.exit(bool(bad))
