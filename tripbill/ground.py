"""Train and bus fares inside India, read from the pages of ticket sites. Only used when the person asks for a train, a bus or a cheaper trip.

A page says what a class costs on this route, not what is free on one day, so the bill says that seats are not checked."""
import re
from statistics import median_low

from . import change, fares, places, services as S

KINDS = {'train': ('AC train (3A)', ('3A', 'CC')), 'second': ('AC train, 2 tier (2A)', ('2A',)), 'first': ('AC train, first class (1A)', ('1A',)), 'sleeper': ('Sleeper train, no AC (SL)', ('SL',)), 'bus': ('Bus', ())}
RUPEE = r'(?:₹|Rs\.?|INR)\s?'
CLASS = re.compile(rf'\b(1A|2A|3A|3E|SL|CC|EC|2S)\s*[:|]?\s*{RUPEE}(\d[\d,]*)')
START = re.compile(rf'(?:\bfrom|\bstarts?(?: at| from| @)?|\bstarting(?: at| from| price)?|cheapest bus ticket price)\s*[|:]?\s*{RUPEE}(\d[\d,]*)', re.I)
HOURS = re.compile(r'\b(\d{1,2})\s?h(?:ours?|rs?)?\b\W{0,4}(\d{1,2})\s?m', re.I)

SELL = r'(?:^|\.)(?:redbus|abhibus|easemytrip|intrcity|goibibo|ixigo|flixbus|makemytrip|zingbus|nuego|railyatri|paytm|confirmtkt|cleartrip|yatra)\.'  # a bus price in a travel story is no ticket: one said 5,500 for Delhi to Goa


def about(url, text, a, b):
    """Is this page about the way from a to b? Its address or its first words must name both, in this order."""
    name = lambda p: fares.CITY.get(p) or re.compile(rf'\b{re.escape(p)}\b', re.I)  # a town without an airport is not in that table
    a, b = name(a), name(b)
    for x in (re.sub(r'[^a-z]+', ' ', url.lower().split('/', 3)[-1]), text[:220]):
        i, j = a.search(x), b.search(x)
        if i and j and i.start() < j.start(): return True
    return False


def read(kind, pages, a, b):
    """One row for each site: rupees for one person and one way, the words of the page, and the hours when it says them."""
    out = {}
    for url, text in pages or []:
        if not about(url, text, a, b) or kind == 'bus' and not re.search(SELL, url.split('/')[2]): continue
        hits = []
        if kind == 'bus':
            hits = [(int(m[1].replace(',', '')), max(0, m.start() - 30), m.end()) for m in START.finditer(text)][:1]
        else:
            for cls in KINDS[kind][1]:  # a chair car only when no train on the page has a 3A coach
                hits = [(int(m[2].replace(',', '')), m.start(), m.end()) for m in CLASS.finditer(text) if m[1] == cls and not re.search(r'tatkal\W*$', text[max(0, m.start() - 12):m.start()], re.I)]
                if hits: break
        hits = [h for h in hits if 90 <= h[0] <= (9000 if kind == 'first' else 6000)]
        if not hits: continue
        rs = median_low([h[0] for h in hits])  # the page also has slower and shorter trains: the middle one is the usual fare
        _, s, e = next(h for h in hits if h[0] == rs)
        times = [int(m[1]) + int(m[2]) / 60 for m in HOURS.finditer(text)]
        row = dict(rs=rs, url=url, quote=re.sub(r'\s+', ' ', text[s:e]).strip(), hours=round(median_low(times)) if times else None)
        out.setdefault(fares.site(url), row)
    return sorted(out.values(), key=lambda r: r['rs'])


def query(kind, a, b):
    return f'{a} to {b} bus ticket price starting from' if kind == 'bus' else f'{a} to {b} train ticket fare sleeper 3A 2A price'


def fare(kind, a, b, memo):
    """The direct way, or the best one with a change when no page sells a direct one."""
    found = direct(kind, a, b, memo)
    if found or places.country(a) != 'IN' or places.country(b) != 'IN': return found
    return memo(('change', kind, a, b), lambda: change.fare(kind, a, b, lambda k, x, y: direct(k, x, y, memo)))


def direct(kind, a, b, memo):
    """{likely, low, high, sites, hours, url, quote}. None when no page has a fare, or for another country."""
    if places.country(a) != 'IN' or places.country(b) != 'IN': return None
    pages = memo(('ground', kind == 'bus', a, b), lambda: S.exa(query(kind, a, b), 5, 6000))
    rows = read(kind, pages, a, b)
    if not rows: return None
    mid = median_low([r['rs'] for r in rows]) if kind == 'bus' else rows[-1]['rs']  # trains: the dearest site, because the lower ones also count shorter ways. So no saving is made too big
    r = next(r for r in rows if r['rs'] == mid)
    hours = [x['hours'] for x in rows if x['hours']]
    return dict(kind=kind, name=KINDS[kind][0], likely=mid, low=rows[0]['rs'], high=rows[-1]['rs'], sites=len(rows), hours=median_low(hours) if hours else None, url=r['url'], quote=r['quote'],
                offers=[dict(seller=fares.site(x['url']), rs=x['rs'], url=x['url'], quote=x['quote'], day=None) for x in rows])
