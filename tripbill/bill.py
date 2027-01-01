"""The whole price of a trip, as data. Every line says whether it was found, calculated or assumed.

A line remembers its lookups by the inputs it depends on, so a change asks again only for what it touches.
Empty answers are never remembered."""
import datetime as D
import math
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from . import loop, fares, fit, ground, hotels, nights as night_prices, places, rooms, services as S, world

MEMO, _lock = {}, threading.Lock()
LAST = {}  # the fares of the bill before, also the ones not sure enough to remember
KM_CAR = (18, 26, 43)  # rupees per km for an airport taxi: low, likely, high (Goa's notified sedan rate is 26 to 43 after 8 km)
GOA_TARIFF = 'https://daijiworld.com/news/newsDisplay?newsID=1326782'
# The tax on a hotel room in India, from the press releases of the government. Rooms up to 1,000 rupees have been taxed since July 2022 (PRID 1838020), and are part of the 5% since then.
GST = {.05: ('https://www.pib.gov.in/PressReleasePage.aspx?PRID=2163555', '2025-09-03', 'Reduction of GST from 12% to 5% on “Hotel Accommodation” services having value less than or equal to Rs. 7,500 per unit per day or equivalent'),
       .18: ('https://www.pib.gov.in/PressReleasePage.aspx?PRID=1585718', '2019-09-20', 'Rs 7501 and more 18%')}

# How the person travels. The searches are the same for all; only the room class, the rooms and the end of our own ranges differ.
# end: which end of an assumed range is the likely one. on: lines of "your choice" that this style counts or leaves out.
STYLES = {'usual': dict(band=(1000, 7500), end=None, own_room=False, on={}),
          'saving': dict(band=(1000, 4500), end='low', own_room=False, on={}),
          'comfort': dict(band=(7501, 20000), end='high', own_room=False, on={'seats': True}),
          'luxury': dict(band=(15000, 100000), end='high', own_room=False, on={'seats': True}),
          'business': dict(band=(4000, 12000), end=None, own_room=True, on={'seats': True, 'activities': False})}


LEVEL = 'https://data.worldbank.org/indicator/PA.NUS.PPP'
TAX = 1.4  # abroad the total on a hotel page may be this much above the price of the night


def times(place):
    """What our own Indian amounts are multiplied by for this place. 1 in India, None when the World Bank has no price level for the country."""
    if places.country(place) == 'IN': return 1
    l = places.level(place)
    return l and round(l[0], 2)


def band(style, near, to):
    """Room prices that count, for one night. Abroad the Indian class is moved by the price level of the country."""
    low, high = STYLES[style]['band']
    if near: high = 20000
    x = times(to)
    return (low, high) if x == 1 else (round(low * x, -2), round(high * x, -2)) if x else (1000, 60000)


def memo(key, f, keep=lambda v: True):
    with _lock:
        if key in MEMO:
            return MEMO[key]
    v = f()
    if v and keep(v):
        with _lock:
            MEMO[key] = v
    return v


def tight(hours, go, back, to):
    """What to say when the way eats the trip: 45 hours each way for three nights. Empty when it is fine; a night on a bus for a weekend is."""
    whole = (back - go).days * 24; left = whole - 2 * (hours or 0)
    if not hours or not (left < 24 and hours >= 10 or hours >= 18 and left < .6 * whole): return ''
    later = back + D.timedelta(-(-2 * hours // 24)); day = f'{later:%-d %B}'
    return f"{hours:g} hours each way leaves {'no time' if left < 6 else 'less than a day' if left < 24 else f'only about {left // 24:g} day' + 's' * (left >= 48)} in {to}. Coming back on {day} would give you the full stay."


def road_km(a, b):
    """Straight distance times 1.35. Honest enough for a taxi range, and it cannot be out of credits."""
    x, y = map(math.radians, a), map(math.radians, b)
    (la, lo), (lb, lp) = x, y
    h = math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lp - lo) / 2) ** 2
    return round(1.35 * 2 * 6371 * math.asin(math.sqrt(h)))


def room_tax(price):
    return .05 if price <= 7500 else .18


NEAR, FAR = 300, 1500  # km: between two cities with big airports, and when the person asks for a car
ROAD = 400  # km: up to here people go by road to a place without a big airport of its own
MAP = 'https://www.openstreetmap.org/copyright'


