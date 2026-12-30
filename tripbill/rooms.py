"""Room prices per room and night, before tax. "Found" needs a date beside the price; the rest can only feed an assumed range."""
import datetime as D
import re
from . import services as S
from .fares import DATE, PRICE, read_date, rupees

_D = r'\d{1,2} [A-Z][a-z]{2}'
EXPEDIA = re.compile(rf'price is ({PRICE})((?: {PRICE})*) total includes taxes (?:&|and) fees ({_D}(?: \d{{4}})?) - ({_D} \d{{4}})')
PLAIN = re.compile(rf'({PRICE}|\d[\d,]+ INR)\s*(?:per room )?(?:per|a|/) ?night,? ({_D}(?: \d{{4}})?) - ({_D} \d{{4}})')
NOT_A_ROOM = re.compile(r'per person|per head|sharing|dorm|\bbed in\b|\bsave\b|\boff\b|for \d+ (?:nights|rooms)|\bbunk\b', re.I)


def dated(url, text, today):
    """Prices with a check-in date. The first Expedia number is one night before tax."""
    out = []
    for rx in (EXPEDIA, PLAIN):
        for m in rx.finditer(text):
            row = text[max(0, m.start() - 40):m.end()]
            if NOT_A_ROOM.search(row if rx is PLAIN else m[0]):
                continue
            last = read_date(m[m.lastindex], today)
            first = read_date(m[m.lastindex - 1], last) if last else None
            if not first or first < today or not 1 <= (last - first).days <= 30:
                continue
            v = rupees(m[1]) if not m[1].endswith('INR') else int(re.sub(r'\D', '', m[1]))
            out.append(dict(rs=v, day=first, url=url, quote=m[0][:140]))
    return out


def undated(text):
    """Loose nightly prices, only good enough for an assumed range."""
    v = [rupees(m[1]) for m in re.finditer(rf'({PRICE})\s*(?:per|a|/) ?night', text, re.I) if not NOT_A_ROOM.search(text[max(0, m.start() - 40):m.end() + 20])]
    return [x for x in v if 1000 <= x <= 7500]


def searches(place, go):
    mon = go.strftime('%B %Y')
    return [lambda: S.exa(f'3 star hotels in {place}', 5, 8000, ['expedia.co.in']),
            lambda: S.exa(f'{place} hotels price {go.day} {mon} total includes taxes & fees', 5, 8000, ['expedia.co.in']),
            lambda: S.tavily(f'{place} 3 star hotel price per night {mon}')]


def _q(v, p):
    v = sorted(v)
    return v[round((len(v) - 1) * p)]


def choose(pages, go, back, today):
    """An ordinary room (1,000 to 7,500 a night): dated on the trip nights, else within a week, else an assumed range."""
    all_ = {(x['rs'], x['day']): x for u, t in pages for x in dated(u, t, today) if 1000 <= x['rs'] <= 7500}.values()
    trip = [x for x in all_ if go <= x['day'] < back]
    near = [x for x in all_ if abs((x['day'] - go).days) <= 7 or go <= x['day'] < back]
    pool, exact = (trip, True) if len(trip) >= 3 else (near, False)
    if pool:
        v = [x['rs'] for x in pool]
        mid = _q(v, .5)
        best = min(pool, key=lambda x: abs(x['rs'] - mid))
        return dict(likely=mid, low=_q(v, .1), high=_q(v, .9), n=len(pool), exact=exact, day=str(best['day']), url=best['url'], quote=best['quote'])
    v = [x for _, t in pages for x in undated(t)]
    if len(v) >= 3:
        return dict(likely=_q(v, .5), low=_q(v, .1), high=_q(v, .9), n=len(v), exact=None, day=None, url=pages[-1][0], quote=None)
    return None
