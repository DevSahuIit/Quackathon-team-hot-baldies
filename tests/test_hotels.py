"""python3 tests/test_hotels.py : the conversation and the choice of a hotel, offline, with made-up hotels."""
import datetime as D, re, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import bill, hotels as H, talk as T, services as S
from tripbill import services as _s; _s.famous = lambda name: None; _s.road = lambda a, b: None  # offline: no map service
TODAY, bad, asked = D.date(2026, 12, 31), [], []


def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)


def hotel(name, rs, rate, km, minutes, by, day=9, sight='Calangute Beach'):
    near = f"### What's nearby - {sight} {minutes} min {by} - {km} km - Market 3 min walk - 0.3 km ### Getting around - Dabolim Airport (GOI) 64 min drive"
    return (f"https://www.expedia.co.in/Calangute-Hotels-{name.replace(' ', '-')}.h{rs}.Hotel-Information",
            f"{name} Reviews # {name} Property class: 3 ## Reviews {rate} {rate} out of 10 See all 90 reviews The current price is ₹{rs:,} ₹{round(rs * 1.05):,} total includes taxes & fees {day} Jan - {day + 1} Jan 2027 {near}")


FIRST = [hotel('Sea Door', 6500, 8.4, 0.2, 2, 'walk'), hotel('Hill Farm', 3500, 7.8, 3.1, 8, 'drive', day=20), hotel('Bad Place', 1500, 4.1, 0.1, 1, 'walk'), hotel('Grand Bay', 14000, 9.2, 0.4, 5, 'walk'),
         ('https://www.expedia.co.in/Calangute-Hotels.d6051080.Travel-Guide-Hotels', ' '.join(f'The price is ₹{p:,} ₹{round(p * 1.05):,} total includes taxes & fees {d} Jan - {d + 1} Jan 2027' for p in (3000, 5000, 6000, 8000, 9500, 12000) for d in (8, 9)))]
MORE = [hotel('Far Palace', 9000, 8.8, 4.0, 10, 'drive')]


def pages(q):
    asked.append(q); S.CALLS.append(dict(service='test', ok=True, status=200, why=None))
    if "what's nearby" in q: return MORE
    if 'hotel' in q: return FIRST
    a, b = ('goa', 'delhi') if q.lower().startswith('goa') else ('delhi', 'goa')
    return [(f'https://www.ixigo.com/{a}-{b}-flights', ' '.join(f'{d} Jan ₹{8000 + d:,}' for d in range(7, 21)))]


S.exa = lambda q, n=5, chars=0, domains=None: pages(q)
S.google = lambda frm, to, day: []  # no live page in a test
S.tavily = lambda q, n=8, domains=None: pages(q)
S.rate, S.locate = lambda c: 90.0, lambda p, near=None: (15.54, 73.75)

read = H.read(FIRST, TODAY)
ok('all four are read', [h['name'] for h in read] == ['Bad Place', 'Hill Farm', 'Sea Door', 'Grand Bay'])
ok('facts', (read[2]['rs'], read[2]['rating'], read[2]['near']['Calangute Beach']) == (6500, 8.4, dict(minutes=2, by='walk', km=0.2)))
ok('a hotel without a dated price is left out', H.read([(FIRST[0][0], FIRST[0][1].replace('9 Jan - 10 Jan 2027', ''))], TODAY) == [])
ok('a list of hotels is not a hotel', H.read([('https://www.expedia.co.in/Calangute-Hotels.d1.Travel-Guide', FIRST[0][1])], TODAY) == [])
sight, all_ = H.measure(read); two = H.two(all_, (1000, 7500))
ok('close against cheap', sight == 'Calangute Beach' and [h['name'] for h in two[:2]] == ['Sea Door', 'Hill Farm'] and two[2] == 'saves')
ok('one hotel is no choice', H.two(all_[:1], (1000, 7500)) is None)


# cards on a list page
def card(name, rs, rate, n, day, area='Calangute', tax=1.05):
    said = f'{rate} out of 10, Good, ({n} reviews) {rate}/10 Good ({n} reviews) ' if rate else ''
    return f'### 1. {name} {name} Property class: 3.0 {area} {said}"Nice" Asha The price is ₹{rs:,} ₹{round(rs * tax):,} total includes taxes & fees {day} Jan - {day + 1} Jan 2027 {name} '
