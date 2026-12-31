"""The whole price of a trip, as data. Every line says whether it was found, calculated or assumed.

A line remembers its lookups by the inputs it depends on, so a change asks again only for what it touches.
Empty answers are never remembered."""
import datetime as D
import math
import threading
from concurrent.futures import ThreadPoolExecutor
from . import loop, fares, fit, hotels, places, rooms, services as S

MEMO, _lock = {}, threading.Lock()
LAST = {}  # the fares of the bill before, also the ones not sure enough to remember
KM_CAR = (18, 26, 43)  # rupees per km for an airport taxi: low, likely, high (Goa's notified sedan rate is 26 to 43 after 8 km)
GOA_TARIFF = 'https://daijiworld.com/news/newsDisplay?newsID=1326782'
GST = 'https://goa-tourism.com/stay/calangute-residency/'

# How the person travels. The searches are the same for all; only the room class, the rooms and the end of our own ranges differ.
# end: which end of an assumed range is the likely one. on: lines of "your choice" that this style counts or leaves out.
STYLES = {'usual': dict(band=(1000, 7500), end=None, own_room=False, on={}),
          'saving': dict(band=(1000, 4500), end='low', own_room=False, on={}),
          'comfort': dict(band=(7501, 20000), end='high', own_room=False, on={'seats': True}),
          'business': dict(band=(4000, 12000), end=None, own_room=True, on={'seats': True, 'activities': False})}


def memo(key, f, keep=lambda v: True):
    with _lock:
        if key in MEMO:
            return MEMO[key]
    v = f()
    if v and keep(v):
        with _lock:
            MEMO[key] = v
    return v


def road_km(a, b):
    """Straight distance times 1.35. Honest enough for a taxi range, and it cannot be out of credits."""
    x, y = map(math.radians, a), map(math.radians, b)
    (la, lo), (lb, lp) = x, y
    h = math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lp - lo) / 2) ** 2
    return round(1.35 * 2 * 6371 * math.asin(math.sqrt(h)))


def room_tax(price):
    return 0 if price <= 1000 else .05 if price <= 7500 else .18


def look_up(trip, pool, same_flights=False):
    """Ask the services for everything this trip needs, at the same time. Returns fares, room, position of the room."""
    o, city, go, back = places.gateway(trip['from']), places.gateway(trip['to']), trip['go'], trip['back']
    stay = trip['near'] or places.STAY.get(trip['to'], trip['to'])
    today = D.date.today()
    usd = pool.submit(memo, ('usd', str(today)), lambda: S.rate('USD'))
    legs = {'out': (o, city, go), 'back': (city, o, back)}
    jobs = {}
    for k, leg in legs.items():
        if ('fare', *leg) not in MEMO and not (same_flights and leg in LAST):
            jobs[k] = pool.submit(lambda leg=leg: loop.flight(leg, usd.result(), pool.submit))
    room_key = ('room', stay, go, back)
    if room_key not in MEMO:
        room = [pool.submit(f) for f in rooms.searches(stay, go)]
        jobs['room'] = pool.submit(lambda: ([p for j in room for p in j.result() or []], all(j.result() is not None for j in room), []))
    spot = pool.submit(memo, ('spot', stay), lambda: S.locate(stay))
    done = {k: j.result() for k, j in jobs.items()}
    got, whole = {k: v[0] for k, v in done.items()}, {k: v[1] for k, v in done.items()}  # after a failed search, only an exact answer is remembered
    r = {k: LAST[leg] if same_flights and leg in LAST else memo(('fare', *leg), lambda: _keep(fares.choose(got[k], *leg, usd.result())), lambda v: v['exact'] or whole[k]) for k, leg in legs.items()}
    LAST.clear(); LAST.update({leg: r[k] for k, leg in legs.items()})
    pages = got['room'] if 'room' in got else MEMO[room_key]
    r['room'] = rooms.choose(pages, go, back, today, (stay,), trip['band'])
    if pages and 'room' in got and (whole['room'] or r['room'] and r['room']['exact'] == 0):  # the pages serve every style, so changing the style asks nothing
        memo(room_key, lambda: pages)
    r['hotels'] = hotels.measure(hotels.read((pages or []) + (MEMO.get(('hotels', stay, f'{go:%B %Y}')) or []), today, go), trip['near'])
    r['steps'] = {k: v[2] for k, v in done.items() if v[2]}  # what was asked for each flight and why it stopped; empty when remembered
    return r, spot.result(), stay


