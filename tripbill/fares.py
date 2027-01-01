"""One-way fares per person, read by plain code, no AI. When it is unclear what a price means, it is refused.

Only row layouts we have seen are read. Each price belongs to one date. The direction comes from the row itself,
else from the last "X to Y" before it, else from the address of the page."""
import datetime as D
import functools
import json
import re
from concurrent.futures import ThreadPoolExecutor
from . import apps, places, services as S, world
from .places import AIR, codes

OLDEST = 14  # days: older copies of a page are refused
M = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()
W = 'mon tue wed thu fri sat sun'.split()
_W = r'(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*'
_M = r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*'
_Y = r"(?:,?\s+(?:20\d\d(?!\d)|2[5-9](?![\d,:])))?"
DATE = rf'(?:\b{_W},?\s+)?(?:(?<!\d)\d{{1,2}}(?:st|nd|rd|th)?\s+{_M}\b{_Y}|\b{_M}\.?\s+\d{{1,2}}(?!\d){_Y})(?:,\s*{_W})?'
PRICE = r'(?:₹|\bRs\.?|\bINR)\s?\d[\d,]*(?:\.\d+)?'
CITY, CODE, _built = {}, {}, [None]


def names():
    """The patterns for every place in the tables, made again when places.learn() added one."""
    global _any, PAIR, OTHER
    if _built[0] == places.VERSION[0]: return
    CITY.update({n: re.compile(rf'(?<![a-z])(?:{v[1]})(?![a-z])', re.I) for n, v in AIR.items() if n not in CITY})
    for n, v in AIR.items():
        for c in v[0].split(): CODE.setdefault(c, n)
    _any = '|'.join(v[1] for v in AIR.values())
    PAIR = re.compile(rf'(?<![a-z])({_any})\s*(?:\([^)]{{2,12}}\))?\s*(?:to|→|–|->|-)\s*({_any})(?![a-z])', re.I)
    # a route with a place we do not know: "Delhi - Dubai", "Frankfurt to Goa". Ordinary words before or after "to" are not places.
    OTHER = re.compile(rf'(?<![A-Za-z])((?i:{_any}))\s*(?:\([^)]{{2,12}}\))?\s+(?:to|-|–)\s+([A-Z][a-z]+)|(?<![A-Za-z])([A-Z][a-z]+)\s+(?:to|-|–)\s+((?i:{_any}))(?![a-z])')
    _built[0] = places.VERSION[0]


names()
NO_PLACE = set('Flight Flights Fly Flying Welcome Travel Trip Trips Back Cheap Cheapest Guide Fare Fares Ticket Tickets Return Book Booking How Way Distance Route Routes '
               'Airport Airlines Air India Express Indi Indigo Akasa Time Schedule Status Non Direct One Best Hotels Search Find View Check Next Get Search Holiday Compare '
               'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec January February March April June July August September October November December Mon Tue Wed Thu Fri Sat Sun'.split())
HEADING = re.compile(r'([A-Za-z][A-Za-z0-9 ]{2,40}):(?=\s)')
CPAIR = re.compile(r'\b([A-Z]{3})\s*(?:to|→|–|-|->)\s*([A-Z]{3})\b')
MENU = re.compile(r'one[- ]?way\s*[|/,]?\s*round[- ]?trip\s*[|/,]?\s*(?:multi[- ]?city)?', re.I)
NOT_A_FARE = re.compile(r'round[- ]?trip|\breturn\b|two[- ]?way|\bsave\b|\boff\b|cashback|discount|coupon|\bemi\b|/\s?month|per month|'
                        r'total for|\b\d+ (?:travell?ers|adults|people|passengers|persons)|business|first class|premium|\bfee\b|\bbag', re.I)


RATES = {}  # (currency, day): rupees


def in_rupees(cur, amount):
    """A price in another currency, with the rate of today. None without a rate: then the price is not used."""
    if cur not in {v[1] for v in world.LAND.values()}: return None
    key = (cur, str(D.date.today()))
    if not RATES.get(key): RATES[key] = S.rate(cur)
    return RATES[key] and round(amount * RATES[key])


def rupees(s):
    return int(float(re.sub(r'[^\d.]', '', re.sub(r'^\D+', '', s)) or 0))


