"""The whole price of a trip, as data. Every line says whether it was found, calculated or assumed.

A line remembers its lookups by the inputs it depends on, so a change asks again only for what it touches.
Empty answers are never remembered."""
import datetime as D
import math
import threading
from concurrent.futures import ThreadPoolExecutor
from . import loop, fares, places, rooms, services as S

MEMO, _lock = {}, threading.Lock()
KM_CAR = (18, 26, 43)  # rupees per km for an airport taxi: low, likely, high (Goa's notified sedan rate is 26 to 43 after 8 km)
GOA_TARIFF = 'https://daijiworld.com/news/newsDisplay?newsID=1326782'
GST = 'https://goa-tourism.com/stay/calangute-residency/'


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


def look_up(trip, pool):
    """Ask the services for everything this trip needs, at the same time. Returns fares, room, position of the room."""
    o, city, go, back = places.gateway(trip['from']), places.gateway(trip['to']), trip['go'], trip['back']
    stay = places.STAY.get(trip['to'], trip['to'])
    today = D.date.today()
    usd = pool.submit(memo, ('usd', str(today)), lambda: S.rate('USD'))
    legs = {'out': (o, city, go), 'back': (city, o, back)}
    jobs = {}
    for k, leg in legs.items():
        if ('fare', *leg) not in MEMO:
            jobs[k] = pool.submit(lambda leg=leg: loop.flight(leg, usd.result(), pool.submit))
    room_key = ('room', stay, go, back)
    if room_key not in MEMO:
        room = [pool.submit(f) for f in rooms.searches(stay, go)]
        jobs['room'] = pool.submit(lambda: ([p for j in room for p in j.result() or []], all(j.result() is not None for j in room), []))
    spot = pool.submit(memo, ('spot', stay), lambda: S.locate(stay))
    done = {k: j.result() for k, j in jobs.items()}
    got, whole = {k: v[0] for k, v in done.items()}, {k: v[1] for k, v in done.items()}  # after a failed search, only an exact answer is remembered
    r = {k: memo(('fare', *leg), lambda: _keep(fares.choose(got[k], *leg, usd.result())), lambda v: v['exact'] or whole[k]) for k, leg in legs.items()}
    r['room'] = memo(room_key, lambda: rooms.choose(got['room'], go, back, today, (stay,)), lambda v: v['exact'] == 0 or whole['room'])
    r['steps'] = {k: v[2] for k, v in done.items() if v[2]}  # what was asked for each flight and why it stopped; empty when remembered
    return r, spot.result(), stay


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


def make(frm, to, go, back, people, budget=None, choice=None):
    trip = {'from': frm, 'to': to, 'go': D.date.fromisoformat(str(go)), 'back': D.date.fromisoformat(str(back))}
    nights, n = (trip['back'] - trip['go']).days, int(people)
    if not places.gateway(frm) or not places.gateway(to):
        raise ValueError('We do not know the airport for this place yet.')
    if nights < 1 or n < 1 or trip['go'] < D.date.today():
        raise ValueError('The dates or the number of people do not make a trip.')
    with ThreadPoolExecutor(14) as pool:
        got, spot, stay = look_up(trip, pool)
    n_rooms, cars, days = -(-n // 2), -(-n // 4), nights + 1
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

    L.append(line('bag', must, 'One 15 kg bag for two, both ways', (0, 1250 * 2 * n_rooms, 1500 * 2 * n), 'assumed',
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
    L.append(line('ride_home', must, 'Airport rides at home', (130 * n, 1000 * cars, 2000 * cars), 'assumed', 'Low: metro or bus. Likely: a prepaid taxi, both ways.', ['people']))

    r, dep = got['room'], ['people', 'to', 'go', 'back']
    if r:
        rn = n_rooms * nights
        how = {0: 'dated prices on your nights', 7: 'NEARBY DATE prices, within a week', 21: 'NEARBY DATE prices, within three weeks', None: 'prices, most without a date, so this is an assumed range'}[r['exact']]
        L.append(line('room', must, f'Room in {stay}, {nights} nights', [r[x] * rn for x in ('low', 'likely', 'high')], 'assumed' if r['exact'] is None else 'calculated',
                      f"{r['likely']:,} a room and night before tax, {n_rooms} room(s). Middle of {r['n']} {how}. Rooms of 1,000 to 7,500 only.", dep, r['url'], r['day'], quote=r['quote'], nearby={7: 'within a week', 21: 'within three weeks'}.get(r['exact'])))
        L.append(line('room_tax', must, 'Room tax (GST)', [r[x] * rn * room_tax(r[x]) for x in ('low', 'likely', 'high')], 'assumed' if r['exact'] is None else 'calculated', 'None up to 1,000 a night, 5% up to 7,500, 18% above.', dep, GST, '2026-12-30'))
    else:
        L.append(line('room', must, f'Room in {stay}, {nights} nights', None, None, 'No room price found.', dep))
        L.append(line('room_tax', must, 'Room tax (GST)', None, None, 'Needs the room price.', dep))

    L.append(line('food', daily, 'Food', [x * n * days for x in (500, 900, 2000)], 'assumed', '500 to 2,000 a person and day.', ['people', 'go', 'back']))
    free = max(1, nights - 1)
    L.append(line('local', daily, 'Local travel', [x * cars * free for x in (800, 1500, 2600)], 'assumed', f'{free} day(s) of getting around, {cars} car(s), or two scooters at the low end.', ['people', 'go', 'back']))
    L.append(line('activities', yours, 'Tickets and activities', [x * n for x in (0, 1000, 2500)], 'assumed', 'Take it out if you do not want it.', ['people']))
    L.append(line('insurance', yours, 'Travel insurance', [x * n for x in (0, 300, 500)], 'assumed', 'About 200 to 500 a person.', ['people']))
    L.append(line('seats', yours, 'Choosing seats', [x * n * 2 for x in (0, 300, 1700)], 'assumed', 'Off by default. 200 to 1,700 a seat.', ['people'], on=False))

    L.append(line('reserve', 'reserve', 'Reserve, 10%', (0, 0, 0), 'assumed', 'A tenth of everything above, for delays and surprises.', ['people', 'from', 'to', 'go', 'back']))
    missing = [x['id'] for x in L if x['likely'] is None]
    return add_up(dict(trip=dict({'from': frm, 'to': to}, go=str(trip['go']), back=str(trip['back']), people=n, nights=nights, rooms=n_rooms),
                lines=L, total=None, missing=missing, complete=not missing, flights_and_room=sum(x['likely'] or 0 for x in L if x['id'] in ('flight_out', 'flight_back', 'room')),
                budget=None if budget is None else dict(amount=budget),
                not_checked=['Trains: not checked', 'Seats left on a flight: not checked'],
                flight_times={k: (got[k] or {}).get('flights', [])[:5] for k in ('out', 'back')}, steps=got['steps'], made=D.datetime.now().astimezone().isoformat(timespec='seconds')), choice)