def more_hotels(to, near, go):
    """One more search for pages of single hotels. Only the choice of a hotel uses them, never the usual room price."""
    stay = near or places.STAY.get(to, to)
    return memo(('hotels', stay, f'{go:%B %Y}'), lambda: hotels.search(stay, go))


def _keep(fare):
    return fare if fare and 'likely' in fare else None


def line(id, group, name, v, label, note, depends, url=None, day=None, on=True, quote=None, nearby=None):
    """v = (low, likely, high) in rupees, or None when nothing was found."""
    low, likely, high = [round(x) for x in v] if v else (None,) * 3
    return dict(id=id, group=group, name=name, low=low, likely=likely, high=high, label=label if v else 'not found',
                note=note, source=url, date=day, quote=quote, depends_on=depends, included=on, nearby=nearby)


def add_up(b, choice=None):
    """Reserve, totals and budget. choice = {'insurance': False} takes a line of "your choice" out or puts it in."""
    for l in b['lines']:
        if l['group'] == 'your choice' and l['id'] in (choice or {}):
            l['included'] = bool(choice[l['id']])
    on = [l for l in b['lines'] if l['included'] and l['likely'] is not None and l['id'] != 'reserve']
    reserve = next(l for l in b['lines'] if l['id'] == 'reserve')
    b['total'] = {}
    for k in ('low', 'likely', 'high'):
        s = sum(l[k] for l in on)
        reserve[k] = (s + 5) // 10
        b['total'][k] = s + reserve[k]
    if b['budget']:
        left = b['budget']['amount'] - b['total']['likely']
        b['budget'].update(fits=None if b['missing'] else left >= 0, left=left)
    return b