LIST, GO = 'https://www.expedia.co.in/Calangute-Hotels.d6051080.Travel-Guide-Hotels', D.date(2027, 1, 9)
def on_list(*c, more=(), go=GO): return {h['name']: h for h in H.read([(LIST, '# Calangute Hotels ' + ''.join(c)), *more], TODAY, go)}
got = on_list(card('Palm Inn', 3000, 8.2, 40, 9), card('One Fan', 2000, '10.0', 2, 9, 'Baga'), card('No Stars', 2500, None, 0, 10))
ok('cards of a list are hotels', set(got) == {'Palm Inn', 'One Fan', 'No Stars'} and (got['Palm Inn']['rs'], got['Palm Inn']['rating'], got['Palm Inn']['area']) == (3000, 8.2, 'Calangute'))
ok('two guests are not a rating', got['One Fan']['rating'] is None and got['No Stars']['rating'] is None)
ok('without distances they stay in the list', [h['away'] for h in H.measure(list(got.values()))[1]] == [None] * 3 and H.measure(list(got.values()), 'Fort Aguada')[1] == [])
gap = '### 2. Sold Out Inn Sold Out Inn Property class: 3.0 Calangute 9.0 out of 10, Wonderful, (90 reviews) Palm Inn '
ok('a hotel without a price does not take the price of the next one', set(on_list(gap, card('Palm Inn', 3000, 8.2, 40, 9))) == {'Palm Inn'})
ok('two prices in one card: not clear, so left out', on_list(card('Palm Inn', 3000, 8.2, 40, 9) + 'The price is ₹4,000 ₹4,200 total includes taxes & fees 9 Jan - 10 Jan 2027') == {})
ok('a hostel is not a room', on_list(card('Sea Hostel', 1500, 8.2, 40, 9)) == {})
pick = lambda *c: H.room(H.measure(list(on_list(*c, go=D.date(2027, 1, 14)).values()))[1], (1000, 7500), D.date(2027, 1, 14), D.date(2027, 1, 17), ('Calangute',), reach=(0, 21))[0]['name']
ok('no price on the nights: the best value within three weeks, not the closest day', pick(card('Dear Close', 7380, 8.4, 50, 11), card('Good Value', 5200, 9.4, 50, 24)) == 'Good Value')
ok('the price on the nights is in the bill', pick(card('On Time', 5800, '8.0', 50, 14), card('Two Early', 3300, '8.0', 50, 12)) == 'On Time')
from tripbill import world as W
HILL = (27.04, 88.26)
def kept(place, spot, *c): return [h['name'] for h in H.read(H.local([(LIST.replace('Calangute', place), f'# {place} Hotels ' + ''.join(c))], place, spot, lambda n: W.towns(n, 'IN')), TODAY, GO)]
ok('a hotel in another town is not in the list, a district and a near town are', kept('Darjeeling', HILL, card('Hill Inn', 3000, 8.2, 40, 9, 'Darjeeling'), card('Spa Casino', 3100, 8.2, 40, 9, 'Gangtok'), card('Tea House', 3200, 8.2, 40, 9, 'Kurseong'), card('Mall House', 3300, 8.2, 40, 9, 'Chowrasta')) == ['Hill Inn', 'Mall House'])
ok('Vrindavan is near Mathura', kept('Mathura', W.spot('Mathura', 'IN'), card('Temple Inn', 3000, 8.2, 40, 9, 'Vrindavan')) == ['Temple Inn'])
ok('Dwarka is a part of Delhi, not the town in Gujarat', kept('Delhi', (28.65, 77.22), card('Metro Inn', 3000, 8.2, 40, 9, 'Dwarka'), card('Circle Inn', 3100, 8.2, 40, 9, 'Connaught Place')) == ['Metro Inn', 'Circle Inn'])
ok('a page that mixes two far places: unknown names go too', kept('Srinagar', (34.08, 74.80), card('Lake Inn', 3000, 8.2, 40, 9, 'Srinagar'), card('Ganga Inn', 3100, 8.2, 40, 9, 'Rishikesh'), card('Bridge Inn', 3200, 8.2, 40, 9, 'Lakshman Jhula')) == ['Lake Inn'])
far = lambda n, rs, r: dict(name=n, rs=rs, rating=r, away=None, day='2027-01-09', url=LIST, area='Candolim')
ok('no distances: the hotel in the bill, and one that saves', [h['name'] for h in H.two([far('A', 5000, 8.0), far('B', 3000, 7.5), far('C', 4000, 9.0)], (1000, 7500), 'A')[:2]] == ['A', 'B'] and H.two([far('A', 5000, 8.0), far('B', 3000, None)], (1000, 7500), 'A') is None)
ok('"the closer one" without distances does not crash', T.read_hotel('the closer one', None, [far('A', 5000, 8.0), dict(far('B', 3000, 7.5), away=dict(km=2, minutes=5, by='walk'))], 'hotel')['name'] == 'B' and T._far(far('A', 1, 8), 'x') == 'in Candolim, distance not given')
own = hotel('Palm Inn', 3600, 8.4, 0.5, 6, 'walk', day=14)
both = on_list(card('Palm Inn', 3000, 8.2, 40, 9), more=[own])['Palm Inn']
ok('same hotel on both: the closer price with its own link, the distance of its page', (both['rs'], both['url'], both['rating']) == (3000, LIST, 8.4) and both['near']['Calangute Beach']['km'] == 0.5)
suite = own[1].replace('## Reviews 8.4', '### Pool Suite 10.0 10.0 out of 10 Exceptional 1 review ## Reviews 8.4')
ok('the rating is that of the hotel, not of one room type', H.read([(own[0], suite)], TODAY)[0]['rating'] == 8.4)
ok('only a room type is rated: no rating', H.read([(own[0], suite.replace('## Reviews 8.4 8.4 out of 10 See all 90 reviews', ''))], TODAY)[0]['rating'] is None)
bare = (own[0], own[1].replace(' See all 90 reviews', ''))
ok('without the number of guests: no rating, or the one of a list that has the number', (H.read([bare], TODAY)[0]['rating'], on_list(card('Palm Inn', 3000, 8.2, 40, 9), more=[bare])['Palm Inn']['rating'], on_list(card('Palm Inn', 3000, 8.2, 4, 9), more=[bare])['Palm Inn']['rating']) == (None, 8.2, None))
ok('from few guests: no rating', H.read([(own[0], own[1].replace('all 90', 'all 4'))], TODAY)[0]['rating'] is None)


