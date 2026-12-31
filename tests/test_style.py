"""python3 tests/test_style.py : travel styles, offline, with made-up services."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import bill, talk as T, services as S
from tripbill import services as _s; _s.famous = lambda name: None; _s.road = lambda a, b: None  # offline: no map service
C=[('i am a business person','business'),
     ("I'm a comfort first type person",'comfort'),
     ("it's a business trip",'business'),
     ('we travel for work','business'),
     ('i have a conference there','business'),
     ('work trip','business'),
     ('comfortable trip please','comfort'),
     ('honeymoon','comfort'),
     ('we want a nice hotel','comfort'),
     ('luxury','luxury'),
     ('cheap trip','saving'),
     ('budget hotel','saving'),
     ('backpacking with 2 friends','saving'),
     ('save money','saving'),
     ('normal trip','usual'),
     ('not a business trip','usual'),
     ("it's not luxury",'usual'),
     ('no luxury','usual'),
     ("i don't want a luxury hotel",'usual'),
('budget 80000',None),
     ('what if we are 3?',None),
     ('is there anything cheaper?',None),
     ('my business partner and me',None),
     ('business class',None),
     ('i work in delhi',None),
     ('one more night',None),
     ('without insurance',None),
     ('for work class',None),
     ('what if comfort?','comfort'),
     ('business','business'),
     ('comfort first','comfort'),
     ('cheapest','saving'),
     ('as cheap as possible','saving'),
     ('i travel with my parents',None),
     ('make it more comfortable','comfort'),
     ('less comfort','saving')]
bad, asked = [(s, w, T.read_style(s)) for s, w in C if T.read_style(s) != w], []


def pages(q):
    asked.append(q)
    if 'hotel' in q:
        return [('https://www.expedia.co.in/Calangute-Hotels', ' '.join(f'The price is ₹{p:,} ₹{round(p * 1.05):,} total includes taxes & fees {d} Jan - {d + 1} Jan 2027' for p in (2000, 3000, 5000, 7000, 9000, 11000, 15000) for d in range(8, 12)))]
    a, b = ('goa', 'delhi') if q.lower().startswith('goa') else ('delhi', 'goa')
    return [(f'https://www.ixigo.com/{a}-{b}-flights', ' '.join(f'{d} Jan ₹{8000 + d:,}' for d in range(7, 21)))]


S.exa = lambda q, n=5, chars=0, domains=None: pages(q)
S.google = lambda frm, to, day: []  # no live page in a test
S.tavily = lambda q, n=8, domains=None: pages(q)
S.rate, S.locate = lambda c: 90.0, lambda p, near=None: (15.54, 73.75)
b = {s: bill.make('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2, style=s) for s in bill.STYLES}
USUAL = {'low': 40440, 'likely': 48840, 'high': 61440}  # flights 16016 and 16024, room 4 x 4000, tax 800: only prices with a source
def ok(name, x):
    if not x: bad.append(name)
ok('saving < usual < comfort', b['saving']['total']['likely'] < b['usual']['total']['likely'] < b['comfort']['total']['likely'])
ok('a bill without a style is the usual one', bill.make('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2)['total'] == b['usual']['total'] == USUAL)
ok('business: a room each', b['business']['trip']['rooms'] == 2 and b['usual']['trip']['rooms'] == 1)
ok('low <= likely <= high', all(l['low'] <= l['likely'] <= l['high'] for x in b.values() for l in x['lines'] if l['likely'] is not None))
ok('every room is in its class', all(bill.STYLES[s]['band'][0] <= next(l for l in x['lines'] if l['id'] == 'room')['likely'] / 4 / x['trip']['rooms'] <= bill.STYLES[s]['band'][1] for s, x in b.items()))
bill.MEMO.clear(); asked.clear(); bill.make('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2); n = len(asked)
[bill.make('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2, style=s) for s in bill.STYLES if s != 'luxury']
ok('changing the style asks nothing', len(asked) == n)
bill.make('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2, style='luxury'); ok('luxury asks once more', len(asked) == n + 1)
bill.make('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2, style='luxury'); ok('and then remembers', len(asked) == n + 1)
ok('the person decides over the style', next(l for l in bill.make('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2, choice={'activities': True}, style='business')['lines'] if l['id'] == 'activities')['included'])
N = [('hotel near baga', 'Baga'), ('i am okay with a hotel close to anjuna even if it is expensive', 'Anjuna'), ('a hotel close by my location even if they are expensive', ''),
     ('stay near panjim and an elder with us', 'Panjim'), ('hotel near the beach', ''), ('what if we are 3?', None), ('i live near delhi', None), ('hotel near my office', ''), ('cheap hotel', None)]
E = [('an elder with us', True), ('i travel with my old parents', True), ('with my grandmother', True), ('no elder', False), ('senior citizen', True), ('what if we are 3?', None), ('my elder brother comes', None), ('she cannot walk much', True)]
bad += [(s, w, T.read_near(s)) for s, w in N if T.read_near(s) != w] + [(s, w, T.read_elder(s)) for s, w in E if T.read_elder(s) != w]

# the hotel near a place: Baga has rooms, Anjuna has none, Pune is too far away, Nowhere is not found
S.locate = lambda p, near=None: {'Calangute': (15.54, 73.75), 'Baga': (15.56, 73.75), 'Anjuna': (15.58, 73.74), 'Pune': (18.5, 73.9)}.get(p)
fake = S.exa
def near_pages(q, *a, **k):
    if 'hotel' in q and 'Anjuna' in q: asked.append(q); return []
    return [(u.replace('Calangute', 'Baga') if 'Baga' in q else u, t.replace('₹9,000', '₹18,000').replace('₹9,450', '₹18,900') if 'Baga' in q else t) for u, t in pages(q)]
S.exa = S.tavily = near_pages
bill.MEMO.clear(); st = T.start(D.date(2026, 12, 31))
def tell(s): return T.say(st, s)
def room(r): return next(l for l in r['bill']['lines'] if l['id'] == 'room')
for s in ("I'm planning Goa", '8 to 12 January', '2'): r = tell(s)
was = r['bill']['total']['likely']
r = tell('90000'); ok('a budget is understood at any question', r['bill']['budget']['amount'] == 90000)
r = tell('a hotel near Baga even if it is expensive'); ok('the room is in Baga', 'Baga' in room(r)['name'] and r['bill']['trip']['near'] == 'Baga' and 'Baga' in room(r)['source']); ok('dearer rooms count too', room(r)['high'] > 7500 * 4)
r = tell('a hotel near Pune'); ok('too far away: nothing changes', 'could not find Pune' in r['text'] and 'Baga' in room(r)['name'])
r = tell('a hotel near Nowhere'); ok('unknown place: nothing changes', 'could not find Nowhere' in r['text'])
r = tell('a hotel near Anjuna'); ok('no rooms there: back to the usual area, and it says so', 'no room prices near Anjuna' in r['text'] and 'Calangute' in room(r)['name'] and not r['bill']['missing'])
r = tell('a hotel near my location'); ok('asks for a name', 'Near which place' in r['text'])
r = tell('Saving trip'); ok('a style is not a place', r['bill']['trip']['style'] == 'saving' and 'could not find' not in r['text'])
tell('usual trip'); tell('a hotel near my location'); r = tell('One more night'); ok('nor is a night', 'could not find' not in r['text']); tell('8 to 12 January'); tell('a hotel near my location')
r = tell('Baga'); ok('a bare name answers it', r['bill']['trip']['near'] == 'Baga')
tell('comfort trip'); r = tell('usual trip'); ok('near a place, a new style still takes the dearer rooms', room(r)['high'] > 7500 * 4 and '20,000' in room(r)['note'])
r = tell('any area'); ok('any area: back to the usual one', r['bill']['trip']['near'] is None and 'Calangute' in room(r)['name'])
r = tell('an elder travels with us'); ok('elder: no metro, seats on', r['bill']['trip']['elder'] and next(l for l in r['bill']['lines'] if l['id'] == 'ride_home')['low'] == 1000 and next(l for l in r['bill']['lines'] if l['id'] == 'seats')['included'])
r = tell('we are okay with business class'); ok('business class is not priced', 'economy' in r['text'] and r['bill']['trip']['style'] == 'usual')
r = tell('budget 60000'); ok('over budget: it names a cheaper trip', 'saving trip would be about' in r['text'])
r = tell('budget 900000'); ok('money left: it names a better trip', 'comfort trip would also fit' in r['text'])
# no room of the comfort class anywhere: the idea for the budget must not search again and again
S.exa = S.tavily = lambda q, *a, **k: [(u, t.replace('₹9,000', '₹3,000').replace('₹9,450', '₹3,150')) for u, t in pages(q)]
bill.MEMO.clear(); tell('8 to 12 January'); asked.clear(); tell('budget 800000'); tell('budget 700000'); r = tell('what if we are 3?'); ok('an idea never searches', not asked and r['calls'] == 0)
# no rooms near the place and a service is down: falling back must not search the flights twice
def half(q, *a, **k):
    if 'hotel' not in q and 'calendar' not in q: return asked.append(q)
    return [] if 'Anjuna' in q else [(u, t.replace('8 Jan', '9 Jan').replace('12 Jan', '13 Jan')) for u, t in pages(q)]
S.exa = S.tavily = half; tell('usual trip'); bill.MEMO.clear(); asked.clear(); r = tell('a hotel near Anjuna'); once = [q for q in asked if 'flight' in q]
ok('falling back asks for the flights once', 'no room prices near Anjuna' in r['text'] and len(once) <= 12)
S.exa = S.tavily = near_pages; bill.MEMO.clear(); tell('a hotel near Baga'); r = tell('Back to 2 people, any area'); ok('two things in one sentence', r['bill']['trip']['people'] == 2 and r['bill']['trip']['near'] is None)
# many places share a name: exactly this name, closest to the trip
import importlib.util; call, S.call = S.call, lambda route, args, timeout=12: {'results': [dict(name=n, country_code='IN', latitude=y, longitude=x) for n, y, x in (('Bagaha', 27.1, 84.1), ('Bāga', 24.8, 79.4), ('Baga', 15.565, 73.755))]}
real_locate = importlib.util.spec_from_file_location('fresh', S.__file__); fresh = importlib.util.module_from_spec(real_locate); real_locate.loader.exec_module(fresh); fresh.call = S.call; S.call = call
ok('Baga in Goa, not in Bihar', fresh.locate('Baga', (15.54, 73.75)) == (15.565, 73.755) and fresh.locate('Xyz', (15.54, 73.75)) is None)
# which flight for whom: a small timetable, no prices
from tripbill import fit
F = lambda n, a, z, frm, to: dict(flight=n, airline='X', leaves=a, lands=z, takes='', frm=frm, to=to)
TT = dict(out=[F('early', '06:20', '08:40', 'DEL', 'GOX'), F('noon', '11:55', '14:30', 'DEL', 'GOI'), F('noon far', '11:55', '14:30', 'DEL', 'GOX'), F('night', '22:30', '01:05', 'DEL', 'GOI')],
          back=[F('dawn', '05:00', '07:30', 'GOI', 'DEL'), F('day', '15:00', '17:35', 'GOI', 'DEL'), F('evening', '17:55', '20:35', 'GOX', 'DEL')])
KM = {'GOI': 27, 'GOX': 34}
def two(*a): p = fit.pick(TT, *a, KM); return p and (p['out']['flight'], p['back']['flight'])
ok('elder: daytime, shorter drive, one airport', two('usual', True) == ('noon', 'day'))
ok('business: there in the morning, back in the evening', two('business', False) == ('early', 'evening'))
ok('comfort: daytime', two('comfort', False) == ('noon', 'day'))
ok('usual and saving: no pick', two('usual', False) is None and two('saving', False) is None)
ok('no timetable, no pick', fit.pick(dict(out=[], back=TT['back']), 'comfort', False, KM) is None)
only = fit.pick(dict(out=TT['out'][3:], back=TT['back'][:1]), 'comfort', False, KM); ok('a bad flight is not praised', any('lands late' in w for w in only['out']['why']) and any('leaves early' in w for w in only['back']['why']))
r = tell('comfort trip'); ok('no timetable: it says so', 'no timetable' in r['text'])
print('style tests: ' + ('all passed' if not bad else f'failed: {bad}'))
sys.exit(bool(bad))
