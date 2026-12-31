"""Which flights suit this person, and why. Price is not a factor here: times, the drive, and one airport for both ways are.

Every pair of flights gets a number for how much it would bother this person. The lowest wins, and the reasons are said in words."""
from . import places

# earliest leaving and latest landing that do not bother (hours); drive: how much 10 km of road count
WHO = {'elder': dict(name='an elder', leave=9, land=19, drive=2), 'comfort': dict(name='comfort', leave=8, land=21, drive=1),
       'business': dict(name='a business trip', leave=6, land=22, drive=1, there_by=11, back_after=16)}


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


def pick(flights, style, elder, km):
    """flights = {'out': [...], 'back': [...]}, km = {airport at the destination: road km to the room}. None for a usual or saving trip (the cheapest fare is the point there) and without a timetable for both ways."""
    if not elder and style not in WHO: return None
    if not flights.get('out') or not flights.get('back') or not km: return None
    w = dict(WHO['elder'] if elder else WHO[style])
    if elder and style == 'business': w.update(back_after=WHO['business']['back_after'], name='a business trip with an elder')
    far = max(km.values())
    fast = {k: min(map(_long, v)) for k, v in flights.items()}
    cost = lambda a, b: (_bother(a, w, 'out', km.get(a['to'], far), fast['out']) + _bother(b, w, 'back', km.get(b['frm'], far), fast['back'])
                         + 2 * (a['to'] != b['frm']) + 2 * (a['frm'] != b['to']))
    a, b = min(((a, b) for a in flights['out'] for b in flights['back']), key=lambda p: cost(*p))
    def tell(f, way, port):
        others = [km[x[('to', 'frm')[way == 'back']]] for x in flights[way] if x[('to', 'frm')[way == 'back']] in km]
        return dict(f, name=f"{f['airline']} {f['flight']}, {f['leaves']} {_name(f['frm'])} to {f['lands']} {_name(f['to'])}", why=_why(f, w, way, km.get(port, far), max(others, default=0)), of=len(flights[way]))
    ask = ['The bill has the cheapest fare of the day. This flight can cost more.']
    if elder: ask.append('I cannot check if the hotel has a lift, so ask before you book.')
    if style == 'business': ask.append('I cannot check if the hotel gives a GST bill or if the fare can be changed, so ask before you book.')
    if style == 'comfort' and not elder: ask.append('A price does not prove comfort. Read what guests wrote before you book the room.')
    return dict(who=w['name'], out=tell(a, 'out', a['to']), back=tell(b, 'back', b['frm']), same_airport=a['to'] == b['frm'], ask=ask)