def talk(*says):
    bill.MEMO.clear(); asked.clear(); st, r = T.start(TODAY), None
    for x in says: r = T.say(st, x)
    return st, r


def room(r): return next(l for l in r['bill']['lines'] if l['id'] == 'room')


st, r = talk("I'm planning Goa"); ok('it starts friendly, with a bill', r['text'].startswith("Cool, let's plan Goa.") and r['bill']['total']['likely'] > 0 and r['question'] == 'budget')
r = T.say(st, 'not sure yet'); ok('no budget is a good answer, then the kind of trip with prices', r['question'] == 'aim' and 'best value' in r['text'] and 'comfort' in r['text'])
r = T.say(st, 'not sure'); ok('no kind: the default, then the dates', r['question'] == 'dates' and r['bill']['trip']['style'] == 'usual')
r = T.say(st, '8 to 12 January'); ok('it repeats what it heard', r['text'].startswith('Got it: 8 January to 12 January') and r['question'] == 'people')
r = T.say(st, 'family'); ok('family: how many?', 'How many' in r['text'] and r['question'] == 'people')
r = T.say(st, '4'); ok('family: is an elder with you?', r['question'] == 'elder' and r['bill']['trip']['people'] == 4)
r = T.say(st, 'yes'); ok('elder counted, then the wishes', r['bill']['trip']['elder'] and r['question'] == 'wish')
r = T.say(st, 'no'); ok('no wish: two hotels', r['question'] == 'hotel')
st, r = talk("I'm planning Goa", '500000', 'within the budget I am aiming for comfort', '8 to 12 January', '4', 'no'); ok('the most comfort that fits', r['bill']['trip']['style'] == 'comfort' and r['bill']['budget']['fits'] and r['question'] == 'hotel')
st, r = talk("I'm planning Goa", '100000', 'both', '8 to 12 January', 'a couple', 'no')
ok('a couple is not asked about an elder', 'elder' not in st['asked'])
ok('a smaller budget gives a simpler trip', r['bill']['trip']['style'] == 'usual' and r['bill']['budget']['fits'])
before = len(asked); ok('two hotels, both facts and the saving', r['question'] == 'hotel' and len(r['pair']) == 2 and 'km from Calangute Beach' in r['text'] and 'whole trip costs ₹' in r['text'])
less = int(re.search(r'whole trip costs ₹([\d,]+) less', r['text'])[1].replace(',', '')); names = r['pair']
import copy
one, two_ = copy.deepcopy(st), copy.deepcopy(st)
a, b = T.say(one, names[0]), T.say(two_, 'the cheaper one')
ok('the saving is the difference of the two whole bills', a['bill']['total']['likely'] - b['bill']['total']['likely'] == less)
ok('taking a hotel asks nothing', len(asked) == before and a['calls'] == b['calls'] == 0)
ok('the cheaper one is the cheaper one', room(b)['name'].startswith('Hill Farm') and b['bill']['trip']['hotel'] == 'Hill Farm')
ok('a price from another day says so', room(b)['nearby'] == '2027-01-20' and '20 January' in b['text'] and room(b)['high'] > room(b)['likely'])
ok('the closer one', T.say(copy.deepcopy(st), 'the closer one')['bill']['trip']['hotel'] == names[0])
r = T.say(copy.deepcopy(st), 'no preference'); ok('no preference keeps the middle price', r['bill']['trip']['hotel'] is None and r['text'])
r = T.say(two_, 'what if we go a week later?'); ok('a week later keeps the hotel and says the price is from another day', r['bill']['trip']['hotel'] is not None and 'its price is from' in r['text'])
r = T.say(one, 'sort hotels by rating'); ok('sorting', r['sort'] == 'rating' and r['text'].index('Grand Bay') < r['text'].index('Sea Door'))
r = T.say(one, 'take Grand Bay'); ok('any hotel by name', r['bill']['trip']['hotel'] == 'Grand Bay')
r = T.say(one, 'another hotel'); ok('another hotel asks again', r['question'] == 'hotel')
st, r = talk('Delhi to Goa 8 to 12 January, 2 people, budget 80000'); ok('everything in one sentence: no question', r['question'] is None and not any("what's nearby" in q for q in asked))
st, r = talk("I'm planning Goa", 'no', 'comfort', '8 to 12 January', '2', 'no'); ok('comfort: one more search finds the second hotel', sum("what's nearby" in q for q in asked) == 1 and set(r['pair']) == {'Grand Bay', 'Far Palace'})
ok('replies stay short', len(re.findall(r'[.?!](?: |$)', re.sub(r'\d\.\d', '', r['text']))) <= 8)
T.say(st, r['pair'][0]); r = T.say(st, 'cheaper hotel'); ok('a cheaper hotel: the list by price', r['text'].startswith('Hotels by price: ') and r['sort'] == 'price')
PEOPLE = [('plan a 3 night goa trip for 3 from delhi, 8 january', 3), ('goa for two', 2), ('goa for 4, 8 january', 4), ('goa for 3 nights', None), ('goa for 8 to 12 january', None), ('goa for 8 january', None), ('budget for 2 lakh', None), ('go for one more night', None), ('for 80000', None), ('for 1,20,000', None)]
for x, n in PEOPLE: ok(('people', x, T.read_people(x, None)), T.read_people(x, None) == n)
ELDERS = [('what if my grandmother does not come?', False), ('my grandmother is not coming', False), ('grandma stays home', False), ('without my grandmother', False), ("my grandmother isn't coming", False), ('my grandmother comes', True), ('my grandmother cannot walk much', True), ('with my grandmother, not on a business trip', True)]
for x, n in ELDERS[:-1]: ok(('elder', x), T.read_elder(x) == n)
ok('Baga beach is Baga', T.read_near('the hotel should be close to baga beach') == 'Baga' and T.read_near('hotel near the beach') == '')
st, r = talk("I'm planning Goa", 'no', 'low price', '8 to 12 January', 'family of 4', 'yes, my mother', 'no'); n = r['bill']['trip']['people']
r = T.say(st, 'what if my grandmother does not come?'); ok('the elder stays home: asks how many', not r['bill']['trip']['elder'] and r['question'] == 'people' and 'How many are you now?' in r['text'])
r = T.say(st, '3'); ok('and takes the answer', r['bill']['trip']['people'] == 3)
st, r = talk("I'm planning Goa", 'no', 'comfort', '8 to 12 January', '2', 'no'); r = T.say(st, 'ok'); ok('ok to two hotels asks which', 'first or the second' in r['text'] and r['question'] == 'hotel' and len(r['pair']) == 2)
r = T.say(st, 'the first'); ok('the first', r['bill']['trip']['hotel'] == r['bill']['trip']['hotel'] and r['bill']['trip']['hotel'] is not None)
r = T.say(st, 'cancel the hotel'); ok('cancel the hotel', r['bill']['trip']['hotel'] is None and 'the room is chosen again' in r['text'])
T.say(st, 'no preference'); r = T.say(st, 'actually low price'); ok('low price later', r['bill']['trip']['style'] == 'saving')
st, r = talk("I'm planning Goa", '3 lakh', 'both', '8 to 12 January', '2', 'no'); r = T.say(st, 'Grand Bay')
dear, low = r['bill']['total']['likely'], bill.make('Delhi', 'Goa', D.date(2027, 1, 8), D.date(2027, 1, 12), 2, None, {}, 'saving', same_flights=True)
low = low['total']['likely'] + low['plan']['likely']; dear += r['bill']['plan']['likely']  # a budget must hold both
ok('the dear hotel is really dearer', r['bill']['trip']['hotel'] and dear > low + 2000)
r = T.say(st, f'budget {low + 1000}'); ok('a lower budget drops the hotel and says so', r['bill']['trip']['hotel'] is None and r['bill']['budget']['fits'] and 'Grand Bay does not fit, so I dropped it' in r['text'] and 'Even a saving' not in r['text'])
st, r = talk("I'm planning Goa", '3 lakh', 'both', '8 to 12 January', '2', 'no'); T.say(st, 'Grand Bay'); r = T.say(st, 'budget 10000')
ok('when nothing fits the hotel stays', r['bill']['trip']['hotel'] is not None and 'Even a saving trip does not fit' in r['text'])
st, r = talk("I'm planning Goa", 'no', 'low price'); r = T.say(st, 'for 80000'); ok('for 80000 while asked for the dates', st['trip']['budget'] == 80000)
B4 = ("Goa 8 to 12 January, 3 friends, low price",)
for x, n in (('25000 each', 75000), ('25k per person', 75000), ('around 70000', 70000), ('70,000 max', 70000), ('no', None)):
    st, r = talk(*B4); ok(('budget question open', x), r['question'] == 'budget'); T.say(st, x); ok(('budget', x), st['trip']['budget'] == n)