def by_road(frm, to, by=None):
    """The road, {km, ferry, checked}, when this trip needs no flight: both ends use the same airport, or they are near. Else None.
    by: 'road' or 'plane' when the person said so."""
    a, b = places.gateway(frm), places.gateway(to)
    if not a or not b: return None
    same = a == b or bool(set(places.codes(a)) & set(places.codes(b)))
    if not same and (by == 'plane' or places.country(frm) != places.country(to) and by != 'road'): return None
    most = FAR if by == 'road' else NEAR if not {frm, to} & set(places.GATE) and {frm, to} <= places.FIXED else ROAD  # two big airports: only a short way goes by road
    x, y = (places.where(p) or memo(('spot', p), lambda: S.locate(p, None, places.country(p))) for p in (frm, to))
    if not x or not y: return None
    guess = max(road_km(x, y), 1)
    if not same and guess > 1.5 * most: return None
    r = way(x, y, f'{frm} to {to}')
    if not same and (r['km'] > (most if r['checked'] else most * .875) or r['ferry']): return None  # another airport and the sea between: people fly
    return r


def way(x, y, name=''):
    """The road between two positions. When the map service does not answer: the straight line times 1.35, and checked is False."""
    r = memo(('road', x, y), lambda: S.road(x, y, name))
    return dict(km=r['km'], ferry=r['ferry'], checked=True, by=r.get('service') or 'OpenStreetMap roads') if r else dict(km=max(road_km(x, y), 1), ferry=0, checked=False, by=None)


def luxury_key(stay, go):
    return 'luxury', stay, f'{go:%B %Y}' if isinstance(go, D.date) else f'{D.date.fromisoformat(go):%B %Y}'


def kept(key, pages):
    """Remember pages, so that other days can be priced from them. The newest first, not more than 60."""
    with _lock: MEMO[key] = list(dict.fromkeys([*map(tuple, pages or []), *MEMO.get(key, [])]))[:60]
    return MEMO[key]


def look_up(trip, pool, same_flights=False, known=False):
    """Ask the services for everything this trip needs, at the same time. Returns fares, room, position of the room."""
    o, city, go, back = places.gateway(trip['from']), places.gateway(trip['to']), trip['go'], trip['back']
    stay = trip['near'] or places.STAY.get(trip['to'], trip['to'])
    today, land = D.date.today(), places.country(trip['to'])
    tax = 1.25 if land == 'IN' else TAX
    usd = pool.submit(memo, ('usd', str(today)), lambda: S.rate('USD'))
    legs = {'out': (o, city, go), 'back': (city, o, back)}
    jobs = {}
    if not known: fares.read_once.cache_clear()
    no_flight = trip['road'] or trip['ground']
    for k, leg in legs.items() if not no_flight and not known else ():
        if ('fare', *leg) not in MEMO and not (same_flights and leg in LAST):
            jobs[k] = pool.submit(lambda leg=leg: loop.flight(leg, usd.result, pool.submit))
    room_key = ('room', stay, go, back)
    if room_key not in MEMO and not known:
        room = [pool.submit(f) for f in (rooms.searches(stay, go) if land == 'IN' else rooms.searches(stay, go, world.LAND[land][0]))]
        jobs['room'] = pool.submit(lambda: ([p for j in room for p in j.result() or []], all(j.result() is not None for j in room), []))
    lux = trip['style'] == 'luxury' and pool.submit(memo, luxury_key(stay, go), lambda: hotels.search_luxury(stay, go, '' if land == 'IN' else ' ' + world.LAND[land][0]))
    money = world.LAND[places.country(trip['to'])][1]
    coin = pool.submit(memo, ('rate', money, str(today)), lambda: S.rate(money)) if money != 'INR' else None
    spot = pool.submit(memo, ('spot', stay), lambda: places.WHERE.get(stay) or S.locate(stay) or world.spot(stay, land))
    done = {k: j.result() for k, j in jobs.items()}
    got, whole = {k: v[0] for k, v in done.items()}, {k: v[1] for k, v in done.items()}  # after a failed search, only an exact answer is remembered
    if known and not no_flight:  # other days, from the calendars on the pages we have: only a price for exactly that day counts
        r = {k: next((f for f in [fares.choose(MEMO.get(('pages', *leg[:2]), []), *leg, usd.result())] if f and f.get('exact')), None) for k, leg in legs.items()}
    else: r = {'out': None, 'back': None} if no_flight else {k: LAST[leg] if same_flights and leg in LAST else memo(('fare', *leg), lambda: _keep(fares.choose(got[k], *leg, usd.result())), lambda v: v['exact'] or whole[k]) for k, leg in legs.items()}
    for k, leg in legs.items():
        if got.get(k): kept(('pages', *leg[:2]), got[k])
    if not no_flight and not known: LAST.clear(); LAST.update({leg: r[k] for k, leg in legs.items()})
    month = ('rooms', stay, f'{go:%B %Y}')
    pages = got['room'] if 'room' in got else MEMO.get(room_key) or MEMO.get(month) or []
    if 'room' in got: kept(month, pages)
    rich = (lux.result() or []) if lux else []
    centre = trip['near'] and (places.WHERE.get(places.STAY.get(trip['to'])) or world.spot(trip['to'], land)) or spot.result()
    here = lambda found: hotels.local(found or [], places.STAY.get(trip['to'], trip['to']) if trip['near'] else stay, centre, lambda name: world.towns(name, land)) if land == 'IN' else found or []  # abroad a district often has the name of a big city: Kita in Osaka
    r['room'] = rooms.choose(here((pages or []) + rich), go, back, today, places.NAMES.get(stay, (stay,)), trip['band'], tax=tax)
    if pages and 'room' in got and (whole['room'] or r['room'] and r['room']['exact'] == 0):  # the pages serve every style, so changing the style asks nothing
        memo(room_key, lambda: pages)
    listed = hotels.read(here((pages or []) + rich + (MEMO.get(('hotels', stay, f'{go:%B %Y}')) or [])), today, go, band('luxury', None, trip['to'])[1] if lux else max(20000, band('comfort', None, trip['to'])[1]), tax)
    exact = ('nights', stay, go, back)
    if land == 'IN' and not trip['near'] and not lux and spot.result() and (exact in MEMO or not known) and not hotels.room(hotels.measure(listed)[1], (1000, 7500), go, back, places.NAMES.get(stay, (stay,)))[0]:  # no hotel we can name near these nights: ask for exactly these
        listed = sorted([*listed, *(memo(exact, lambda: night_prices.search(stay, go, back, tuple(spot.result()), road_km) or None) or [])], key=lambda h: h['rs'])
    r['hotels'] = hotels.measure(listed, trip['near'])
    r['coin'] = coin and coin.result() and (money, coin.result())
    r['steps'] = {k: v[2] for k, v in done.items() if v[2]}  # what was asked for each flight and why it stopped; empty when remembered
    return r, spot.result(), stay


