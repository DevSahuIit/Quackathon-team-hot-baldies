"""python3 tests/test_prices.py : the cheapest seller, a price that is too good, and the usual price of the season. Made-up pages."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import fares as F
bad, n = [], [0]
def ok(name, got, want=True):
    n[0] += 1
    if got != want: bad.append(name); print('FAIL', name, '| wanted', want, '| got', got)
W = D.date.today() + D.timedelta(30)
def page(seller, price, days=range(-20, 21)): return (f'https://www.{seller}.com/flights/delhi-goa', 'Delhi to Goa flights ' + ' '.join(f'{W + D.timedelta(k):%-d %b} ₹{price(k):,}' for k in days))
flat = lambda v, here=None: lambda k: here if k == 0 and here else v
c = F.choose([page('ixigo', flat(8000, 9000)), page('makemytrip', flat(8200, 8300)), page('cleartrip', flat(8500, 9900))], 'Delhi', 'Goa', W, 90)
ok('the cheapest seller counts', (c['likely'], c['low'], c['high'], c['offers'][0]['seller'], 'makemytrip' in c['url'], '8,300' in c['quote']), (8300, 8300, 9900, 'makemytrip.com', True, True))
ok('one row for each seller, cheapest first', [(o['seller'], o['rs']) for o in c['offers']], [('makemytrip.com', 8300), ('ixigo.com', 9000), ('cleartrip.com', 9900)])
s = c['season']; ok('the usual price is the middle of the daily lows', (s['usual'], s['here'], s['days']), (8000, 8300, 41)); ok('a cheaper day close by', (s['near']['rs'], 0 < abs((D.date.fromisoformat(s['near']['day']) - W).days) <= 3), (8000, True))
c = F.choose([page('ixigo', flat(8000, 1999)), page('makemytrip', flat(8200, 8300))], 'Delhi', 'Goa', W, 90)
ok('one seller far below all others and every usual day is not believed', (c['likely'], c['doubt']['rs'], c['doubt']['seller']), (8300, 1999, 'ixigo.com'))
c = F.choose([page('ixigo', flat(8000, 5000)), page('makemytrip', flat(5100, 8300))], 'Delhi', 'Goa', W, 90)
ok('a low price that is usual on this route is believed', (c['likely'], c['doubt']), (5000, None))
c = F.choose([page('ixigo', flat(8000), range(-4, 5))], 'Delhi', 'Goa', W, 90); ok('too few days: nothing is called usual', (c['likely'], c['season']), (8000, None))
c = F.choose([page('ixigo', flat(8000), range(2, 30))], 'Delhi', 'Goa', W, 90); ok('no fare for the day: the nearest day, and it says so', (c['exact'], c['day'], c['season']['here']), (False, str(W + D.timedelta(2)), None))
ok('days far away do not count as this season', F.season([page('ixigo', flat(8000), range(25, 60))], 'Delhi', 'Goa', W), None)
from tripbill import bill as B, hotels as H
f = dict(likely=8256, high=9438, sellers=3, url='https://www.makemytrip.com/x', season=dict(usual=7453, here=8825, near=dict(day='2027-01-09', rs=7185)))
d = B.deal(f); ok('the deal names seller, usual fare and a cheaper day', ('8,256 a person at MakeMyTrip' in d, 'usual fare on this route in these weeks is ₹7,453, so this is a dear day' in d, 'On 9 January: ₹7,185' in d, 'best' in d.lower()), (True, True, True, False))
d = B.deal(dict(f, likely=9169, chosen=dict(rs=9169, url='https://exa.ai/x'), offers=[dict(rs=8256, url=f['url'])])); ok('a chosen flight is not called the cheapest', (d.startswith('This flight: ₹9,169'), 'Cheapest we found: ₹8,256 a person at MakeMyTrip' in d), (True, True))
ok('no season: nothing is said about the usual fare', 'usual' in B.deal(dict(f, season=None)), False)
hotel = lambda name, rs, day, rating, town='Calangute': dict(name=name, rs=rs, day=day, rating=rating, away=None, url=f'https://www.expedia.co.in/{town}-Hotels-{name}.h1.Hotel-Information')
go, back = D.date(2027, 1, 8), D.date(2027, 1, 12)
pick = lambda *hs, style='saving': (H.room(list(hs), (1000, 7500), go, back, ('Calangute',), style=style)[0] or {}).get('name')
at = lambda h, km: dict(h, away=dict(km=km, minutes=5, by='walk'))
near_good, far_cheap = at(hotel('A', 3300, '2027-01-09', 8.5), .5), at(hotel('B', 3000, '2027-01-09', 7.2), 4)
ok('best value: a little more for a better and closer room', (pick(near_good, far_cheap, style='usual'), pick(near_good, far_cheap), pick(dict(near_good, rs=7000), far_cheap, style='usual')), ('A', 'B', 'B'))
ok('luxury: the best rated', pick(near_good, far_cheap, at(hotel('C', 7000, '2027-01-09', 9.1), 2), style='luxury'), 'C')
ok('the deal says what the cheapest saves', '₹300 a night less, rated 7.2' in B.room_deal(near_good, far_cheap, 'Baga Beach'))
ok('the cheapest rated hotel on the nights', pick(hotel('A', 3000, '2027-01-09', 8), hotel('B', 2500, '2027-01-11', 7.2), hotel('C', 1500, '2027-01-09', 6.2), hotel('D', 1200, '2027-01-09', None)), 'B')
ok('a price on the nights goes before a cheaper one from another day', pick(hotel('A', 3000, '2027-01-09', 8), hotel('B', 2000, '2027-01-05', 8)), 'A')
ok('at most a week away', (pick(hotel('A', 3000, '2027-01-18', 8)), pick(hotel('A', 3000, '2027-01-20', 8))), ('A', None))
ok('a hotel in another town is not taken', pick(hotel('A', 3000, '2027-01-09', 8, 'Panjim')), None)
L = [B.line('flight_out', 'must pay', 'F', (100, 100, 150), 'found', '', []), B.line('room', 'must pay', 'R', (50, 60, 70), 'calculated', '', []), B.line('food', 'daily spending', 'Food', (10, 20, 30), 'assumed', '', [])]
b = B.add_up(dict(lines=L, missing=[], budget=dict(amount=170)))
ok('our estimates are never in the total', (b['total']['likely'], b['plan']['likely'], b['covers']), (160, 20, 'one flight and room'))
ok('a budget must hold both', (b['budget']['fits'], b['budget']['rest'], b['budget']['left']), (False, 10, -10))
from tripbill import choices as C
def fake(style):  # three trips: cheapest and best value are the same one, comfort is dearer
    rs, name = {'usual': (3000, 'A'), 'saving': (3000, 'A'), 'comfort': (9000, 'Z')}[style]
    return dict(trip=dict(to='Goa', near=None, go='2027-01-08'), missing=[], total=dict(likely=rs), plan=dict(likely=500), hotels=dict(sight='Baga Beach', all=[dict(hotel('A', rs, '2027-01-09', 8), url=name)]),
                lines=[dict(id='room', name=f'{name}, 4 nights', source=name, likely=rs), dict(id='flight_out', likely=100)])
rows = C.choices(fake, 5000)
ok('the order and the names', [(r['style'], r['name']) for r in rows], [('usual', 'best value'), ('saving', 'cheapest'), ('comfort', 'comfort'), ('luxury', 'luxury')])
ok('the same trip is said to be the same', [r['same_as'] for r in rows], [None, 'usual', None, None])
ok('what fits, with our estimate counted', [(r['fits'], r['over']) for r in rows], [(True, 0), (True, 0), (False, 4500), (None, None)])
ok('luxury has no price and starts no search', (rows[3]['total'], rows[3]['why']), (None, 'needs one more search'))
def no_room(style):  # the cheapest trip has only a guessed room, so its total holds no room
    b = fake(style)
    if style == 'saving': b['total'], b['lines'][0] = dict(likely=100), dict(b['lines'][0], label='assumed')
    return b
ok('a total without a room is never offered as the cheapest', [(r['total'], r['why']) for r in C.choices(no_room, 5000)][1], (None, 'no dated room price found'))
wide = lambda *hs: (H.room(list(hs), (1000, 7500), go, back, ('Calangute',), reach=(21,))[0] or {}).get('name')
ok('up to three weeks away when it is asked for', (wide(hotel('A', 3000, '2027-01-25', 8)), wide(hotel('A', 3000, '2027-02-10', 8))), ('A', None))
ok('without a budget nothing is judged', [r['fits'] for r in C.choices(fake)], [None] * 4)
from tripbill import bill as B_
ok('room tax: 5% up to 7,500, also for a cheap room, then 18%', [B_.room_tax(x) for x in (900, 7500, 7501)] == [.05, .05, .18])
ok('its page is one of the government, with the words', all('pib.gov.in' in u and q for u, d, q in B_.GST.values()))
print(f'price tests: {n[0] - len(bad)} of {n[0]} passed'); sys.exit(bool(bad))
