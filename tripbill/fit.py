"""Which flights are the best value for this person, and why: the price when the page gives one for each flight, the times, the drive, and one airport for both ways.

Every pair of flights gets a number for how much it would bother this person. One point is worth some rupees (our own rule, RATE), so a cheap flight
at a bad hour can lose against one that costs a little more. What the person asked for in the chat (wish) comes before all of this."""
from . import places

# earliest leaving and latest landing that do not bother (hours); drive: how much 10 km of road count
WHO = {'luxury': dict(name='a luxury trip', leave=8, land=21, drive=1), 'elder': dict(name='an elder', leave=9, land=19, drive=2), 'comfort': dict(name='comfort', leave=8, land=21, drive=1),
       'business': dict(name='a business trip', leave=6, land=22, drive=1, there_by=11, back_after=16),
       'usual': dict(name='the best value', leave=7, land=23, drive=.5, hour=.4), 'saving': dict(name='a saving trip', leave=7, land=23, drive=.5)}
# hour: one hour more at the destination is worth 100 rupees a person, because room and food for that day are paid anyway
RATE = {'usual': 250, 'saving': 25}  # rupees a person for one point: an hour too early is two points. All others: 1000


def suits(f, wish, way):
    """Does this flight keep to what the person asked for? wish: {'out': {...}, 'back': {...}} with after and before (leaving), land_by, airline, not_airline."""
    w, leaves = (wish or {}).get(way) or {}, _h(f['leaves'])
    lands = leaves + _long(f)
    return (leaves >= w.get('after', 0) and leaves <= w.get('before', 24) and lands <= w.get('land_by', 48)
            and w.get('airline') in (None, f['airline']) and f['airline'] != w.get('not_airline'))


def _h(s):
    return int(s[:2]) + int(s[3:5]) / 60


def _name(c):
    return places.NAME.get(c) or next((n for n in places.AIR if c in places.codes(n)), c)


def _long(f):
    leaves, lands = _h(f['leaves']), _h(f['lands'])
    return lands - leaves + (24 if lands < leaves else 0)


def _bother(f, w, way, km, fastest):
    leaves, lands = _h(f['leaves']), _h(f['leaves']) + _long(f)
    n = 2 * max(0, w['leave'] - leaves) + 2 * max(0, lands - w['land']) + max(0, _long(f) - fastest) + w['drive'] * km / 10
    n += w.get('hour', 0) * (lands if way == 'out' else 24 - leaves)
    if way == 'out' and 'there_by' in w: n += 2 * max(0, lands - w['there_by'])
    if way == 'back' and 'back_after' in w: n += 2 * max(0, w['back_after'] - leaves)
    return n


def _why(f, w, way, km, other_km):
    leaves, lands = _h(f['leaves']), _h(f['leaves']) + _long(f)
    out = []
    if way == 'out' and 'there_by' in w and lands <= w['there_by']: out.append('you are there in the morning and keep the working day')
    elif way == 'back' and 'back_after' in w and leaves >= w['back_after']: out.append('you keep the last working day')
    if leaves < w['leave']: out.append(f"but it leaves early, at {f['leaves']}")
    elif w['leave'] >= 8: out.append('no early start')
    if lands > w['land']: out.append(f"but it lands late, at {f['lands']}")
    elif w['land'] <= 21: out.append('no late arrival')
    if other_km and km < other_km: out.append(f'the airport with the shorter drive, {km} km and not {other_km}')
    return out


def misses(f, wish, way):
    """How far a flight is from the wish, in hours. The wrong airline counts as two."""
    w, leaves = (wish or {}).get(way) or {}, _h(f['leaves'])
    return (max(0, w.get('after', 0) - leaves) + max(0, leaves - w.get('before', 24)) + max(0, leaves + _long(f) - w.get('land_by', 48))
            + 2 * (w.get('airline') not in (None, f['airline'])) + 2 * (f['airline'] == w.get('not_airline')))


