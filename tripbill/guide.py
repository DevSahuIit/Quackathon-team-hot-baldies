"""A short city guide: places, food, weather, getting around. web() asks Exa through Produck, which reads web pages and names them, so it works for any place.
Without an answer, spots() takes three places that lie close together from our own cards.json. Nothing here ever changes the bill.

It says what we do not know: opening hours, taxi prices at night, and where the person is, until they name it."""
import datetime as D, itertools, re
from . import bill as B, places, services as S, sights

NOT = r"\b(?:cheap\w*|price[sd]?|costs?|how much|hotels?|rooms?|options?|flights?|budget|bill|undo|tickets?)\b"
def _bill(x):
    """Is it about the bill? "My hotel is near Baga, what can I see" is not."""
    return re.search(NOT, re.sub(r'\b(?:my|our|the) hotel(?: is| will be)? (?=(?:in|at|near|around|close to|next to)\b)', '', x))


SPOT = r"(?:places?|points?|spots?|locations?|sights?|attractions?|monuments?|city|town|market|somewhere|something|anything|things?|what|where)"
SEE = rf"\b(?:sight-?see\w*|roam\w*|explor\w+|enjoy\w*|things to do|what to do|tourist \w+|attractions?|ghum\w*)\b|\b{SPOT}\b.*\b(?:see|visit|go around|look at|do)\b|\b(?:see|visit)\b.*\b{SPOT}\b|\b(?:recommend\w*|suggest\w*)\b.*\b(?:places?|locations?|area|near\w*|around|taxi|cab|city)\b"
FREE = r"\b(?:free|done|over|finish\w*|available)\b(?: \w+){0,3}? (?P<side>after|from|by|at|until|till|before) (?P<at>\d\d?(?::\d\d)? ?(?:am|pm)|noon|lunch)\b|\b(?P<side2>after|from|until|till|before) (?P<at2>\d\d?(?::\d\d)? ?(?:am|pm)|noon|lunch)\b.*\bfree\b|\bfree time\b|\b(?:free|empty) (?:hours|day|evening|afternoon|morning)\b|\b(?:in )?between time\b|\btime in between\b"
FOOD = r"^\W*(?:(?:and|but|so|ok|okay) )*(?:what|how) about (?:the |my )?(?:food|eating|meals?|lunch|dinner)\b|\b(?:what|where)\b.*\b(?:eat|dish\w*)\b|\b(?:famous|local|special|best) (?:food|dish\w*|snacks?)\b|^\W*(?:the )?food\W*$"
ANCHOR = r"(?P<what>hotel|college|university|school|exam\w*|cent(?:re|er)|venue|office|interview|wedding|hospital|station|i|we)\b(?: \w+)? (?:is|am|are|will be)(?: held)? (?:in|at|near|on|around|close to|next to) (?:the )?(?P<name>[a-z][a-z .-]{2,40})"
VAGUE = r"\b(?:highway|road|college|university|school|hotel|station|airport|outside|there|here|city|town|morning|evening|afternoon|night|time|home|exam\w*|\w+day|january|february|march|april|may|june|july|august|september|october|november|december)\b"


def spots(to, base=None, seen=()):
    """Three places that lie close together, the nearest to `base` first, and the kilometres from the first to the last. (None, 0) when we have no list."""
    cards = {c['name']: c for c in sights.look(to)['see'] if c['name'] not in seen and 'cremation' not in c['what'].lower()}
    at = {n: w for n in cards if (w := sights.where(n, to))}
    if len(at) < 2: return None, 0
    length = lambda way: sum(B.road_km(at[a], at[b]) for a, b in zip(way, way[1:]))
    way = min(itertools.permutations(at, min(3, len(at))), key=lambda w: length(w) + (B.road_km(base, at[w[0]]) if base else 0))
    return [cards[n] for n in way], length(way)


def fee(c):
    f = (c['fee'] or '').split(' (Wikivoyage')[0].split(',')[0]; f = re.sub(r'^(₹\d+)/\d+ for (?:an )?Indian\b.*', r'\1 for Indians', f)
    return '' if not f else ' (free)' if f.lower().startswith('free') else f' ({f})' if len(f) < 40 else ''