def read_date(s, want):
    """The date written in s, or None when the weekday or the year does not fit. No year means the one next to the trip."""
    x = s.lower()
    m = re.search(rf'(\d{{1,2}})(?:st|nd|rd|th)?\s+({_M})', x) or re.search(rf'({_M})\.?\s+(\d{{1,2}})', x)
    a, b = m.groups()
    d, mo = (int(a), b) if a.isdigit() else (int(b), a)
    y = re.search(r'\s(20\d\d|2[5-9])\s*(?:,|$)', x[m.end():] + ' ')
    mo = M.index(mo[:3]) + 1
    try:
        if y:
            got = D.date(int(y[1]) if len(y[1]) == 4 else 2000 + int(y[1]), mo, d)
        else:
            got = min((D.date(want.year + k, mo, d) for k in (-1, 0, 1)), key=lambda t: abs((t - want).days))
    except ValueError:
        return None
    w = re.search(rf'\b({_W})\b', x)
    return None if w and W[got.weekday()] != w[1][:3] else got


def city_of(word):
    return next((n for n, r in CITY.items() if r.search(word)), None)


def url_leg(url):
    """The two places named in the address, in order. None when there are not exactly two."""
    path = url.split('/', 3)[-1]
    hits = sorted((m.start(), n) for n, r in CITY.items() for m in r.finditer(path))
    names = list(dict.fromkeys(n for _, n in hits))
    return tuple(names) if len(names) == 2 else None


def old_page(url, text, want, today):
    years = [int(y) for y in re.findall(r'(?<!\d)20[12]\d(?!\d)', url)]
    if years and want.year not in years:
        return True
    same = {int(y) for y in re.findall(rf'{want.strftime("%b")}[a-z]*,?\s+(20\d\d)', text, re.I)}
    if same and want.year not in same:
        return True
    m = re.search(rf'(?:checked|updated|as of|seen)\D{{0,15}}?({_M})\s+(20\d\d)', text, re.I)
    if m and (today.year - int(m[2])) * 12 + today.month - 1 - M.index(m[1][:3].lower()) > 1:
        return True
    return False


def page_date(text, today):
    """(date, words) the page gives for its own prices, or (None, None)."""
    for words in (r'last updated (?:at|on)?', r'\bas (?:on|of)'):
        m = re.search(rf'{words}:?\s*(\d{{1,2}}\s+{_M}\s+20\d\d)', text, re.I)
        d = m and read_date(m[1], today)
        if d:
            return d, f'its prices are from {d.day} {d:%b %Y}'
    return None, None


def url_airports(url, a, b):
    """The airports in the address, like "udaipur-udr-to-navi-mumbai-nmi". None when it does not name both."""
    words = [w.upper() for w in re.findall(r'[a-z]+', url.split('/', 3)[-1].lower())]
    x, y = [w for w in words if w in codes(a)], [w for w in words if w in codes(b)]
    return (x[0], y[0]) if x and y else None


def near_words(text, s, e):
    """The words that belong to this row: back to the last full stop or price, forward to the next one."""
    before = re.split(rf'\.\s|{PRICE}', text[max(0, s - 70):s])[-1]
    after = re.split(rf'\.\s|{PRICE}|{DATE}', text[e:e + 30], flags=re.I)[0]
    return before + ' ~ ' + after


def exa_table(url, text, a, b, want, usd):
    """Exa's page for one route and one exact day. Direction, day and airport are in every row."""
    m = re.search(r'exa\.ai/library/flights/trip/([A-Z,]+)-([A-Z,]+)\?date=(\d{4}-\d\d-\d\d)', url)
    if not m or m[3] != str(want) or not set(m[1].split(',')) & set(codes(a)) or not set(m[2].split(',')) & set(codes(b)):
        return [], []
    head = re.search(DATE, text[:300], re.I)
    if (head and read_date(head[0], want) != want) or re.search(r'round trip', text[:300], re.I):
        return [], []
    fares, flights = [], []
    for r in re.finditer(r'\| ([A-Z0-9]{2} \d+) \| ([^|]+?) \| (\d\d:\d\d) \| (\d\d:\d\d)[^|]*\| ([^|]+?) \| ([A-Z]{3}) → ([A-Z]{3}) \|(?: (~?)\$(\d+) \|)?', text):
        if r[6] not in codes(a) or r[7] not in codes(b):
            continue
        flights.append(dict(flight=r[1], airline=r[2].split(' (')[0], leaves=r[3], lands=r[4], takes=r[5], frm=r[6], to=r[7]))  # the table has only flights without a stop
        if r[9] and not r[8] and usd:
            fares.append(dict(rs=round(int(r[9]) * usd), day=want, airport=(r[6], r[7]), quote=f'{r[1]} {r[6]} → {r[7]} ${r[9]}'))
            flights[-1].update(rs=fares[-1]['rs'], quote=fares[-1]['quote'], url=url)
    return fares, flights


