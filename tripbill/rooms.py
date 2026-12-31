"""Room prices per room and night, before tax. "Found" needs a date beside the price; the rest can only feed an assumed range."""
import functools
import datetime as D
import difflib
import re
from . import services as S
from .fares import DATE, PRICE, read_date, rupees

_D = r'\d{1,2} [A-Z][a-z]{2}'
EXPEDIA = re.compile(rf'price is ({PRICE})((?: {PRICE})*) total (?:includes taxes (?:&|and) fees )?({_D}(?: \d{{4}})?) - ({_D} \d{{4}})')
PLAIN = re.compile(rf'({PRICE}|\d[\d,]+ INR)\s*(?:per room )?(?:per|a|/) ?night,? ({_D}(?: \d{{4}})?) - ({_D} \d{{4}})')
NOT_A_ROOM = re.compile(r'per person|per head|sharing|dorm|\bbed in\b|\bsave\b|\boff\b|for \d+ (?:nights|rooms)|\bbunk\b', re.I)


@functools.lru_cache(2000)
def dated(url, text, today, tax=1.25):
    """Prices with a check-in date. The first Expedia number is one night before tax. tax: the most the total may be above it (India 1.25, abroad 1.4)."""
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
            if rx is EXPEDIA:
                if 'includes' not in m[0] and tax <= 1.25: continue  # for some countries the page only says "total". Inside India it always says more
                if re.search(r'dorm|hostel|\bbunk', text[max(0, m.start() - 60):m.start()], re.I):
                    continue
                total = rupees(re.findall(PRICE, m[0])[-1])  # the first number must be one night: times nights plus tax gives the total
                least = 1.03  # price equal to the total: tax is already in it, so we would add it twice
                if not least <= total / (rupees(m[1]) * (last - first).days) <= tax:
                    continue
            extra = total / (rupees(m[1]) * (last - first).days) - 1 if rx is EXPEDIA else None
            v = rupees(m[1]) if not m[1].endswith('INR') else int(re.sub(r'\D', '', m[1]))
            out.append(dict(rs=v, day=first, url=url, quote=m[0][:140], tax=extra))
    return out


def undated(text, band=(1000, 7500)):
    """Loose nightly prices, only good enough for an assumed range."""
    v = [rupees(m[1]) for m in re.finditer(rf'({PRICE})\s*(?:per|a|/) ?night', text, re.I) if not NOT_A_ROOM.search(text[max(0, m.start() - 40):m.end() + 20])]
    return [x for x in v if band[0] <= x <= band[1]]


def searches(place, go, country='India'):
    mon = go.strftime('%B %Y')
    return [lambda: S.exa(f'3 star hotels in {place}', 5, 7000, ['expedia.co.in']),
            lambda: S.exa(f'best hotels in {place} {country}', 5, 7000, ['expedia.co.in']),
            lambda: S.exa(f'{place} hotels price {go.day} {mon} total includes taxes & fees', 5, 7000, ['expedia.co.in']),
            lambda: S.tavily(f'{place} 3 star hotel price per night {mon}')]


def _q(v, p):
    v = sorted(v)
    if p == .5:
        return round((v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2)
    return v[round((len(v) - 1) * p)]


def about(url, names):
    """The address must name the place: a search for Calangute also returns hotels in other towns."""
    slug = '-' + '-'.join(re.findall(r'[a-z]+', url.split('/', 3)[-1].lower())) + '-'
    return any('-' + '-'.join(re.findall(r'[a-z]+', n.lower())) + '-' in slug for n in names)


AWAY = re.compile(r"(?:^|- )([^-][^\n]{2,60}?) \d+ min (?:walk|drive) - (\d+(?:\.\d+)?) km")


def same(near, sight):
    """Is this sight the place that was asked for? Small differences in spelling count: Dashashwamedh and Dasaswamedh."""
    a, b = (re.sub(r'[^a-z]', '', s.lower()) for s in (near, sight))
    return bool(a) and (a in b or len(a) > 7 and difflib.SequenceMatcher(None, a, b).ratio() >= .88)


def beside(url, text, near, km=4):
    """A page of one hotel that gives the distance to this place itself, at most 4 km. Its address names the city, not the place."""
    if 'Hotel-Information' not in url: return False
    list_ = text.partition("What's nearby")[2].partition('Getting around')[0]
    return any(same(near, m[1]) and float(m[2]) <= km for m in AWAY.finditer(list_))


def _tax(prices):
    """The middle share of taxes and fees that the pages add to a night, or None."""
    v = [x['tax'] for x in prices if x['tax'] is not None]
    return round(_q([round(1000 * x) for x in v], .5) / 1000, 3) if v else None


def peak(d):
    """New Year prices: 20 December to 5 January."""
    return (d.month, d.day) >= (12, 20) or (d.month, d.day) <= (1, 5)


def choose(pages, go, back, today, names, band=(1000, 7500), near=None, tax=1.25):
    """An ordinary room is 1,000 to 7,500 a night; band sets another class. At least three dated prices, as close to the trip as possible, else an assumed range.
    Prices on the trip nights always count. A nearby New Year price (20 December to 5 January) only counts for a trip that starts in those days."""
    pages = [p for p in pages if about(p[0], names) or near and beside(*p, near)]
    all_ = {(x['rs'], x['day']): x for u, t in pages for x in dated(u, t, today, tax) if band[0] <= x['rs'] <= band[1]}.values()
    all_ = [x for x in all_ if go <= x['day'] < back or peak(x['day']) == peak(go)]
    trip = [x for x in all_ if go <= x['day'] < back]
    pool, exact = trip, 0
    for reach in (7, 21):
        if len(pool) < 3:
            pool, exact = [x for x in all_ if -reach <= (x['day'] - go).days <= reach + (back - go).days], reach
    if len(pool) >= 3:
        v = [x['rs'] for x in pool]
        mid = _q(v, .5)
        best = min(pool, key=lambda x: abs(x['rs'] - mid))
        return dict(likely=mid, low=_q(v, .1), high=_q(v, .9), n=len(pool), exact=exact, day=str(best['day']), url=best['url'], quote=best['quote'], tax=_tax(pool))
    v = [x for _, t in pages for x in undated(t, band)] + [x['rs'] for x in all_]
    if len(v) >= 3:
        return dict(likely=_q(v, .5), low=_q(v, .1), high=_q(v, .9), n=len(v), exact=None, day=None, url=pages[-1][0], quote=None, tax=_tax(all_))
    return None