def area(x, open_):
    """The place where the person will be: "my college is in Sitapura", or only its name when we asked for it."""
    m = re.search(ANCHOR, x)
    name = m['name'] if m else x if open_ else ''
    name = re.sub(r"^\W*(?:(?:it is|it's|its|in|at|near|on|around|the|close to)\W+)*|\W+$", '', re.split(r'[,.;?!]| and | but | so ', name)[0])
    return name if name and len(name.split()) <= 4 and not re.search(VAGUE, name) and not re.search(r'\d', name) else None


def reply(state, x, find):
    """(words, places) or None. find(name, city) gives (latitude, longitude) of an area, or None."""
    t, b = state['trip'], state['bill']; to = t['to']
    if re.search(FOOD, x) and not re.search(r'\bhow much\b|\bincluded?\b', x):
        food, eat = next((l for l in b['lines'] if l['id'] == 'food'), None), [c['name'] for c in sights.look(to)['eat']][:4]
        words = f"Food is about ₹{food['likely']:,} for the whole trip. This is our own estimate and stands beside the total. " if food and food['likely'] else ''
        return (words + (f"Known here: {', '.join(eat)}." if eat else f'I have no list of dishes for {to}.')).strip(), []
    g = state.get('guide') or {}
    free, wants = re.search(FREE, x), re.search(SEE, x)
    if free and not wants and re.search(r'\bfree (?:cancel\w*|breakfast|wi-?fi|bag\w*|seats?)\b', x): return None
    where = area(x, g.get('asks'))
    at = find(where, to) if where and (g or wants or free) else None
    if where and g and not at and not wants and not free:
        if not re.search(ANCHOR, x): return None
        return f'I could not find {where.title()} in {to}. Name a bigger area or a sight near it.', []
    if not at and (not (wants or free) or _bill(x)): return None
    more = bool(g and re.search(r'\b(?:more|other|else|another|different)\b', x))
    if free and (free['at'] or free['at2']): g['free'] = f"{free['side'] or free['side2']} {free['at'] or free['at2']}"
    if at: g['at'], g['name'] = at, where.title()
    seen = g.get('seen', []) if more else []
    way, km = spots(to, g.get('at'), seen)
    if not way:
        state['guide'] = g or None
        return ('These were all the places on my list.' if seen else f'I have no list of places for {to} yet. The trip and its price stay as they are.'), []
    g['seen'] = seen + [c['name'] for c in way]
    names = [c['name'].split(' (')[0] + fee(c) for c in way]
    words = (f"Free {g['free']}: " if g.get('free') else '') + f"{', '.join(names[:-1])} and {names[-1]}. "
    words += (f"{names[0].split(' (')[0]} is about {max(1, round(B.road_km(g['at'], sights.where(way[0]['name'], to))))} km from {g['name']}. " if g.get('at') and B.road_km(g['at'], sights.where(way[0]['name'], to)) >= 2 else '')
    words += f"About {max(1, round(km))} km from the first to the last" + (': one taxi there and one back. ' if km <= 12 else ', so plan half a day. ')
    if re.search(r'\b(?:taxi|cab|night|late|auto)\b', x): words += 'Go back before it is late: I have no night prices for taxis. '
    words += 'I do not know the opening hours.'
    g['asks'] = not g.get('at')
    if g['asks']: words += ' Where will you be? Name the area, and I start from there.'
    state['guide'] = g
    return words, [dict({k: c[k] for k in ('name', 'img', 'file', 'author', 'licence', 'licence_url')}, fee=fee(c).strip(' ()')) for c in way]


MAPS = 'GOOGLE_MAPS_TEXT_SEARCH'
FIELDS = 'places.displayName,places.rating,places.userRatingCount,places.regularOpeningHours,places.location,places.googleMapsUri,places.businessStatus'


def _hour(s):
    """'2pm' is 14.0, 'noon' 12.0, 'lunch' 14.0; None when there is no hour."""
    if s in ('noon', 'lunch'): return dict(noon=12.0, lunch=14.0)[s]
    m = re.fullmatch(r'(\d\d?)(?::(\d\d))? ?(am|pm)', s or '')
    return int(m[1]) % 12 + 12 * (m[3] == 'pm') + int(m[2] or 0) / 60 if m else None


def _clock(h):
    h %= 24; return f"{int(h) % 12 or 12}{f':{round(h % 1 * 60):02d}' if h % 1 else ''} {'pm' if h >= 12 else 'am'}"


