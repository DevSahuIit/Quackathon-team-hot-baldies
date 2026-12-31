"""Real hotels to choose from, read from the pages the room price already came from. Nothing is searched for this.

One hotel is one Expedia page with a name, a dated price for one night and "What's nearby": the sights with minutes and kilometres."""
import datetime as D
import re
from collections import Counter
from . import rooms, services as S

NAME = re.compile(r'(?:^| )# (.+?) (?:Property class|#)')
RATE = re.compile(r'\b(10|\d(?:\.\d)?) out of 10')
NEAR = re.compile(r"(?:^|- )([^-][^\n]{2,60}?) (\d+) min (walk|drive) - (\d+(?:\.\d+)?) km")
PORT = re.compile(r'\b(GOI|GOX)\b[^)]*\) (\d+) min drive')

KNOWN = re.compile(r'Beach|Lake|Fort|Palace|Mahal|Ghat|Temple|Old Town|Mall Road|Chowk|Charminar|IT Park|Convention Centre')


def search(place, go, country=''):
    """One more search, only when the person is asked to choose a hotel: single hotel pages, not lists. The facts are in the first 4,100 characters, and Produck cuts replies at 50,000."""
    return S.exa(f"{place}{country} hotel {go:%B %Y} price per night, reviews, what's nearby", 8, 4300, ['expedia.co.in'])


def read(pages, today, go=None, most=20000, tax=1.25):
    """One dict for each hotel with a dated price of 1,000 to 20,000 a night. Pages without a price or a date are left out.
    go: the first night. Then only prices within three weeks count, the closest first, and a New Year price only for a New Year trip, as for the usual room."""
    out = {}
    for url, text in pages:
        name = NAME.search(text[:400])
        price = [p for p in rooms.dated(url, text, today, tax) if 1000 <= p['rs'] <= most] if 'Hotel-Information' in url and name else None
        if price and go: price = sorted((p for p in price if abs((p['day'] - go).days) <= 21 and rooms.peak(p['day']) == rooms.peak(go)), key=lambda p: abs((p['day'] - go).days))
        if not price: continue
        p, rate, near = price[0], RATE.search(text), {}
        for m in NEAR.finditer(text.partition("What's nearby")[2].partition('Getting around')[0]):
            near[m[1].strip(' -')] = dict(minutes=int(m[2]), by=m[3], km=float(m[4]))
        out[url.split('?')[0].rsplit('/', 1)[-1]] = dict(name=name[1].strip(), rs=p['rs'], day=str(p['day']), url=url, quote=p['quote'], tax=p['tax'],
                                                       rating=float(rate[1]) if rate and float(rate[1]) else None, near=near)
    return sorted(out.values(), key=lambda h: h['rs'])


def measure(hotels, near=None):
    """Put the distance to one and the same sight on every hotel: the one most pages name, or the one the person asked for."""
    count = Counter(s for h in hotels for s in h['near'])
    if not count: return None, []
    wanted = [s for s in count if near and rooms.same(near, s)]
    if near and not wanted: return None, []  # no page gives a distance to this place, so none of them can be called near
    known = [s for s in count if KNOWN.search(s) and count[s] >= max(count.values()) / 2]  # a beach says more to a visitor than a road
    sight = max(wanted or known or count, key=lambda s: (count[s], -min(h['near'][s]['km'] for h in hotels if s in h['near'])))
    return sight, [dict(h, away=h['near'].get(sight)) for h in hotels]


def search_luxury(place, go, country=''):
    """Only when somebody asks for luxury: the other searches bring ordinary hotels."""
    return S.exa(f"5 star luxury hotels {place}{country} {go:%B %Y} price per night, reviews, what's nearby", 8, 4300, ['expedia.co.in'])


def worth(h):
    """The price of a night, corrected by what you get for it (our own rule, fixed before any result was seen): every point of rating above 7 is worth
    a fifth more money, every kilometre from the main sight a twentieth less. The hotel with the lowest number is the best value."""
    return h['rs'] * (1 + .05 * (h['away']['km'] if h['away'] else 3)) / (1 + .2 * (h['rating'] - 7))


HOW = {'saving': lambda h: (h['rs'], -h['rating']), 'luxury': lambda h: (-h['rating'], h['away']['km'] if h['away'] else 99, h['rs'])}  # all others: worth


def room(hotels, band, go, back, names, near=None, style='usual', reach=(0, 7)):
    """The hotel in the bill, and the cheapest one beside it: the best value, for a saving trip the cheapest, for luxury the best rated.
    Rated 7 or better by its guests, with a price on the trip nights, else within a week (reach, in days). Its address must name the place, or its page must say that it is within 4 km of the area that was asked for."""
    ok = [h for h in hotels if (h['rating'] or 0) >= 7 and band[0] <= h['rs'] <= band[1] and (h['away'] and h['away']['km'] <= 4 if near else rooms.about(h['url'], names))]
    gap = lambda h: max((go - D.date.fromisoformat(h['day'])).days, (D.date.fromisoformat(h['day']) - back).days + 1, 0)
    for most in reach:
        hit = [h for h in ok if gap(h) <= most]
        if hit: return min(hit, key=HOW.get(style, worth)), min(hit, key=HOW['saving'])
    return None, None


def two(hotels, band):
    """Two good answers to "close or cheap": the closest one, and one that is farther and saves the most. Rated 7 or better.
    When the closest is also the cheapest, the other one is the best rated. None when there is no real choice."""
    ok = [h for h in hotels if h['away'] and (h['rating'] or 0) >= 7 and band[0] <= h['rs'] <= band[1]]
    if len(ok) < 2: return None
    close = min(ok, key=lambda h: (h['away']['km'], -h['rating'], h['rs']))
    rest = [h for h in ok if h['rs'] <= .9 * close['rs'] and h['away']['km'] > close['away']['km']]
    if rest: return close, min(rest, key=lambda h: (h['rs'], h['away']['km'])), 'saves'
    rest = [h for h in ok if h['rating'] > close['rating']]
    return (close, max(rest, key=lambda h: (h['rating'], -h['rs'])), 'rated') if rest else None


SORT = {'price': lambda h: h['rs'], 'distance': lambda h: h['away']['km'] if h['away'] else 1e9, 'rating': lambda h: -(h['rating'] or 0)}