IGNAV = 'https://ignav.com/'


def ignav(a, b, day):
    """Every flight of one day from Ignav, a service for flight prices, as (address, text) for each pair of airports. [] when this computer cannot ask it."""
    ask = lambda x, y: apps.run('IGNAV_FLIGHTS_SEARCH_ONE_WAY_FARES', dict(origin=x, destination=y, departure_date=str(day), market='IN', adults=1), 11)  # it takes 4 to 10 seconds. A slow airport does not lose the others: they are handed over together after 11
    pairs = [(x, y) for x in codes(a)[:2] for y in codes(b)[:2]]
    with ThreadPoolExecutor(len(pairs)) as pool: got = list(pool.map(lambda p: ask(*p), pairs))
    for (x, y), r in zip(pairs, got):
        if isinstance(r, dict): S.DATED[f'{IGNAV}#{x}-{y}-{day}'] = r.get('kept') or str(D.date.today())
    return [(f'{IGNAV}#{x}-{y}-{day}', json.dumps(r)) for (x, y), r in zip(pairs, got) if isinstance(r, dict) and r.get('itineraries')]


def ignav_table(text, a, b, want):
    """(fares, flights without a stop). Only prices in rupees that Ignav calls verified, for one adult, on this day, between these cities."""
    fares, flights = [], []
    try: rows = json.loads(text)['itineraries']
    except (ValueError, KeyError, TypeError): return [], []
    for r in rows:
        try:
            legs, cost = r['outbound']['segments'], r['price']
            x, z = legs[0], legs[-1]
            go, end = (D.datetime.fromisoformat(t) for t in (x['departure_time_local'], z['arrival_time_local']))
            frm, to, rs = x['departure_airport'], z['arrival_airport'], round(cost['amount'])
            if cost['currency'] != 'INR' or cost['status'] != 'verified' or r['cabin_class'] != 'economy' or r['requires_self_transfer'] or go.date() != want or frm not in codes(a) or to not in codes(b) or not 1200 <= rs <= 400000: continue
            number, long = f"{x['marketing_carrier_code']} {x['flight_number']}", r['outbound']['duration_minutes']
        except (KeyError, TypeError, ValueError, IndexError): continue
        stops = len(legs) - 1
        quote = f"{r['outbound']['carrier']} {number}, {go:%a, %-d %b %Y, %H:%M} {frm} to {end:%H:%M} {to}, {f'{stops} stop' + 's' * (stops > 1) if stops else 'nonstop'}, one way ₹{rs:,}, verified"
        fares.append(dict(rs=rs, day=want, airport=(frm, to), quote=quote, live=True))
        if not stops: flights.append(dict(flight=number, airline=r['outbound']['carrier'], leaves=f'{go:%H:%M}', lands=f'{end:%H:%M}', takes=f'{long // 60}h {long % 60}m', frm=frm, to=to, rs=rs, quote=quote))
    return fares, flights


def other_routes(text):
    known = [m.span() for m in PAIR.finditer(text)]
    return [(m.start(), '?', '?') for m in OTHER.finditer(text)
            if (m[2] or m[3]) not in NO_PLACE and not city_of(m[2] or m[3]) and not any(s < m.end() and m.start() < e for s, e in known)]


@functools.lru_cache(4000)
def read_once(url, text, a, b, want):
    """page_fares, remembered during one bill: the same pages are looked at again after every search."""
    return page_fares(url, text, a, b, want)