def more_hotels(to, near, go):
    """One more search for pages of single hotels. Only the choice of a hotel uses them, never the usual room price."""
    stay = near or places.STAY.get(to, to)
    return memo(('hotels', stay, f'{go:%B %Y}'), lambda: hotels.search(stay, go) if places.country(to) == 'IN' else hotels.search(stay, go, ' ' + world.LAND[places.country(to)][0]))


def _keep(fare):
    return fare if fare and 'likely' in fare else None


def line(id, group, name, v, label, note, depends, url=None, day=None, on=True, quote=None, nearby=None):
    """v = (low, likely, high) in rupees, or None when nothing was found."""
    low, likely, high = [round(x) for x in v] if v else (None,) * 3
    return dict(id=id, group=group, name=name, low=low, likely=likely, high=high, label=label if v else 'not found',
                note=note, source=url, date=day, quote=quote, depends_on=depends, included=on, nearby=nearby)


PRICED = ('found', 'calculated')  # read from a page, or worked out from such prices. Only these are in the total
SELLER = {'ixigo.com': 'ixigo', 'makemytrip.com': 'MakeMyTrip', 'easemytrip.com': 'EaseMyTrip', 'cleartrip.com': 'Cleartrip', 'yatra.com': 'Yatra', 'goibibo.com': 'Goibibo', 'exa.ai': 'Exa flights', 'expedia.co.in': 'Expedia', 'skyscanner.co.in': 'Skyscanner', 'kayak.co.in': 'Kayak', 'goindigo.in': 'IndiGo', 'ignav.com': 'Ignav'}


def deal(f):
    """What the person wants to know about a fare: the cheapest seller, and if this day is dear or cheap for the route in these weeks."""
    seller = lambda url: SELLER.get(fares.site(url), fares.site(url))
    day = lambda d: f'{D.date.fromisoformat(d):%-d %B}'
    c, low = f.get('chosen'), f['offers'][0] if f.get('offers') else dict(rs=f['likely'], url=f['url'])
    c = c or dict(rs=f['likely'], url=f['url']); when = lambda u: f", {S.fresh(u)}" if S.fresh(u) else ''
    out = f"{'This flight' if f.get('chosen') else 'In the plan'}: ₹{c['rs']:,} a person at {seller(c['url'])}{when(c['url'])}. " if c['rs'] > low['rs'] else ''
    out += f"Cheapest we found: ₹{low['rs']:,} a person at {seller(low['url'])}{when(low['url'])}" + (f", the dearest of {f['sellers']} sellers is ₹{f['high']:,}." if f['high'] > low['rs'] else '.')
    s = f['season']
    if s and s['here']:
        x = s['here'] / s['usual']
        out += f" The usual fare on this route in these weeks is ₹{s['usual']:,}, so this is " + ('a cheap day.' if x <= .9 else 'a dear day.' if x >= 1.1 else 'an ordinary day.')
        if s['near'] and s['near']['rs'] <= .95 * min(s['here'], low['rs']): out += f" On {day(s['near']['day'])}: ₹{s['near']['rs']:,}."
    return out


