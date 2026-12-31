"""python3 tests/test_cheaper.py : "can we make it cheaper?", offline, with made-up pages."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import bill as B, cheaper as C, ground as G, services as S, talk as T
S.famous, S.road = lambda name: None, lambda a, b, name='': None
TODAY, bad, asked = D.date(2026, 12, 31), [], []
RAIL, HOTELS = True, True


def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)


def hotel(name, rs, rate, day): return (f"https://www.expedia.co.in/Calangute-Hotels-{name.replace(' ', '-')}.h{rs}.Hotel-Information",
    f"{name} Reviews # {name} Property class: 3 ## Reviews {rate} {rate} out of 10 See all 90 reviews The current price is ₹{rs:,} ₹{round(rs * 1.05):,} total includes taxes & fees {day} Jan - {day + 1} Jan 2027 ")


ROOMS = [hotel('Sea Door', 4000, 9.0, 14), hotel('Hill Farm', 2500, 7.6, 14)]
TRAIN = [('https://www.ixigo.com/by-train-rail/delhi-to-goa-by-train', 'Delhi to Goa trains 12345 Test Express 26h 10m SL₹700 WL 4 3A₹1800 AVL 9 2A₹2600'), ('https://www.confirmtkt.com/trains/delhi-to-goa-train-tickets', 'Delhi to Goa 12345 26h 10m 3A ₹1700 Tatkal 3A ₹2400')]
BUS = [('https://www.redbus.in/bus-tickets/delhi-to-goa', 'Delhi to Goa Bus. Tickets start at INR 1,500 and go up. 30h 00m')]


def pages(q):
    asked.append(q); S.CALLS.append(dict(service='test', ok=True, status=200, why=None)); low = q.lower()
    if 'train' in low: return TRAIN if RAIL else []
    if 'bus ' in low: return BUS if RAIL else []
    if 'hotel' in low and 'agra' in low: return [(u.replace('Calangute', 'Agra'), t) for u, t in ROOMS]
    if 'hotel' in low: return ROOMS if HOTELS and 'january' in low else []
    if 'january' not in low and 'calendar' not in low: return []
    a, b = ('goa', 'delhi') if low.startswith('goa') else ('delhi', 'goa')
    price = lambda d: 5000 if d in (15, 18) else 7000 + 10 * d
    return [(f'https://www.{s}.com/{a}-{b}-flights', ' '.join(f'{d} Jan ₹{price(d):,}' for d in range(2, 31))) for s in ('ixigo', 'makemytrip')]


S.exa = lambda q, n=5, chars=0, domains=None: pages(q)
S.google = lambda frm, to, day: []  # no live page in a test
S.tavily = lambda q, n=8, domains=None: pages(q)
S.rate, S.locate = lambda c: 90.0, lambda p, near=None: (15.54, 73.75)


def talk(*lines):
    B.MEMO.clear(); B.LAST.clear(); st = T.start(TODAY)
    for x in lines: r = T.say(st, x)
    return st, r


GO = ('Goa from Delhi 14 to 17 January for 2 people, budget 90000',)
st, r = talk(*GO); was = r['bill']; ok('nothing is offered before it is asked', r['cheaper'] == [])
n = len(asked); r = T.say(st, 'is there a way we can make it cheaper?'); o = r['cheaper']
ok('it offers ways', r['question'] == 'cheaper' and 2 <= len(o) <= 5)
ok('only the train and the bus are searched', len(asked) - n == 2)
ok('every way costs less, and says how much', all(x['saves'] > 0 and x['total'] == was['total']['likely'] - x['saves'] for x in o))
ok('the bill has not changed', r['bill']['total'] == was['total'])
ok('a train or bus says the hours and that the fare has no date', all('hours each way' in x['note'] and 'without a date' in x['note'] and 'day of travel each way' in x['note'] for x in o if 'train' in x['label'] or 'bus' in x['label']) and any('train' in x['label'] or 'bus' in x['label'] for x in o))
for i, x in enumerate(o):  # a press sends say: the bill is then the one that was promised
    st, r = talk(*GO, 'make it cheaper'); r = T.say(st, r['cheaper'][i]['say'])
    ok(('taken', x['label']), r['bill']['total']['likely'] == x['total'] and r['question'] is None and r['cheaper'] == [])
    ok(('undo', x['label']), T.say(st, 'undo')['bill']['total'] == was['total'])
st, r = talk(*GO, 'make it cheaper'); days = [x for x in r['cheaper'] if '15 January to 18 January' in x['label']]
ok('the cheap days close by are found', days and days[0]['saves'] >= 0)
r = T.say(st, 'by train'); L = {l['id']: l for l in r['bill']['lines']}
ok('train: two found lines, no flight, no airport bag', {'ride_out_train', 'ride_back_train'} <= set(L) and not {'flight_out', 'bag', 'booking', 'seats'} & set(L) and L['ride_out_train']['label'] == 'found' and L['ride_out_train']['quote'] in TRAIN[0][1])
ok('the dearest site counts for a train', L['ride_out_train']['likely'] == 3600 and L['ride_out_train']['low'] == 3400)
ok('the train line says what is not known', 'without a date' in L['ride_out_train']['name'] and 'not checked' in L['ride_out_train']['note'] and 'station' in L['ride_there']['name'] and L['ride_there']['label'] == 'assumed')
ok('the total says train', r['bill']['covers'].startswith('train'))
r = T.say(st, 'by plane'); ok('back to the plane', any(l['id'] == 'flight_out' for l in r['bill']['lines']))
# again and again
st, r = talk(*GO); seen, last = [], None
for i in range(9):
    n = len(asked); r = T.say(st, 'cheaper' if i else 'can we make it cheaper?')
    ok(('never the same way twice', i), not set(x['label'] for x in r['cheaper']) & set(seen)); seen += [x['label'] for x in r['cheaper']]
    ok(('it always answers', i), 'did not understand' not in r['text'] and 'not sure what you mean' not in r['text'] and all(x['saves'] > 0 for x in r['cheaper']))
ok('at the end it searches another month, and says so', 'so I searched' in r['text'] and 'I found no full price' in r['text'] and len(asked) > n)
ok('a trip without a room price is never a saving', r['cheaper'] == [])
r = T.say(st, 'what if we are 3?'); ok('after another change it starts again', T.say(st, 'cheaper')['cheaper'] != [])
st, r = talk(*GO, 'the train'); ok('"the train" is enough', r['bill']['trip']['ground']['kind'] == 'train')
# a near place, by car: the car is only our estimate, so the train is compared with it
S.locate = lambda p, near=None: (27.49, 77.67) if 'mathura' in p.lower() else (28.61, 77.21)
TRAIN += [('https://www.ixigo.com/by-train-rail/delhi-to-agra-by-train', 'Delhi to Agra 12345 3h 00m 3A₹500 SL₹200')]
st, r = talk('Agra from Delhi 14 to 16 January for 2 people, budget 60000'); 
if r['bill'] and r['bill']['trip']['road'] and not r['bill']['missing']:
    a = r['bill']; r = T.say(st, 'make it cheaper'); x = [x for x in r['cheaper'] if 'train' in x['label']]
    ok('by car: the train is offered against our car estimate', x and x[0]['saves'] > 0 and 'our own estimate for the car' in x[0]['note'])
else: ok(('Agra goes by road', r['text']), False)
# the faults found on 1 January: what is offered is what the bill then says, and each saving is its own
st, r = talk(*GO); hotel_ = C.room(r['bill'])['name'].rsplit(',', 1)[0]; r = T.say(st, 'make it cheaper')
ok('another hotel is always named as one', all(o['hotel'] and o['hotel']['name'] == hotel_ for o in st['offers'] if 'style' not in o['apply']))
o = next(o for o in st['offers'] if 'go' in o['apply'] and 'style' not in o['apply']); r = T.say(st, o['say'])
ok('other days keep the hotel that was offered', C.room(r['bill'])['name'].startswith(hotel_) and r['bill']['total']['likely'] == o['total'])
st, r = talk(GO[0].replace(', budget', ' by bus, budget')); ok('by bus in the first message', r['bill']['trip']['ground'] and 'no date' in next(l['name'] for l in r['bill']['lines'] if l['id'] == 'ride_out_bus'))
for q in ('fly instead', 'flight again', 'go back to the flight', 'no bus', 'by plane'):
    st, r = talk(*GO, 'by bus'); r = T.say(st, q); ok(('back to the plane', q), any(l['id'] == 'flight_out' for l in r['bill']['lines']))
st, r = talk(*GO, 'make it cheaper'); n = [x['label'] for x in r['cheaper']]; T.say(st, 'the first one'); r = T.say(st, 'undo'); ok('undo brings the ways back', [x['label'] for x in r['cheaper']] == n)
st, r = talk(*GO, 'take the train'); ok('take the train says hours and no date', 'about 26 hours' in r['text'] and 'without a date' in r['text'])
st, r = talk(*GO, 'cheaper'); r = T.say(st, 'yes'); ok('yes to many: which one', r['text'].startswith('Which one, 1 to') and r['cheaper']); r = T.say(st, 'none of them'); ok('none of them', r['cheaper'] == [] and r['bill']['total'] == was['total'])
for q in ('too expensive', 'its costly', 'lower the cost', 'how can i save more', 'find me a better deal', 'cheaper flights?', 'bring it down', 'thoda sasta karo', 'isse sasta?'):
    st, r = talk(*GO); ok(('it starts the search', q), T.say(st, q)['cheaper'])
for q in ('not cheaper, better', 'cheaper hotel', 'cheapest', 'goa is too expensive'):
    st, r = talk(*GO); ok(('it does not start the search', q), not T.say(st, q)['cheaper'])
# nothing to offer
RAIL = False; st, r = talk('Goa from Delhi 15 to 18 January for 2 people, budget 90000, cheapest'); r = T.say(st, 'make it cheaper')
ok('no train page: no train is offered', not any('train' in x['label'] or 'bus' in x['label'] for x in r['cheaper']) and 'no train or bus fare from Delhi to Goa' in r['text'])
r = T.say(st, 'by train'); ok('and that is said', 'no train fare' in r['text'] and any(l['id'] == 'flight_out' for l in r['bill']['lines'])); RAIL = True
RAIL = False; B.MEMO.clear()
st = T.start(D.date(2026, 12, 29)); st['first'] = True
for line in ('Goa', 'from Delhi', '15 to 18 January', '2 people', '5000'): r = T.say(st, line)
ok('a budget that is far too small is said at once, without a question about the kind of trip', 'over your budget of ₹5,000' in r['text'] and r['question'] is None and st['trip']['style'] == 'saving')
RAIL = True; B.MEMO.clear(); r = T.say(st, 'make it cheaper'); RAIL = False; ok('then the closest plan, and what it takes', 'The closest I get to ₹5,000' in r['text'] and r['cheaper'][0]['gives'] and r['cheaper'][0]['total'] == r['bill']['total']['likely'] - sum(g['saves'] for g in r['cheaper'][0]['gives']))
r = T.say(st, '90000'); r = r if r['question'] == 'aim' else T.say(st, 'my budget is 90000'); ok('a new budget opens the kind of trip again', r['question'] == 'aim' and st['trip']['style'] == 'usual')
RAIL = True; B.MEMO.clear()
ok('another country: no train', G.fare('train', 'Delhi', 'Dubai', lambda k, f: f()) is None)
st, r = talk(*GO, 'make it cheaper'); r = T.say(st, 'no'); ok('no keeps the trip', r['bill']['total'] == was['total'] and r['question'] is None)
st, r = talk(*GO, 'make it cheaper'); r = T.say(st, 'what if we are 3?'); ok('something else is still understood', r['bill']['trip']['people'] == 3 and r['cheaper'] == [])
for q in ('can it be cheaper?', 'is there any way to make it cheaper then it is', 'cheaper', 'even cheaper please', 'how can we reduce the cost', 'any cheaper option?', 'can we save some money?', 'make it cheaper'): ok(('asked', q), T.CHEAPER.fullmatch(q))
for q in ('cheaper hotel', 'is jaipur cheaper', 'the cheapest', 'cheap trip', 'what if we are 3?', 'why is it so expensive?', 'which is cheaper, monday or friday?'): ok(('not this question', q), not T.CHEAPER.fullmatch(q))
ok('a page for another way does not count', G.read('train', [(TRAIN[0][0].replace('delhi-to-goa', 'goa-to-delhi'), 'Goa to Delhi 3A₹1800')], 'Delhi', 'Goa') == [])
ok('a Tatkal price is not the usual fare', G.read('train', [TRAIN[1]], 'Delhi', 'Goa')[0]['rs'] == 1700)
st, r = talk('Goa from Delhi 14 to 17 January for 2 people, budget 9000'); seen = [x['label'] for _ in range(5) for x in T.say(st, 'make it cheaper')['cheaper']]
ok('a budget far too small: the sleeper train is shown too, and nothing twice', any('leeper' in x for x in seen) and len(seen) == len(set(seen)))
for q, k in (('i need all the nights', 'nights'), ('we need the plane', 'way'), ('no train please', 'way'), ('only by plane', 'way'), ('my dates are a must', 'dates')): ok(('must stay', q), T.read_keep(q) == {k: True})
for q in ('i want 2 nights', 'i want a hotel near baga', 'the train', 'no early flight'): ok(('nothing is fixed', q), T.read_keep(q) == {})
for who, sleeps in (('3 people with my mother', False), ('3 people', True)):
    st, r = talk(f'Goa from Delhi 14 to 17 January, {who}, budget 9000'); r = T.say(st, 'make it cheaper'); ways = [str(o['apply'].get('by')) for o in st['offers']]
    for _ in range(3): r = T.say(st, 'cheaper'); ways += [str(o['apply'].get('by')) for o in st['offers']]
    ok(('a sleeper train without AC', who), ('sleeper' in ways) == sleeps and 'train' in ways + ['train'] * sleeps)
ok('a travel story is not a bus ticket', G.read('bus', [('https://dreamtripguide.com/delhi-to-goa-bus', 'Delhi to Goa. On average, prices range from ₹5,500. 2h 30m')], 'Delhi', 'Goa') == [] and G.read('bus', BUS, 'Delhi', 'Goa')[0]['rs'] == 1500)
# over the budget: a way, what it takes, and what must stay
LOW = 'Goa from Delhi 14 to 18 January for 2 people, budget '
for b in (30000, 20000, 12000, 9000, 6000):
    st, r = talk(LOW + str(b)); was_ = r['bill']['total']['likely']; r = T.say(st, 'find a way'); o = r['cheaper'][0]
    ok(('what changes adds up to the saving', b), was_ - sum(g['saves'] for g in o['gives']) == o['total'])
    ok(('it says honestly how near it is', b), o['level'] == (0 if o['total'] + o['plan'] <= b else 1 if o['total'] <= b else 2))
    k = st['offers'][0]['apply']; ok(('no single night after a day in a train', b), 'by' not in k or 'go' not in k or (k['back'] - k['go']).days >= 2)
    ok(('no empty saving', b), all('₹0' not in g['less'] for g in o['gives']))
    r = T.say(st, 'Take this plan'); ok(('the plan costs what was said', b), r['bill']['total']['likely'] == o['total'])
st, r = talk(LOW + '6000', 'make it cheaper'); ok('make it cheaper finds the way too', r['cheaper'][0].get('gives'))
r = T.say(st, 'my dates are fixed'); ok('fixed dates stay', r['keep'] == ['dates'] and r['cheaper'] and 'go' not in st['offers'][0]['apply'])
r = T.say(st, 'keep the plane'); ok('dates and plane stay: the lowest is said, and what could change', r['keep'] == ['dates', 'way'] and r['cheaper'] == [] and 'What could change?' in r['text'] and r['question'] == 'cheaper' or all(not {'go', 'by'} & set(o['apply']) for o in st['offers']))
r = T.say(st, 'cheaper'); ok('and the other ways keep them as well', all(not {'go', 'by'} & set(o['apply']) for o in st['offers']) or 'so I searched' in r['text'])
r = T.say(st, 'the flight can change'); ok('a part can be given free again', r['keep'] == ['dates'] and any(g['part'] == 'way' for g in r['cheaper'][0]['gives']))
for q in ('i have to go', 'is there any way', 'make it work', 'find a way for ₹6,000', 'we must be there'): st, r = talk(LOW + '6000', q); ok(('asking for a way', q), r['cheaper'] and r['cheaper'][0].get('gives'))
st, r = talk(LOW + '9000', 'find a way'); o = r['cheaper']
ok('fewer nights: the full stay stands next to it, a little over', len(o) == 2 and o[1]['say'] == 'Stay all 4 nights' and o[1]['total'] > o[0]['total'] and o[1]['over'] == max(0, o[1]['total'] - 9000) and 'stay all 4 nights' in r['text'])
r = T.say(st, 'Stay all 4 nights'); ok('and taking it gives that total', r['bill']['total']['likely'] == o[1]['total'] and r['bill']['trip']['nights'] == 4)
st, r = talk(LOW + '9000', 'find a way', 'yes'); ok('yes takes the plan', r['bill']['total']['likely'] == o[0]['total'])
st, r = talk(LOW + '9000', 'find a way', 'keep the nights'); ok('with all nights kept there is no second one', len(r['cheaper']) == 1)
for x, inside in (('i have an exam on 16 january', True), ('my interview is on jan 15', True), ('there is a wedding on 24 january', False)):
    st, r = talk(LOW + '12000', x); r = r if r['cheaper'] else T.say(st, 'find a way'); on = st['must'][1]; go, back = (st['offers'][0]['apply'].get(k, st['trip'][k]) for k in ('go', 'back'))
    ok(('they are there the day before, and not sent home that day', x), go < on < back and (st['trip']['go'] == D.date(2027, 1, 14)) == inside)
st, r = talk(LOW + '12000', 'i have an exam on 16 january', 'cheaper', 'cheaper'); ok('the other ways keep that day too', all(o['apply'].get('go', st['trip']['go']) < D.date(2027, 1, 16) < o['apply'].get('back', st['trip']['back']) for o in st['offers']))
st, r = talk('Goa from Delhi 14 to 18 January, my mother and me, budget 9000', 'find a way'); ok('with a mother: no bus and no train without AC', r['cheaper'] and st['offers'][0]['apply'].get('by') in (None, 'train'))
r = T.say(st, 'cheaper'); r = T.say(st, 'cheaper'); ok('and not in the other ways', all(o['apply'].get('by') in (None, 'train') for o in st['offers']))
st, r = talk(LOW + '9000', 'find a way', 'i have an exam on 16 january'); ok('the day named after the plan: a new plan', r['cheaper'] and r['cheaper'][0].get('gives') and r['must'] == '2027-01-16')
st, r = talk(LOW + '40000', '4 nights'); st['pair'] = st['pair'][:1]; r = T.say(st, 'cheaper'); ok('cheaper is about the trip, not about the one hotel', r['question'] == 'cheaper' and r['cheaper'])
st, r = talk(LOW + '40000', 'children cannot do long train'); ok('children keep the plane', 'way' in r['keep'] and all('rain' not in o['label'] for o in r['cheaper']))
for yes in ('ok I will take that', 'take it', "let's do this", 'fine take that', 'ok do it', 'great, book it'):
    st, r = talk(LOW + '9000', 'find a way'); o = r['cheaper'][0]; r = T.say(st, yes); ok((yes, 'takes the plan that was offered'), r['bill']['total']['likely'] == o['total'])
st, r = talk(LOW + '9000', 'find a way', 'Take this plan', 'i have to go by plane'); ok('by plane is not "find a way"', any(l['id'] == 'flight_out' for l in r['bill']['lines']))
print('cheaper tests: ' + ('all passed' if not bad else f'{len(bad)} failed')); sys.exit(bool(bad))