@functools.lru_cache(600)
def scan(url, text, a, b, version):
    """What stands on the page, whatever day is asked for: this is the slow part, so each page is read once. version: grows when a place is learned."""
    text = MENU.sub(lambda m: ' ' * len(m[0]), text)
    out, used, leg = [], [], url_leg(url)
    marks = sorted([(m.start(), city_of(m[1]), city_of(m[2])) for m in PAIR.finditer(text)] +
                   other_routes(text) +
                   [(m.start(), CODE[m[1]], CODE[m[2]]) for m in CPAIR.finditer(text) if m[1] in CODE and m[2] in CODE])

    def way(pos):
        last = [x for x in marks if x[0] <= pos]
        return last[-1][1:] if last else leg

    heads = [(m.start(), m.end(), bool(NOT_A_FARE.search(m[1]))) for m in HEADING.finditer(text) if not re.search(r'depart|seen|from$', m[1], re.I)]

    def under_bad_heading(pos):
        """A heading like "Round trip fares:" counts until the next heading or the next route."""
        last = [h for h in heads if h[1] <= pos]
        return bool(last) and last[-1][2] and not any(last[-1][1] < x[0] <= pos for x in marks)

    from_url = url_airports(url, a, b)

    def add(m, day, price, own=None, airport=None, cur=None):
        if any(s < m.end() and m.start() < e for s, e in used):
            return
        used.append(m.span())
        good = (own or way(m.start())) == (a, b) and not NOT_A_FARE.search(near_words(text, *m.span())) and bool(own or not under_bad_heading(m.start()))
        ago = re.search(r'^\W*Seen:\s*(\w+ \w+ ago)', text[m.end():m.end() + 40], re.I)
        out.append((day, price, cur, own, good, dict(airport=airport or from_url, by_address=not airport and bool(from_url), quote=m[0][:140], seen=f'"Seen: {ago[1]}"' if ago else None)))

    # 1. rows that name both airports: "Delhi (DEL) to Goa (GOX) ... Depart: Fri, Jan 08 2027 ... From ₹9,438"
    for m in re.finditer(rf'\(([A-Z]{{3}})\)\s*(?:to|\|)\s*[A-Za-z ]+\(([A-Z]{{3}})\)(?:(?!₹|\([A-Z]{{3}}\)).){{0,60}}?Depart:\s*({DATE})(?:(?!Depart|\([A-Z]{{3}}\)).){{0,45}}?({PRICE})', text, re.I):
        add(m, m[3], m[4], (CODE.get(m[1]), CODE.get(m[2])), (m[1], m[2]))
    #    "DEL–GOI, Fri, Jan 08 2027: From ₹9,438"
    for m in re.finditer(rf'\b([A-Z]{{3}})\s?[–-]\s?([A-Z]{{3}}),\s*((?i:{DATE})):\s*From\s*({PRICE})', text):
        add(m, m[3], m[4], (CODE.get(m[1]), CODE.get(m[2])), (m[1], m[2]))
    #    the same row of an airline in its own currency: "ORY–FCO, 15 Jan 2027: From EUR56". Only one date, so one way
    for m in re.finditer(rf'\b([A-Z]{{3}})\s?[–-]\s?([A-Z]{{3}}),\s*((?i:{DATE})):\s*From\s*(?!INR)([A-Z]{{3}})\s?(\d[\d,]*(?:\.\d+)?)', text):
        add(m, m[3], m[5], (CODE.get(m[1]), CODE.get(m[2])), (m[1], m[2]), m[4])
    # 2. "₹ 8,256 Oneway fare on 8 January", "₹7,485 on 11 Jan"
    for m in re.finditer(rf'({PRICE})\s*(?:one-?\s?way fare\s*)?on\s+({DATE})', text, re.I):
        add(m, m[2], m[1])
    #    "₹ 7,242 New Delhi to Goa (South) , 8 Jan"
    for m in re.finditer(rf'({PRICE})\s+({_any})\s*(?:\([^)]*\))?\s+to\s+({_any})\s*(?:\([^)]*\))?\s*,\s*({DATE})', text, re.I):
        add(m, m[4], m[1], (city_of(m[2]), city_of(m[3])))
    # 3. calendars: runs of date, price, date, price. A run that starts with a price is refused: the order is unclear.
    toks = sorted([(m.start(), m.end(), 'd') for m in re.finditer(DATE, text, re.I)] + [(m.start(), m.end(), 'p') for m in re.finditer(PRICE, text)])
    toks = [t for t in toks if not any(s < t[1] and t[0] < e for s, e in used)]
    run = []
    for t in toks + [(10 ** 9, 10 ** 9, 'x')]:
        if run and (t[2] == 'x' or not re.fullmatch(r'[\s|:]*(?:Fare From|From)?[\s|:]*', text[run[-1][1]:t[0]]) or t[2] == run[-1][2]):
            if run[0][2] == 'd' and not re.search(rf'{DATE}\s*[-–]\s*$', text[max(0, run[0][0] - 40):run[0][0]], re.I):
                head = re.split(rf'\.\s|{PRICE}', text[max(0, run[0][0] - 70):run[0][0]])[-1]  # a heading counts for its whole list
                for x, y in zip(run[::2], run[1::2]) if not NOT_A_FARE.search(head) else ():
                    m = re.compile(r'.*', re.S).match(text, x[0], y[1])
                    add(m, text[x[0]:x[1]], text[y[0]:y[1]])
            run = []
        run.append(t)
    return text, tuple(out)