def make(frm, to, go, back, people, budget=None, choice=None, style='usual', elder=False, near=None, same_flights=False, hotel=None):
    """hotel: one of bill['hotels']['all'], its price is then the room price. elder: door to door by car, seats chosen. near: price the room in this area, up to 20,000 a night, because the place matters more than the price."""
    how_ = dict(STYLES[style])
    if near:
        how_['band'] = (how_['band'][0], 20000)
    if elder:
        how_['on'] = {**how_['on'], 'seats': True}
    trip = {'from': frm, 'to': to, 'style': style, 'near': near, 'band': how_['band'], 'go': D.date.fromisoformat(str(go)), 'back': D.date.fromisoformat(str(back))}
    nights, n = (trip['back'] - trip['go']).days, int(people)
    if not places.gateway(frm) or not places.gateway(to):
        raise ValueError('We do not know the airport for this place yet.')
    if nights < 1 or n < 1 or trip['go'] < D.date.today():
        raise ValueError('The dates or the number of people do not make a trip.')
    with ThreadPoolExecutor(14) as pool:
        got, spot, stay = look_up(trip, pool, same_flights)
    n_rooms, cars, days = n if how_['own_room'] else -(-n // 2), -(-n // 4), nights + 1
    lean = lambda v: (v[0], {'low': v[0], 'high': v[2]}.get(how_['end'], v[1]), v[2])
    said = {'low': ' Saving: the low end is the likely one.', 'high': ' Comfort: the high end is the likely one.'}.get(how_['end'], '')
    L, today = [], str(D.date.today())
    must, daily, yours = 'must pay', 'daily spending', 'your choice'

    for k, a, b, day in (('out', frm, to, trip['go']), ('back', to, frm, trip['back'])):
        f = got[k]
        name = f'Flight {places.gateway(a)} to {places.gateway(b)}'
        dep = ['people', 'from', 'to', 'go' if k == 'out' else 'back']
        if not f:
            L.append(line('flight_' + k, must, name, None, None, f'No dated one-way fare found for {day}.', dep))
            continue
        air = ' to '.join(places.NAME.get(c, c) for c in f['airport']) if f['airport'] else 'airport not stated with this fare'
        note = f"{f['likely']:,} a person, {'one way' if 'way' in f['quote'].lower() else 'read as one way'}, " + ('exact day' if f['exact'] else f"NEARBY DATE {f['day']}") + f". {f['sellers']} seller(s). {air}. From a stored copy of the page read {today}" + (f", which says: {f['seen']}" if f['seen'] else ', which gives no date for its prices') + '. Prices move.'
        if f.get('by_address'):
            note += ' The airports are from the address of the page.'
        out = got['out']
        if k == 'back' and out and out['airport'] and f['airport']:
            for x, y, w in ((out['airport'][0], f['airport'][1], 'It lands at {1}, but the trip leaves from {0}.'), (out['airport'][1], f['airport'][0], 'It leaves from {1}, but you arrive at {0}.')):
                if x != y:
                    note += ' DIFFERENT AIRPORT: ' + w.format(places.NAME.get(x, x), places.NAME.get(y, y))
        if f['range']:
            note += ' Sellers are far apart, so this is a range.'
        L.append(line('flight_' + k, must, name, [f[x] * n for x in ('low', 'likely', 'high')], 'found', note, dep, f['url'], f['day'], quote=f['quote'], nearby=None if f['exact'] else f['day']))

    L.append(line('bag', must, 'One 15 kg bag for two, both ways', (0, 1250 * 2 * -(-n // 2), 1500 * 2 * n), 'assumed',
                  'Low: the fare includes a bag. High: a bag each. The cheapest fares are often cabin bag only.', ['people']))
    L.append(line('booking', must, 'Booking fee', (0, 350 * n, 500 * 2 * n), 'assumed', 'About 200 to 500 a person on booking sites, shown only when you pay.', ['people']))

    arrive = got['out']['airport'][1] if got['out'] and got['out']['airport'] else None
    unsure, arrive = arrive is None, arrive or places.codes(places.gateway(to))[0]
    if spot:
        km = road_km(places.SPOT[arrive], spot)
        v = [(300 + km * x) * 2 * cars for x in KM_CAR]
        note = f'{places.NAME.get(arrive, arrive)} to {stay}: about {km} km each way, {cars} car(s), 300 plus 18 to 43 rupees a km. Our own rate and distance (straight line x 1.35).'
        if unsure and len(places.codes(places.gateway(to))) > 1:
            note += ' The fare does not say which airport, so this one is a guess.'
        L.append(line('ride_there', must, 'Airport rides at the destination', v, 'assumed', note, ['people', 'from', 'to', 'go'], GOA_TARIFF if to == 'Goa' else None, '2026-09-26' if to == 'Goa' else None))
    else:
        L.append(line('ride_there', must, 'Airport rides at the destination', None, None, 'We could not find where this place is.', ['people', 'from', 'to', 'go']))
    L.append(line('ride_home', must, 'Airport rides at home', lean((1000 * cars if elder else 130 * n, 1000 * cars, 2000 * cars)), 'assumed', ('A taxi from door to door, no metro or bus, because an elder travels along.' if elder else 'Low: metro or bus. Middle: a prepaid taxi, both ways.') + said, ['people']))

    r, dep = got['room'], ['people', 'to', 'go', 'back']
    if hotel:
        yours_ = str(trip['go']) <= hotel['day'] < str(trip['back'])
        rn, v = n_rooms * nights, (hotel['rs'], hotel['rs'], hotel['rs'] if yours_ else round(hotel['rs'] * 1.25))
        L.append(line('room', must, f"{hotel['name']}, {nights} nights", [x * rn for x in v], 'calculated', f"{hotel['rs']:,} a room and night before tax, {n_rooms} room(s). " + (f"Guests rate it {hotel['rating']:g} out of 10 on Expedia. " if hotel['rating'] else '')
                      + ('' if yours_ else 'Your nights can cost more: the high end adds a quarter, our own allowance.'), dep, hotel['url'], hotel['day'], quote=hotel['quote'], nearby=None if yours_ else hotel['day']))
        L.append(line('room_tax', must, 'Room tax (GST)', [x * rn * room_tax(x) for x in v], 'calculated', 'None up to 1,000 a night, 5% up to 7,500, 18% above.', dep, GST, '2026-12-30'))
    elif r:
        rn = n_rooms * nights
        how = {0: 'dated prices on your nights', 7: 'NEARBY DATE prices, within a week', 21: 'NEARBY DATE prices, within three weeks', None: 'prices, most without a date, so this is an assumed range'}[r['exact']]
        L.append(line('room', must, f"Room {'near' if near else 'in'} {stay}, {nights} nights", [r[x] * rn for x in ('low', 'likely', 'high')], 'assumed' if r['exact'] is None else 'calculated',
                      f"{r['likely']:,} a room and night before tax, {n_rooms} room(s). Middle of {r['n']} {how}. Rooms of {how_['band'][0]:,} to {how_['band'][1]:,} only." + (' A room for each person.' if how_['own_room'] and n > 1 else ''), dep, r['url'], r['day'], quote=r['quote'], nearby={7: 'within a week', 21: 'within three weeks'}.get(r['exact'])))
        L.append(line('room_tax', must, 'Room tax (GST)', [r[x] * rn * room_tax(r[x]) for x in ('low', 'likely', 'high')], 'assumed' if r['exact'] is None else 'calculated', 'None up to 1,000 a night, 5% up to 7,500, 18% above.', dep, GST, '2026-12-30'))
    else:
        L.append(line('room', must, f"Room {'near' if near else 'in'} {stay}, {nights} nights", None, None, 'No room price found.', dep))
        L.append(line('room_tax', must, 'Room tax (GST)', None, None, 'Needs the room price.', dep))

    L.append(line('food', daily, 'Food', lean([x * n * days for x in (500, 900, 2000)]), 'assumed', '500 to 2,000 a person and day.' + said, ['people', 'go', 'back']))
    free = max(1, nights - 1)
    L.append(line('local', daily, 'Local travel', lean([x * cars * free for x in (1500 if elder else 800, 1500, 2600)]), 'assumed', f'{free} day(s) of getting around, {cars} car(s)' + (', no scooters.' if elder else ', or two scooters at the low end.') + said, ['people', 'go', 'back']))
    L.append(line('activities', yours, 'Tickets and activities', [x * n for x in (0, 1000, 2500)], 'assumed', 'Take it out if you do not want it.', ['people']))
    L.append(line('insurance', yours, 'Travel insurance', [x * n for x in (0, 300, 500)], 'assumed', 'About 200 to 500 a person.' + (' It usually costs more for an elder, so ask the insurer.' if elder else ''), ['people']))
    L.append(line('seats', yours, 'Choosing seats', [x * n * 2 for x in (0, 300, 1700)], 'assumed', 'Counted for comfort and business trips only. 200 to 1,700 a seat.', ['people'], on=False))
    for l in L:
        l['included'] = how_['on'].get(l['id'], l['included'])
        l['depends_on'] = l['depends_on'] + (['style'] if l['id'] in ('room', 'room_tax', 'food', 'local', 'ride_home') else [])

    L.append(line('reserve', 'reserve', 'Reserve, 10%', (0, 0, 0), 'assumed', 'A tenth of everything above, for delays and surprises.', ['people', 'from', 'to', 'go', 'back']))
    missing = [x['id'] for x in L if x['likely'] is None]
    return add_up(dict(trip=dict({'from': frm, 'to': to}, go=str(trip['go']), back=str(trip['back']), people=n, nights=nights, rooms=n_rooms, style=style, elder=elder, near=near, hotel=hotel and hotel['name']),
                lines=L, total=None, missing=missing, complete=not missing, flights_and_room=sum(x['likely'] or 0 for x in L if x['id'] in ('flight_out', 'flight_back', 'room')),
                budget=None if budget is None else dict(amount=budget),
                not_checked=['Trains: not checked', 'Seats left on a flight: not checked'],
                flight_times={k: (got[k] or {}).get('flights', [])[:5] for k in ('out', 'back')}, steps=got['steps'], hotels=dict(sight=got['hotels'][0], all=got['hotels'][1]),
                fit=fit.pick({k: (got[k] or {}).get('flights', []) for k in ('out', 'back')}, style, elder, {c: road_km(places.SPOT[c], spot) for c in places.codes(places.gateway(to))} if spot else {}), made=D.datetime.now().astimezone().isoformat(timespec='seconds')), choice)