st, r = talk(*B4); r = T.say(st, 'yes'); ok('yes to the budget question asks how much', r['text'].startswith('How much') and r['question'] == 'budget')
st, r = talk('business trip to Goa from Delhi 8 to 12 January'); ok('business: one person, said as assumed', r['bill']['trip']['people'] == 1 and '1 person' in r['text'])
st, r = talk('business trip to Goa from Delhi 8 to 12 January for 2 people'); ok('business: a number that was said stays', r['bill']['trip']['people'] == 2)
st, r = talk("I'm planning Goa", 'no', 'comfort', '8 to 12 January', '2', 'no'); T.say(st, 'Grand Bay'); r = T.say(st, 'one more night')
ok('one more night keeps the hotel', r['bill']['trip']['hotel'] is not None and 'You keep Grand Bay' in r['text'] and 'Grand Bay, 5 nights' in ' '.join(l['name'] for l in r['bill']['lines']))
r = T.say(st, '20 to 24 February'); ok('no price near the new nights: said', r['bill']['trip']['hotel'] is None and 'no price for Grand Bay' in r['text'])
GO3 = ("I'm planning Goa", 'no', 'comfort', '8 to 12 January', '4 people', 'no')
st, r = talk(*GO3); r = T.say(st, 'what if 2 friends drop out?'); ok('2 friends is not the second hotel', r['bill']['trip']['people'] == 2 and r['bill']['trip']['hotel'] is None)
st, r = talk(*GO3); r = T.say(st, 'budget 2 lakh'); ok('nor is a budget', st['trip']['budget'] == 200000 and r['bill']['trip']['hotel'] is None)
for x, i in (('2', 1), ('the second one', 1), ('1', 0), ('the first', 0), ('option 2', 1)):
    st, r = talk(*GO3); n = r['pair'][i]; r = T.say(st, x); ok(('pick', x), r['bill']['trip']['hotel'] == n)