def room_deal(h, least, sight):
    """What this room gives, and what the cheapest one would save."""
    is_ = lambda h: ', '.join(([f"rated {h['rating']:g} out of 10"] if h['rating'] else []) + ([f"{h['away']['km']:g} km from {sight}"] if h['away'] else [f"in {h['area']}, distance not given"] if h.get('area') else []))
    return (is_(h)[0].upper() + is_(h)[1:] + '.' if is_(h) else '') + (f" The cheapest near your dates is {least['name']}: ₹{h['rs'] - least['rs']:,} a night less, {is_(least)}{'' if least['day'] == h['day'] else f", price of {D.date.fromisoformat(least['day']):%-d %B}"}." if least and least['rs'] < h['rs'] else '')


def covers(b):
    """What the total is for, in words: "flights, room and tax"."""
    on = {l['id'] for l in b['lines'] if l['included'] and l['label'] in PRICED and l['likely'] is not None}
    w = ['flights' if {'flight_out', 'flight_back'} <= on else 'one flight'] * bool(on & {'flight_out', 'flight_back'}) + ['train' if any(x.endswith('_train') for x in on) else 'bus'] * any(x.startswith('ride_out_') for x in on) + ['room'] * ('room' in on) + ['tax'] * ('room_tax' in on)
    return ' and '.join([', '.join(w[:-1]), w[-1]] if len(w) > 1 else w)


def add_up(b, choice=None):
    """The total of the prices with a source, the plan of our own estimates beside it, and the budget. choice = {'insurance': False} takes a line of "your choice" out or puts it in."""
    for l in b['lines']:
        if l['group'] == 'your choice' and l['id'] in (choice or {}):
            l['included'] = bool(choice[l['id']])
    on = [l for l in b['lines'] if l['included'] and l['likely'] is not None]
    for name, part in (('total', [l for l in on if l['label'] in PRICED]), ('plan', [l for l in on if l['label'] not in PRICED])):
        b[name] = {k: sum(l[k] for l in part) for k in ('low', 'likely', 'high')}
    b['covers'] = covers(b)
    if b['budget']:  # it fits when the estimates fit too. rest: what is left for them
        rest = b['budget']['amount'] - b['total']['likely']
        left = rest - b['plan']['likely']
        b['budget'].update(fits=None if b['missing'] else left >= 0, left=left, rest=rest)
    return b