def _open(p, day):
    """(opens, closes) on this day, in hours; closing after midnight is above 24. None when it is closed or not known."""
    hours = (p.get('regularOpeningHours') or {}).get('periods') or []
    if len(hours) == 1 and not hours[0].get('close'): return 0.0, 24.0  # always open
    of = lambda x: x.get('hour', 0) + x.get('minute', 0) / 60
    mine = [(of(h['open']), of(h['close']) + 24 * (h['close'].get('day') != h['open'].get('day'))) for h in hours if h.get('open') and h.get('close') and h['open'].get('day', 0) == (day.weekday() + 1) % 7]
    return (min(a for a, _ in mine), max(b for _, b in mine)) if mine else None


def middle(to):
    """(latitude, longitude) of the city: the middle of its sights on our cards, else asked for once."""
    at = [w for c in sights.look(to)['see'] if (w := sights.where(c['name'], to))]
    if at: return tuple(sorted(v)[len(at) // 2] for v in zip(*at))
    city = places.STAY.get(to, to)
    return B.memo(('spot', city), lambda: places.WHERE.get(to) or S.locate(city))


def maps(state, x, run):
    """(words, pages, places) from Google Maps, or None: places that are open when the person is free, near each other, the one that closes first comes first.
    run(tool, arguments, seconds) is apps.run, which needs the Produck program on this computer."""
    if re.search(FOOD, x) or re.search(r'\b(?:restaurants?|cafes?|dhabas?)\b', x): return None  # web() names the dishes too, and Maps once gave restaurants in San Francisco for Jaipur
    if not (re.search(SEE, x) or re.search(FREE, x)) or _bill(x): return None
    t, g = state['trip'], dict(state.get('guide') or {}); name = area(x, False)
    if name: g['name'] = name.title()
    if free := re.search(FREE, x):
        if at := free['at'] or free['at2']: g['free'] = f"{free['side'] or free['side2']} {at}"
    side, _, at = (g.get('free') or '').partition(' '); hour = _hour(at)
    after, before = (hour, 24.0) if hour is not None and side in ('after', 'from', 'by', 'at') else (9.0, hour) if hour is not None else (None, None)
    day = next((d for i in range((t['back'] - t['go']).days + 1) if (d := t['go'] + D.timedelta(i)).day == int((re.search(r'\bon (?:the )?(\d\d?)\b(?! ?(?:am|pm|:))', x) or [0, 0])[1])), t['go'])
    r = run(MAPS, dict(textQuery=f"tourist attractions {'near ' + g['name'] + ', ' if g.get('name') else 'in '}{t['to']}{', India' if places.country(t['to']) == 'IN' else ''}", maxResultCount=12, fieldMask=FIELDS), 5)
    seen = g.get('seen', []) if re.search(r'\b(?:more|other|else|another|different)\b', x) else []
    city, rows = middle(t['to']), []
    if not city: return None  # then we could not tell a place in another country
    for p in (r or {}).get('places') or []:
        n, w, o = (p.get('displayName') or {}).get('text'), p.get('location') or {}, _open(p, day)
        if not n or n in seen or p.get('businessStatus') != 'OPERATIONAL' or not o or 'latitude' not in w or not str(p.get('googleMapsUri', '')).startswith('https://maps.google.com/') or p.get('rating', 0) < 4 or p.get('userRatingCount', 0) < 100: continue
        if B.road_km(city, (w['latitude'], w['longitude'])) > 80: continue
        if after is not None and (o[0] > min(before, max(after, 18.0)) or o[1] < after + 1.5): continue  # shut, or shut too soon
        rows.append(dict(name=n, at=(w['latitude'], w['longitude']), closes=o[1], url=p['googleMapsUri'], rating=p['rating']))
    if len(rows) < 2: return None
    span = lambda way: max(B.road_km(a['at'], b['at']) for a in way for b in way)
    way = min(itertools.combinations(rows[:7], min(3, len(rows))), key=span)
    way = sorted(way, key=lambda p: p['closes'])
    until = lambda p: 'always open' if p['closes'] == 24 else f"open until {_clock(p['closes'])}"
    said = [f"{p['name']} ({until(p)})" for p in way]
    words = (f"Free {g['free']}: " if g.get('free') else '') + f"{', '.join(said[:-1])} and {said[-1]}."
    words += f" About {max(1, round(span(way) / 1.35))} km apart on the map; the road can be longer."  # road_km is 1.35 times the straight line, and a fort on a hill is much further by road
    if re.search(r'\b(?:taxi|cab|night|late|auto)\b', x): words += ' Go back before it is late: I have no night prices for taxis.'
    g['seen'] = seen + [p['name'] for p in way]; state['guide'] = g
    same = lambda c: next((p for p in way if c['name'].split(' (')[0].lower().removeprefix('the ') in p['name'].lower() or p['name'].lower().removeprefix('the ') in c['name'].lower()), None)
    pics = [dict({k: c[k] for k in ('name', 'img', 'file', 'author', 'licence', 'licence_url')}, fee=fee(c).strip(' ()')) for c in sights.look(t['to'])['see'] if same(c)]
    return words, [dict(name=p['name'], url=p['url']) for p in way], pics


TOPIC = r"\b(?:weather|rain\w*|cold|hot|warm|snow\w*|temperature|fog\w*|clothes|wear|pack|festivals?|events?|holidays?|crowd\w*|safe\w*|markets?|shopping|souvenirs?|temples?|night ?life|party|parties|clubs?|cafes?|restaurants?|dhabas?|street food|auto|rickshaws?|metro|local bus\w*|taxis?|cabs?|uber|ola|opening hours?|timings?|closed|open|hospital|atm|scams?|language|treks?|hik\w+|beaches|itinerary|plan my day)\b"
ASKED = r"\?\s*$|^\W*(?:(?:and|but|so|ok|okay|also|hey|bro|please)\W+)*(?:what|which|where|when|how|is|are|can|could|should|do|does|will|any|suggest|recommend|kya|kaise|kaha\w*)\b"
SITE = re.compile(r'^https?://(?:www\.)?|/.*$')


def about(x):
    """Is this a question about the place, and not about the bill?"""
    return bool((re.search(TOPIC, x) and re.search(ASKED, x) or re.search(SEE, x) or re.search(FREE, x) or re.search(FOOD, x)) and not _bill(x))


def web(state, text):
    """(words, pages, places) from web pages, or None. The question goes out with the trip around it, but without the budget."""
    t, g = state['trip'], state.get('guide') or {}
    past = g.get('asked', [])[-2:]
    q = (f"A traveller is in {t['to']}{' (from ' + t['from'] + ')' if t['from'] else ''} from {t['go']:%-d %B} to {t['back']:%-d %B %Y}, {t['people']} {'person' if t['people'] == 1 else 'people'}. "
         + (f"They asked before: {' / '.join(past)}. " if past else '') + f'Now they ask, maybe with typing mistakes: "{text.strip()[:240]}". '
         'Answer only this question, in one or two short, simple sentences, 35 words at most, and add nothing they did not ask for. If they ask where to go or what to eat, name two or three real places near each other, with the closing time; when pages disagree, take the earliest. Do not give prices of flights or hotels. If the pages do not say it, say so. '
         'If this is not a question about the place or the journey, answer only: OTHER.')
    r = S.answer(q)
    words = re.sub(r'\s*\[[^\]]*\]\([^)]*\)|\s*\[\d+\]|[*#`]', '', str((r or {}).get('answer') or '')).strip()
    if not words or re.search(r'\bOTHER\b', words) or len(words) < 25: return None
    words = ' '.join(re.split(r'(?<=[.!?])\s+(?=[A-Z₹])', re.sub(r'\s+', ' ', words))[:3])
    pages = list({SITE.sub('', c['url']): c['url'] for c in r.get('citations') or [] if str(c.get('url', '')).startswith('https://') and '//exa.ai' not in c['url']}.items())[:3]
    if not pages: return None  # no page, no answer
    state['guide'] = {**g, 'asked': past + [text.strip()[:120]]}
    seen = [c for c in sights.look(t['to'])['see'] if c['name'].split(' (')[0].lower() in words.lower()][:3]
    return words, [dict(name=n, url=u) for n, u in pages], [dict({k: c[k] for k in ('name', 'img', 'file', 'author', 'licence', 'licence_url')}, fee=fee(c).strip(' ()')) for c in seen]