def pick(flights, style, elder, km, wish=None):
    """flights = {'out': [...], 'back': [...]}, km = {airport at the destination: road km to the room}. None without a timetable for both ways. Without a wish also None for a saving trip (the cheapest fare is the point there) and for a usual trip when no flight has its own price."""
    if not flights.get('out') or not flights.get('back') or not km and not wish: return None
    priced = any(f.get('rs') for v in flights.values() for f in v)
    if not elder and not wish and (style == 'saving' or style == 'usual' and not priced): return None
    w, rate = dict(WHO['elder'] if elder else WHO[style]), 1000 if elder else RATE.get(style, 1000)
    kept = {k: [f for f in v if suits(f, wish, k)] for k, v in flights.items()}
    low = {k: min((f for f in v if f.get('rs')), key=lambda f: (f['rs'], _h(f['leaves']) + _long(f) if k == 'out' else -_h(f['leaves'])), default=None) for k, v in flights.items()}
    unmet = [k for k, v in kept.items() if not v]
    flights = {k: v or [min(flights[k], key=lambda f: misses(f, wish, k))] for k, v in kept.items()}
    if elder and style == 'business': w.update(back_after=WHO['business']['back_after'], name='a business trip with an elder')
    far = max(km.values(), default=0)
    top = {k: max((f['rs'] for f in v if f.get('rs')), default=0) for k, v in flights.items()}  # a flight without a price counts as the dearest
    paid = lambda f, k: (f.get('rs') or top[k]) / rate
    fast = {k: min(map(_long, v)) for k, v in flights.items()}
    cost = lambda a, b: (paid(a, 'out') + paid(b, 'back') + _bother(a, w, 'out', km.get(a['to'], far), fast['out']) + _bother(b, w, 'back', km.get(b['frm'], far), fast['back'])
                         + 2 * (a['to'] != b['frm']) + 2 * (a['frm'] != b['to']))
    a, b = min(((a, b) for a in flights['out'] for b in flights['back']), key=lambda p: cost(*p))
    def tell(f, way, port):
        others = [km[x[('to', 'frm')[way == 'back']]] for x in flights[way] if x[('to', 'frm')[way == 'back']] in km]
        c, why = low[way], _why(f, w, way, km.get(port, far), max(others, default=0))
        if f.get('rs') and c and f['rs'] > c['rs']: why.insert(0, f"₹{f['rs'] - c['rs']:,} a person more than the cheapest flight, which {'lands at ' + c['lands'] if way == 'out' else 'leaves at ' + c['leaves']}")
        return dict(f, name=f"{f['airline']}{'' if f['flight'].startswith('of ') else ' ' + f['flight']}, {f['leaves']} {_name(f['frm'])} to {f['lands']} {_name(f['to'])}", why=why, of=len(flights[way]))
    has = [bool(a.get('rs')), bool(b.get('rs'))]
    ask = ['The bill has the fare of these two flights.' if all(has) else 'The bill has the cheapest fare of the day. This flight can cost more.' if not any(has)
           else f"The bill has the fare of the flight {'there' if has[0] else 'back'}. For the way {'back' if has[0] else 'there'} it has the cheapest fare of the day, and the flight named here can cost more."]
    if elder: ask.append('I cannot check if the hotel has a lift, so ask before you book.')
    if style == 'business': ask.append('I cannot check if the hotel gives a GST bill or if the fare can be changed, so ask before you book.')
    if style == 'comfort' and not elder: ask.append('A price does not prove comfort. Read what guests wrote before you book the room.')
    end = lambda f: _h(f['leaves']) + _long(f)
    sooner = [f for f in kept['out'] if f.get('rs') and end(f) <= end(a) - 4] if a.get('rs') else []  # the other side of the trade: at least four hours more there
    more = min(sooner, key=lambda f: (f['rs'], end(f)), default=None)
    if more: more = dict(flight=more['flight'], airline=more['airline'], leaves=more['leaves'], lands=more['lands'], extra=more['rs'] - a['rs'], hours=round(end(a) - end(more)))
    return dict(sooner=more, who='what you asked' if wish else w['name'], unmet=unmet, out=tell(a, 'out', a['to']), back=tell(b, 'back', b['frm']), same_airport=a['to'] == b['frm'], ask=ask)