def make(frm, to, go, back, people, budget=None, choice=None, style='usual', elder=False, near=None, same_flights=False, hotel=None, by=None, wish=None, known=False):
    """known: search nothing, use only the pages we have. by: road, plane, train, sleeper or bus.
    wish: flight times and airlines the person asked for, see fit.suits. hotel: one of bill['hotels']['all'], its price is then the room price. elder: door to door by car, seats chosen. near: price the room in this area, up to 20,000 a night, because the place matters more than the price."""
    how_ = dict(STYLES[style])
    how_['band'] = band(style, near, to)
    x_to, x_home, abroad = times(to), times(frm), places.country(to) != 'IN'
    border = places.country(frm) != places.country(to)
    land = world.LAND[places.country(to)]
    if elder:
        how_['on'] = {**how_['on'], 'seats': True}
    trip = {'from': frm, 'to': to, 'style': style, 'near': near, 'band': how_['band'], 'go': D.date.fromisoformat(str(go)), 'back': D.date.fromisoformat(str(back))}
    trip['road'] = road = by_road(frm, to, by) if places.gateway(frm) and places.gateway(to) and by not in ground.KINDS else None
    trip['ground'] = ride = ground.fare(by, frm, to, memo) if by in ground.KINDS else None
    nights, n = (trip['back'] - trip['go']).days, int(people)
    if not places.gateway(frm) or not places.gateway(to):
        raise ValueError('We do not know the airport for this place yet.')
    if nights < 1 or n < 1 or trip['go'] < D.date.today():
        raise ValueError('The dates or the number of people do not make a trip.')
    if by in ground.KINDS and not ride: raise ValueError(f'I found no {"bus" if by == "bus" else "train"} fare from {frm} to {to}.')
    with ThreadPoolExecutor(14) as pool:
        got, spot, stay = look_up(trip, pool, same_flights, known)
    flights = {k: (got[k] or {}).get('flights') or [] for k in ('out', 'back')}
    best = None if road or ride else fit.pick(flights, style, elder, {c: road_km(places.SPOT[c], spot) for c in places.codes(places.gateway(to))} if spot else {}, wish)
    for k in ('out', 'back') if best else ():  # the bill has the price of the flight we name, when the page gives one
        f, g = best[k], got[k]
        if f.get('rs') and g and g.get('likely'):
            got[k] = dict(g, chosen=dict(flight=f['flight'], rs=f['rs'], url=f['url'], quote=f['quote']), likely=f['rs'], high=max(g['high'], f['rs']), low=min(g['low'], f['rs']), airport=(f['frm'], f['to']), by_address=None, seen=None, exact=True, day=str(trip['go' if k == 'out' else 'back']), url=f['url'], quote=f['quote'],
                          picked=f" This is the fare of {f['name']}." + (f" The cheapest we found that day: {g['offers'][0]['rs']:,} at {g['offers'][0]['seller']}." if g['exact'] and g['offers'][0]['rs'] < f['rs'] else ''))
    n_rooms, cars, days = n if how_['own_room'] else -(-n // 2), -(-n // 4), nights + 1
    lean = lambda v: (v[0], {'low': v[0], 'high': v[2]}.get(how_['end'], v[1]), v[2])
    said = {'low': ' Saving: the low end is the likely one.', 'high': ' Comfort: the high end is the likely one.'}.get(how_['end'], '')
    L, today = [], str(D.date.today())
    much = lambda v, x: [k * x for k in v] if x else None  # our own Indian amounts, moved to the price level of the country
    scaled = lambda place: '' if times(place) == 1 else f' Our own amounts for India, times {times(place):g}: the price level of {world.LAND[places.country(place)][0]} next to India (World Bank, {places.level(place)[1]}). Real prices can differ a lot.' if times(place) else f' We have no price level for {world.LAND[places.country(place)][0]}, so we do not guess.'
    link = LEVEL if abroad and x_to else None
    must, daily, yours = 'must pay', 'daily spending', 'your choice'

    how_far = lambda r: f"{r['km']} km" + (f" by {r['by']}" if r['checked'] else ' (straight line x 1.35, the road was not checked)')
    boat = lambda r, there: L.append(line('ferry', must, f'Ferry to {there}', None, None, f"Not in the total. About {r['ferry']} km of the way are by ferry, and we have no ticket price.", ['from', 'to']))
    trip['way_by'] = road['by'] if road else None  # the service that measured the road in this bill
    if road:
        if road['ferry']: boat(road, to)
        far, road = road, road['km']
        car, seat = [(300 + road * x) * cars for x in KM_CAR[:2]], max(100, 2 * road) * n  # a seat in a bus or train: about 2 rupees a km
        v = much(lean((car[0] if elder else min(seat, car[0]), car[0], car[1])), x_to)
        for k, a, b in (('out', frm, to), ('back', to, frm)):
            L.append(line('road_' + k, must, f'By road, {a} to {b}', v, 'assumed', f'About {how_far(far)}, {cars} car(s) with a driver, 300 plus 18 to 26 rupees a km.' + (' ' if elder else ' Low: a bus or train at about 2 rupees a km for each person. ')
                          + 'Our own rates. No timetable or ticket was checked. Your own car can cost less.' + said + scaled(to), ['people', 'from', 'to', 'style'], MAP if far['checked'] else link))
    for k, a, b, day in (('out', frm, to, trip['go']), ('back', to, frm, trip['back'])) if not road and not ride else ():
        f = got[k]
        name = f'Flight {places.gateway(a)} to {places.gateway(b)}'
        dep = ['people', 'from', 'to', 'go' if k == 'out' else 'back']
        if not f:
            L.append(line('flight_' + k, must, name, None, None, f'No dated one-way fare found for {day}.', dep))
            continue
        air = ' to '.join(places.NAME.get(c, c) for c in f['airport']) if f['airport'] else 'airport not stated with this fare'
        note = f"{f['likely']:,} a person, {'one way' if 'way' in f['quote'].lower() else 'read as one way'}, " + ('exact day' if f['exact'] else f"NEARBY DATE {f['day']}") + f". {f['sellers']} seller(s). {air}. " + (f'Asked live on {today} at Ignav, a service for flight prices, which calls this price verified. Prices move.' if f.get('live') else f'From a stored copy of the page read {today}' + (f", which says: {f['seen']}" if f['seen'] else ', which gives no date for its prices' if not S.fresh(f['url']) else f": {S.fresh(f['url'])}") + '. Prices move.')
        note += f.get('picked', '')
        other = re.search(r'From\s*(?!INR)([A-Z]{3})\s?\d', f['quote'])
        if other: note += f' The page gives it in {other[1]}, changed to rupees with the rate of today.'
        if f.get('by_address'):
            note += ' The airports are from the address of the page.'
        out = got['out']
        if k == 'back' and out and out['airport'] and f['airport']:
            for x, y, w in ((out['airport'][0], f['airport'][1], 'It lands at {1}, but the trip leaves from {0}.'), (out['airport'][1], f['airport'][0], 'It leaves from {1}, but you arrive at {0}.')):
                if x != y:
                    note += ' DIFFERENT AIRPORT: ' + w.format(places.NAME.get(x, x), places.NAME.get(y, y))
        if f['doubt']: note += f" We left out {f['doubt']['rs']:,} at {fares.site(f['doubt']['url'])}: far below every other seller, so more likely misread than a bargain."
        L.append(line('flight_' + k, must, name, [f[x] * n for x in ('low', 'likely', 'high')], 'found', note, dep, f['url'], f['day'], quote=f['quote'], nearby=None if f['exact'] else f['day']))
        L[-1].update(fresh=S.fresh(f['url']), deal=deal(f), offers=f['offers'], chosen=f.get('chosen'))

    for k, a, b in (('out', frm, to), ('back', to, frm)) if ride else ():
        word = 'bus' if by == 'bus' else 'train'
        L.append(line('ride_' + k + '_' + word, must, f"{ride['name']}, {a} to {b}, " + ('lowest fare, no date' if word == 'bus' else 'fare without a date'), [ride[x] * n for x in ('low', 'likely', 'high')], 'found',
                      f"{ride['likely']:,} a person, one way. " + ('The lowest fare on the page of the middle site; a better bus costs more. ' if word == 'bus' else 'The usual fare of this class. ') + (f"About {ride['hours']} hours. " if ride['hours'] else '') + (f"With a change in {ride['via']}, two hours counted for it; I do not match the times of the two parts. " if ride.get('via') else '')
                      + ('The page is for the way there, and I use the same fare back. ' if k == 'back' else '') + 'The fare is not for one day, and free seats are not checked. Trains fill up early.' .replace('Trains', 'Buses' if word == 'bus' else 'Trains'), ['people', 'from', 'to'], ride['url'], today, quote=ride['quote']))
        L[-1].update(offers=ride['offers'], deal=f"{ride['sites']} site{'s' if ride['sites'] > 1 else ''}: ₹{ride['low']:,} to ₹{ride['high']:,} a person." if ride['sites'] > 1 else '')
    if (road or ride) and not border: pass  # no flight: no bag to pay, no airport
    elif border:
        L.append(line('bag', must, 'One bag for two, both ways', None, None, 'Not in the total. Many fares to other countries include a bag, the cheapest often do not. Look at the fare before you book.', ['people', 'from', 'to']))
        L.append(line('visa', must, f'Visa for {land[0]}', None, None, f'Not in the total. If you need one, and what it costs, depends on your passport. Ask the embassy of {land[0]}.', ['people', 'from', 'to']))
    else: L.append(line('bag', must, 'A 15 kg bag', None, None, 'Not in the total. Some of the cheapest fares are cabin bag only, others include 15 kg, and the pages with the prices do not say which. Look at the fare before you book.', ['people']))
    if not road and not ride: L.append(line('booking', must, 'Booking fee', (0, 350 * n, 500 * 2 * n), 'assumed', 'About 200 to 500 a person on booking sites, shown only when you pay.', ['people']))

    arrive = got['out']['airport'][1] if got['out'] and got['out']['airport'] else None
    if not arrive and got['back'] and got['back']['airport'] and got['back']['airport'][0] in places.codes(places.gateway(to)): arrive = got['back']['airport'][0]  # the way back names it
    unsure, arrive = arrive is None, arrive or places.codes(places.gateway(to))[0]
    if road: pass
    elif ride: L.append(line('ride_there', must, 'Rides from and to the station', (100 * n, 300 * cars * 2, 600 * cars * 2), 'assumed', f'{cars} car(s), 300 a ride. Our own rate. The station can be far from your hotel.', ['people', 'from', 'to']))
    elif spot and not x_to:
        L.append(line('ride_there', must, 'Airport rides at the destination', None, None, scaled(to).strip(), ['people', 'from', 'to', 'go']))
    elif spot:
        real = way(places.SPOT[arrive], spot, f'{arrive} airport to {to}') if to in places.GATE else None  # the last part to a place without an airport can be long, or cross the sea
        km = real['km'] if real else road_km(places.SPOT[arrive], spot)
        if real: trip['way_by'] = real['by']
        if real and real['ferry']: boat(real, stay)
        v = much([(300 + km * x) * 2 * cars for x in KM_CAR], x_to)
        note = f'{places.NAME.get(arrive, arrive)} to {stay}: about {km} km each way, {cars} car(s), 300 plus 18 to 43 rupees a km. ' + (f'Our own rate. The distance is {how_far(real)}.' if real else 'Our own rate and distance (straight line x 1.35).') + scaled(to)
        if unsure and len(places.codes(places.gateway(to))) > 1:
            note += ' The fare does not say which airport, so this one is a guess.'
        L.append(line('ride_there', must, 'Airport rides at the destination', v, 'assumed', note, ['people', 'from', 'to', 'go'], GOA_TARIFF if to == 'Goa' else link, '2026-09-26' if to == 'Goa' else None))
    else:
        L.append(line('ride_there', must, 'Airport rides at the destination', None, None, 'We could not find where this place is.', ['people', 'from', 'to', 'go']))
    if not road: L.append(line('ride_home', must, 'Station rides at home' if ride else 'Airport rides at home', much(lean((1000 * cars if elder else 130 * n, 1000 * cars, 2000 * cars)), x_home), 'assumed', ('A taxi from door to door, no metro or bus, because an elder travels along.' if elder else 'Low: metro or bus. Middle: a prepaid taxi, both ways.') + said + scaled(frm), ['people']))

    r, dep, ours = got['room'], ['people', 'to', 'go', 'back'], not hotel
    pick = lambda *reach: hotels.room(got['hotels'][1], how_['band'], trip['go'], trip['back'], places.NAMES.get(stay, (stay,)), near, style, *reach)
    taken, least = pick((0, 21))
    away = max((trip['go'] - D.date.fromisoformat(taken['day'])).days, (D.date.fromisoformat(taken['day']) - trip['back']).days + 1) if taken else 0
    if away > 7 and r and (r['exact'] == 0 or taken['rs'] > r['likely']):  # a price from so far away only when the usual rooms cost no less
        close = pick((0, 7))
        if not close[0] or close[0]['rs'] <= taken['rs']: taken, least = close  # but never a dearer room instead
    hotel = hotel or taken
    _, other = pick((21,))
    if not hotel or not other or hotels.OTHER_DAY * other['rs'] > hotel['rs'] or least and other['name'] == least['name']: other = None  # a quarter: what we allow for a price of another day
    def tax_line(prices, rn, label, rate):
        """In India the rate is the law. Abroad it is what the hotel pages add themselves."""
        if not abroad:
            url, day, words = GST[room_tax(prices[1])]
            return line('room_tax', must, 'Room tax (GST)', [x * rn * room_tax(x) for x in prices], label, '5% for a room up to 7,500 a night, 18% above.', dep, url, day, quote=words)
        if rate is None: return line('room_tax', must, 'Room taxes and fees', None, None, 'No page says what is added to the price of the night.', dep)
        return line('room_tax', must, 'Room taxes and fees', [x * rn * rate for x in prices], label, f'{100 * rate:.0f}% is what the hotel pages add to the night. A city can ask for more at the desk.', dep, (hotel or r)['url'], today)
    if hotel:
        yours_ = str(trip['go']) <= hotel['day'] < str(trip['back'])
        rn, v = n_rooms * nights, (hotel['rs'], hotel['rs'], hotel['rs'] if yours_ else round(hotel['rs'] * hotels.OTHER_DAY))
        L.append(line('room', must, f"{hotel['name']}, {nights} night{'s' * (nights > 1)}", [x * rn for x in v], 'calculated', f"{hotel['rs']:,} a room and night before tax, {n_rooms} room(s). " + (f"{dict(saving='The cheapest', luxury='The best rated').get(style, 'The best value from price, rating and distance')} of the hotels here that we can name, rated 7 or better, from {how_['band'][0]:,} to {how_['band'][1]:,} a night. " if ours else '') + (f"Guests rate it {hotel['rating']:g} out of 10 on {hotel.get('on', 'Expedia')}. " if hotel['rating'] else '')
                      + ('' if yours_ else 'Your nights can cost more: the high end adds a quarter, our own allowance.') + ('Google does not say if the tax is in this price, so we add it.' if hotel.get('on') else ''), dep, hotel['url'], hotel['day'], quote=hotel['quote'], nearby=None if yours_ else hotel['day']))
        L[-1].update(fresh=S.fresh(hotel['url']), offers=[dict(seller='Google Hotels' if hotel.get('on') else 'expedia.co.in', rs=hotel['rs'], url=hotel['url'], quote=hotel['quote'], day=hotel['day'])],
                     deal=room_deal(hotel, least, got['hotels'][0])
                     + (f" {other['name']}, rated {other['rating']:g}, was ₹{other['rs']:,} a night on {D.date.fromisoformat(other['day']):%-d %B}. That is not a price for your nights, so it is not in the bill: worth a look." if other else ''))
        L.append(tax_line(v, rn, 'calculated', hotel.get('tax')))
    elif r:
        rn = n_rooms * nights
        how = {0: 'dated prices on your nights', 7: 'NEARBY DATE prices, within a week', 21: 'NEARBY DATE prices, within three weeks', None: 'prices, most without a date, so this is an assumed range'}[r['exact']]
        L.append(line('room', must, f"Room {'near' if near else 'in'} {stay}, {nights} night{'s' * (nights > 1)}", [r[x] * rn for x in ('low', 'likely', 'high')], 'assumed' if r['exact'] is None else 'calculated',
                      f"{r['likely']:,} a room and night before tax, {n_rooms} room(s). Middle of {r['n']} {how}. Rooms of {how_['band'][0]:,} to {how_['band'][1]:,} only." + (' A room for each person.' if how_['own_room'] and n > 1 else ''), dep, r['url'], r['day'], quote=r['quote'], nearby={7: 'within a week', 21: 'within three weeks'}.get(r['exact'])))
        L.append(tax_line([r[x] for x in ('low', 'likely', 'high')], rn, 'assumed' if r['exact'] is None else 'calculated', r.get('tax')))
    else:
        L.append(line('room', must, f"Room {'near' if near else 'in'} {stay}, {nights} night{'s' * (nights > 1)}", None, None, 'No room price found.', dep))
        L.append(line('room_tax', must, 'Room taxes and fees' if abroad else 'Room tax (GST)', None, None, 'Needs the room price.', dep))

    L.append(line('food', daily, 'Food', much(lean([x * n * days for x in (500, 900, 2000)]), x_to), 'assumed', '500 to 2,000 a person and day.' + said + scaled(to), ['people', 'go', 'back'] + ['to'] * abroad, link))
    free = max(1, nights - 1)
    L.append(line('local', daily, 'Local travel', much(lean([x * cars * free for x in (1500 if elder else 800, 1500, 2600)]), x_to), 'assumed', f'{free} day(s) of getting around, {cars} car(s)' + (', no scooters.' if elder else ', or two scooters at the low end.' if not abroad else '.') + said + scaled(to), ['people', 'go', 'back'] + ['to'] * abroad, link))
    L.append(line('activities', yours, 'Tickets and activities', much([x * n for x in (0, 1000, 2500)], x_to), 'assumed', 'Take it out if you do not want it.' + scaled(to), ['people'] + ['to'] * abroad, link))
    if border: L.append(line('insurance', yours, 'Travel insurance', None, None, 'Not in the total. For another country it costs more than at home, and we have no source for the price.', ['people', 'from', 'to'], on=False))
    else: L.append(line('insurance', yours, 'Travel insurance', [x * n for x in (0, 300, 500)], 'assumed', 'About 200 to 500 a person.' + (' It usually costs more for an elder, so ask the insurer.' if elder else ''), ['people']))
    if not road and not ride: L.append(line('seats', yours, 'Choosing seats', [x * n * 2 for x in (0, 300, 1700)], 'assumed', 'Counted for comfort and business trips only. 200 to 1,700 a seat.', ['people'], on=False))
    for l in L:
        l['included'] = how_['on'].get(l['id'], l['included'])
        l['depends_on'] = l['depends_on'] + (['style'] if l['id'] in ('room', 'room_tax', 'food', 'local', 'ride_home') else [])

    for l in L:
        if l['group'] == must and l['label'] not in PRICED and l['id'] not in ('flight_out', 'flight_back', 'room', 'room_tax') or l['id'].startswith('road'): l['group'] = 'on the way'
    unpriced = [x['id'] for x in L if x['likely'] is None and (border and x['id'] in ('visa', 'insurance') or x['id'] in ('bag', 'ferry'))]  # known to be open, we have no price for them
    missing = [x['id'] for x in L if x['likely'] is None and x['id'] not in unpriced]
    return add_up(dict(trip=dict({'from': frm, 'to': to}, go=str(trip['go']), back=str(trip['back']), people=n, nights=nights, rooms=n_rooms, road=road, ground=ride and dict(kind=by, name=ride['name'], hours=ride['hours'], rs=ride['likely'], via=ride.get('via'), parts=ride.get('parts'), tight=tight(ride['hours'], trip['go'], trip['back'], to)), way_by=trip['way_by'], place_by=places.BY.get(to) or places.BY.get(frm), by=by, style=style, elder=elder, near=near, hotel=hotel and not ours and hotel['name'] or None),
                lines=L, total=None, missing=missing, unpriced=unpriced, coin=got['coin'], complete=not missing and not unpriced, flights_and_room=sum(x['likely'] or 0 for x in L if x['id'].startswith('ride_out_') or x['id'].startswith('ride_back_') or x['id'] in ('flight_out', 'flight_back', 'road_out', 'road_back', 'room')),
                budget=None if budget is None else dict(amount=budget),
                not_checked=['Free seats: not checked'] if ride else ['Trains and buses: times and tickets not checked'] if road else ['Trains: not checked', 'Seats left on a flight: not checked'],
                flight_times={k: (got[k] or {}).get('flights', [])[:5] for k in ('out', 'back')}, steps=got['steps'], hotels=dict(sight=got['hotels'][0], all=got['hotels'][1]),
                fit=best, made=D.datetime.now().astimezone().isoformat(timespec='seconds')), choice)