def page_fares(url, text, a, b, want, today=None):
    """Every fare on a seller's page that clearly runs from a to b."""
    today = today or D.date.today()
    names()
    least, most = (1200, 60000) if places.country(a) == places.country(b) == 'IN' else (1500, 400000)  # outside this it is a fee, a discount or a group
    if re.search(r'round-?trip|return-flight', url, re.I) or old_page(url, text, want, today):
        return []
    text, rows = scan(url, text, a, b, places.VERSION[0])
    out = []
    for day, price, cur, own, good, more in rows:
        d, v = read_date(day, want), rupees(price)
        if cur:
            if not d or abs((d - want).days) > 3 or own != (a, b): continue  # no rate is asked for a price that cannot count
            v = in_rupees(cur, float(price.replace(',', ''))) or 0
        if d and least <= v <= most and good: out.append(dict(rs=v, day=d, **more))
    date, words = page_date(text, today)
    if not date and out and min(x['day'] for x in out) < today:  # a price calendar starts on the day it was made
        date = min(x['day'] for x in out)
        words = f'its calendar starts on {date.day} {date:%b %Y}'
    if date: S.DATED[url] = str(date)  # what the page says itself counts more than the day of the copy
    if date and (today - date).days > OLDEST:
        return []
    return [dict(x, seen=x['seen'] or words) for x in out]


def site(url):
    return re.sub(r'^(?:www|flights|m)\.', '', url.split('/')[2])


