"""Real hotels to choose from, read from the pages the room price already came from. Nothing is searched for this.

A hotel comes from a card on an Expedia list, see cards(), or from its own Expedia page with a name, a dated price for one night and "What's nearby": the sights with minutes and kilometres."""
import datetime as D
import re
from collections import Counter
from . import rooms, services as S

NAME = re.compile(r'(?:^| )# (.+?) (?:Property class|#)')
RATE = re.compile(r'## Reviews (?:10|\d)(?:\.\d)? (10|\d(?:\.\d)?)(?:\.0)? out of 10(.{0,60})')  # the hotel itself: room types have ratings of their own, often from one guest
FEW = 10  # fewer reviews than this say too little: one happy guest is a 10
CARD = re.compile(r'### (?:\d+\. )?(?=\S)')  # one hotel on a list page
CARD_NAME = re.compile(r'(.{3,90}?) \1 (?:Property class: \d\.\d|\d\.\d star property) ((?:\d[\d.]* km from )?[A-Z][^\d"#₹]{2,40}?) (?=\d|"|Guest |The |\(|\[)')
CARD_RATE = re.compile(r'\b(10|\d(?:\.\d)?)(?:\.0)? out of 10, (?:\w+ ?)*,? ?\(([\d,]+) reviews?\)|\b(10|\d(?:\.\d)?)(?:\.0)? out of 10, \(([\d,]+) reviews?\)')
NEAR = re.compile(r"(?:^|- )([^-][^\n]{2,60}?) (\d+) min (walk|drive) - (\d+(?:\.\d+)?) km")
PORT = re.compile(r'\b(GOI|GOX)\b[^)]*\) (\d+) min drive')

KNOWN = re.compile(r'Beach|Lake|Fort|Palace|Mahal|Ghat|Temple|Old Town|Mall Road|Chowk|Charminar|IT Park|Convention Centre')


def search(place, go, country=''):
    """One more search, only when the person is asked to choose a hotel: single hotel pages, not lists. The facts are in the first 4,100 characters, and Produck cuts replies at 50,000."""
    return S.exa(f"{place}{country} hotel {go:%B %Y} price per night, reviews, what's nearby", 8, 4300, ['expedia.co.in'])


def _rate(text):
    """The rating of the hotel on its own page, or None: not given, or from too few guests."""
    m = RATE.search(text)
    n = m and re.search(r'([\d,]+) (?:external )?reviews?\b', m[2])
    return float(m[1]) if m and float(m[1]) and not (n and int(n[1].replace(',', '')) < FEW) else None


def _best_price(prices, go, most):
    """The dated price of 1,000 to `most` closest to the first night, at most three weeks away; New Year prices only for a New Year trip."""
    v = [p for p in prices if 1000 <= p['rs'] <= most]
    if go: v = sorted((p for p in v if abs((p['day'] - go).days) <= 21 and rooms.peak(p['day']) == rooms.peak(go)), key=lambda p: abs((p['day'] - go).days))
    return v[0] if v else None


def cards(pages, today, go=None, most=20000, tax=1.25):
    """The hotels on list pages. A card has the name twice, the class, the rating with the number of reviews and a dated price, but no distances.
    A card that does not look exactly like this is left out: a price must never go to the hotel beside it."""
    out = []
    for url, text in pages:
        if 'expedia.' not in url or 'Hotel-Information' in url: continue
        for part in CARD.split(text)[1:]:
            name, found = CARD_NAME.match(part), rooms.dated(url, part, today, tax)
            if not name or len(found) != 1 or re.search(r'hostel|\bdorm\b|dormitory', name[1], re.I): continue
            p, m = _best_price(found, go, most), CARD_RATE.search(part[:part.find(found[0]['quote'][:20])])
            if not p: continue
            rate, n = (m[1] or m[3], int((m[2] or m[4]).replace(',', ''))) if m else (0, 0)
            out.append(dict(name=name[1].strip(), rs=p['rs'], day=str(p['day']), url=url, quote=p['quote'], tax=p['tax'], rating=float(rate) if n >= FEW else None, near={}, area=name[2]))
    return out


def _key(name):
    return re.sub(r'[^a-z0-9]', '', name.lower())


def read(pages, today, go=None, most=20000, tax=1.25):
    """One dict for each hotel with a dated price of 1,000 to 20,000 a night. Pages without a price or a date are left out.
    go: the first night. Then only prices within three weeks count, the closest first, and a New Year price only for a New Year trip, as for the usual room."""
    out = {}
    for url, text in pages:
        name = NAME.search(text[:400])
        p = _best_price(rooms.dated(url, text, today, tax), go, most) if 'Hotel-Information' in url and name else None
        if not p: continue
        near = {}
        for m in NEAR.finditer(text.partition("What's nearby")[2].partition('Getting around')[0]):
            near[m[1].strip(' -')] = dict(minutes=int(m[2]), by=m[3], km=float(m[4]))
        out[_key(name[1])] = dict(name=name[1].strip(), rs=p['rs'], day=str(p['day']), url=url, quote=p['quote'], tax=p['tax'],
                                  rating=_rate(text), near=near)
    away = lambda h: abs((D.date.fromisoformat(h['day']) - go).days) if go else 0
    for c in cards(pages, today, go, most, tax):  # the same hotel on both: the price closer to the first night, the distances of its own page
        k = _key(c['name']); h = out.get(k)
        if not h: out[k] = c; continue
        rating = h['rating'] or c['rating']
        out[k] = dict(c if away(c) < away(h) else h, near=h['near'], rating=rating, area=c['area'])
    return sorted(out.values(), key=lambda h: h['rs'])


def measure(hotels, near=None):
    """Put the distance to one and the same sight on every hotel: the one most pages name, or the one the person asked for."""
    count = Counter(s for h in hotels for s in h['near'])
    if not count: return None, [] if near else [dict(h, away=None) for h in hotels]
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


OTHER_DAY = 1.25  # what we allow for a price that is not for the trip nights
HOW = {'saving': lambda h: (h['rs'], -h['rating']), 'luxury': lambda h: (-h['rating'], h['away']['km'] if h['away'] else 99, h['rs'])}  # all others: worth


def room(hotels, band, go, back, names, near=None, style='usual', reach=(0, 7)):
    """The hotel in the bill, and the cheapest one beside it: the best value, for a saving trip the cheapest, for luxury the best rated.
    Rated 7 or better by its guests, with a price on the trip nights, else within a week (reach, in days). Its address must name the place, or its page must say that it is within 4 km of the area that was asked for."""
    ok = [h for h in hotels if (h['rating'] or 0) >= 7 and band[0] <= h['rs'] <= band[1] and (h['away'] and h['away']['km'] <= 4 if near else rooms.about(h['url'], names))]
    gap = lambda h: max((go - D.date.fromisoformat(h['day'])).days, (D.date.fromisoformat(h['day']) - back).days + 1, 0)
    for most in reach:  # a price on the nights goes first, also when another day is cheaper: the bill names that hotel beside it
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