ok('a honeymoon is two people', T.read_people('a honeymoon in goa', None) == 2)
TR = dict(go=D.date(2027, 1, 13), back=D.date(2027, 1, 16))
for x, go, back in (('what if i come back a day earlier?', 13, 15), ('return 2 days later', 13, 18), ('we leave a day later', 14, 16), ('what if we go a week later?', 20, 23), ('a day earlier', 12, 15)):
    ok(('dates', x), T.read_dates(x, TR, TODAY) == (D.date(2027, 1, go), D.date(2027, 1, back)))
from tripbill import rooms
for a, b, w in (('Dashashwamedh Ghat', 'Dasaswamedh ghat', True), ('Baga', 'Baga Beach', True), ('India Gate', 'India Gate', True), ('Jagdish Temple', 'Jagannath Temple', False), ('Assi Ghat', 'Hanuman Ghat', False), ('Lodhi Garden', 'Mughal Garden', False), ('Red Fort', 'Fort', False), ('', 'Fort', False)): ok(('same place', a, b), rooms.same(a, b) == w)
P3 = [hotel(f'Ghat View {i}', 3000 + 100 * i, 8, 0.4 + i, 5, 'walk', sight='Dasaswamedh ghat') for i in range(3)]; far = [hotel('Far', 2000, 8, 9.0, 20, 'drive', day=10, sight='Dasaswamedh ghat')]
room3 = lambda near, p=P3 + far: rooms.choose(p, D.date(2027, 1, 8), D.date(2027, 1, 12), TODAY, ('Dashashwamedh Ghat',), (1000, 20000), near)
ok('hotels that give the distance count, a far one does not', room3(None) is None and room3('Dashashwamedh Ghat')['n'] == 3)
D9, D8 = D.date(2027, 1, 9), D.date(2027, 1, 8)
ok('a New Year price does not count for a later trip', H.read([hotel('Party', 9000, 8, 1, 9, 'walk', day=2)], TODAY, D8) == [] and len(H.read([hotel('Party', 9000, 8, 1, 9, 'walk', day=2)], TODAY, D.date(2027, 1, 2))) == 1)
ok('nor a price a month away', H.read([hotel('Late', 9000, 8, 1, 9, 'walk', day=30)], TODAY, D8) == [])
usual = (LIST, ' '.join(f'The price is ₹{p:,} ₹{round(p * 1.05):,} total includes taxes & fees {d} Jan - {d + 1} Jan 2027' for p in (2500, 3000, 3200, 3500, 4000, 4500) for d in (14, 15)))
def bill_room(*h):
    global FIRST, MORE
    keep, FIRST, MORE = (FIRST, MORE), [*h, usual], []; bill.MEMO.clear()
    try: return room(dict(bill=bill.make('Delhi', 'Goa', D.date(2027, 1, 14), D.date(2027, 1, 17), 2)))['name']
    finally: FIRST, MORE = keep; bill.MEMO.clear()
good, dear, cheap = hotel('Good Value', 5200, 9.4, 1, 9, 'walk', day=27), hotel('Dear Close', 7380, 8.4, 1, 9, 'walk', day=11), hotel('Cheap Close', 4000, 8.4, 1, 9, 'walk', day=11)
ok('a closer day is no reason for a dearer room', bill_room(good, dear).startswith('Good Value'))  # Mathura, 31 December: 7,380 instead of 5,200
ok('a cheaper room of a closer day still wins over a dear one from far away', bill_room(good, cheap).startswith('Cheap Close'))
print('hotel tests: ' + ('all passed' if not bad else f'{len(bad)} failed'))
sys.exit(bool(bad))