def summary(found):
    """found: (url, rupees). One number per seller, a range when sellers are more than 1.5 times apart."""
    by = {}
    for u, v in found:
        by.setdefault(site(u), []).append(v)
    low = sorted(min(v) for v in by.values())
    mid = low[(len(low) - 1) // 2]
    return dict(sellers=len(by), low=low[0], high=low[-1], likely=mid, range=low[-1] > 1.5 * low[0])


SELLERS = ['makemytrip.com', 'ixigo.com', 'easemytrip.com', 'airindiaexpress.com', 'goibibo.com', 'cleartrip.com']


def searches(a, b, want):
    mon = want.strftime('%B %Y')
    return [lambda: S.exa(f'{a} to {b} flights {want.day} {mon}'),
            lambda: S.exa(f'{a} to {b} flights fare calendar', 3, domains=['airindiaexpress.com']),
            lambda: S.exa(f'{a} to {b} flights {want.day} {mon} fare', 8, 4500, ['ixigo.com', 'makemytrip.com']),
            lambda: S.tavily(f'{a} to {b} flights one way fare by date {mon}'),
            lambda: S.tavily(f'{a} to {b} flight fare calendar {mon}', domains=SELLERS),
            lambda: S.exa(f'cheap flights from {a} to {b} {want:%B} lowest fare dates', 8, 4500, ['ixigo.com', 'cleartrip.com', 'goibibo.com', 'easemytrip.com', 'makemytrip.com']),
            lambda: ignav(a, b, want)]


def season(pages, a, b, want, weeks=3):
    """What this route usually costs around this day, from the fare calendars on the pages we already have. No new search.
    For each day the cheapest fare counts. None when fewer than 10 days have one: too few to say what is usual."""
    low = {}
    for u, t in dict.fromkeys(pages):
        if 'exa.ai/library' in u or u.startswith(IGNAV): continue  # its table is about one day only
        for x in read_once(u, t, a, b, want):
            if abs((x['day'] - want).days) <= 7 * weeks and (x['day'] not in low or x['rs'] < low[x['day']]['rs']): low[x['day']] = dict(x, url=u)
    if len(low) < 10: return None
    v = sorted(x['rs'] for x in low.values()); at = lambda q: v[round(q * (len(v) - 1))]
    near = min((x for d, x in low.items() if 0 < abs((d - want).days) <= 3), key=lambda x: x['rs'], default=None)
    return dict(days=len(v), first=str(min(low)), last=str(max(low)), usual=at(.5), low=at(.25), high=at(.75), here=low[want]['rs'] if want in low else None,
                near=near and dict(day=str(near['day']), rs=near['rs'], url=near['url'], quote=near['quote']))


DOUBT = .7  # a lone price below this part of the next seller, and of what is usual, is more likely misread than a bargain


FRESH = 3  # days


def stage(url):
    """0: a price of today, 1: at most 3 days old, 2: older, or nobody says how old."""
    n = S.days_old(S.DATED.get(url)); return 2 if n is None or n > FRESH else min(n, 1)


def choose(pages, a, b, want, usd):
    """Turn the pages into one fare: the cheapest seller for the exact day when there is one, else for the nearest day up to 3 days away, else None.
    Freshness comes first: a price of today, then one of the last 3 days, then the rest.
    'likely' is the cheapest of the freshest, 'high' the dearest seller. 'offers' has one row for each seller, 'season' what is usual on this route."""
    found, flights, own = [], [], []
    for u, t in dict.fromkeys(pages):  # two searches can return the same page with other text: keep both
        if 'exa.ai/library' in u:
            f, flights2 = exa_table(u, t, a, b, want, usd)
            flights = flights or flights2
        elif u.startswith(IGNAV):
            f, flights2 = ignav_table(t, a, b, want)
            own += [dict(x, url=u) for x in flights2]
        else:
            f = read_once(u, t, a, b, want)
        found += [dict(x, url=u) for x in f]
    if own and flights and stage(own[0]['url']) > stage(flights[0].get('url') or ''): own = []  # an older answer does not replace a newer one
    flights = sorted(own, key=lambda f: f['rs']) or flights  # the only source with a price for every flight
    usual = season(pages, a, b, want)
    for off in range(4):
        hit = [x for x in found if abs((x['day'] - want).days) == off]
        if not hit:
            continue
        offers = {}
        for x in sorted(hit, key=lambda x: (x['rs'], x['airport'] is None)): offers.setdefault(site(x['url']), x)
        offers, doubt = list(offers.values()), None
        if len(offers) > 1 and offers[0]['rs'] < DOUBT * offers[1]['rs'] and (not usual or offers[0]['rs'] < DOUBT * usual['low']): doubt = offers.pop(0)
        best, v = min(offers, key=lambda x: (stage(x['url']), x['rs'])), [x['rs'] for x in offers]
        row = lambda x: dict(seller=site(x['url']), rs=x['rs'], url=x['url'], quote=x['quote'], day=str(x['day']), fresh=S.fresh(x['url']))
        return dict(sellers=len(v), low=v[0], high=v[-1], likely=best['rs'], range=v[-1] > 1.5 * v[0], exact=off == 0, day=str(best['day']), url=best['url'], quote=best['quote'], airport=best['airport'],
                    by_address=best.get('by_address'), seen=best.get('seen'), live=best.get('live') and S.days_old(S.DATED.get(best['url'])) in (None, 0), fresh=S.fresh(best['url']), offers=[row(x) for x in offers], doubt=doubt and row(doubt), season=usual,
                    others=sorted({(site(x['url']), x['rs']) for x in hit}), flights=flights)
    return dict(found=False, flights=flights) if flights else None
