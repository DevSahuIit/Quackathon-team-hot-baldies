"""A short city guide for the free hours of a trip: which places lie close together, and what is eaten there. From cards.json, so nothing is searched.

It says what we do not know: opening hours, taxi prices at night, and where the person is, until they name it."""
import itertools, re
from . import bill as B, places, sights

NOT = r"\b(?:cheap\w*|price[sd]?|costs?|how much|hotels?|rooms?|options?|flights?|budget|bill|undo|tickets?)\b"
SPOT = r"(?:places?|points?|spots?|locations?|sights?|attractions?|monuments?|city|town|market|somewhere|something|anything|things?|what|where)"
SEE = rf"\b(?:sight-?see\w*|roam\w*|explor\w+|enjoy\w*|things to do|what to do|tourist \w+|attractions?|ghum\w*)\b|\b{SPOT}\b.*\b(?:see|visit|go around|look at|do)\b|\b(?:see|visit)\b.*\b{SPOT}\b|\b(?:recommend\w*|suggest\w*)\b.*\b(?:places?|locations?|area|near\w*|around|taxi|cab|city)\b"
FREE = r"\b(?:free|done|over|finish\w*|available)\b(?: \w+){0,3}? (?P<side>after|from|by|at|until|till|before) (?P<at>\d\d?(?::\d\d)? ?(?:am|pm)|noon|lunch)\b|\b(?P<side2>after|from|until|till|before) (?P<at2>\d\d?(?::\d\d)? ?(?:am|pm)|noon|lunch)\b.*\bfree\b|\bfree time\b|\b(?:free|empty) (?:hours|day|evening|afternoon|morning)\b|\b(?:in )?between time\b|\btime in between\b"
FOOD = r"^\W*(?:(?:and|but|so|ok|okay) )*(?:what|how) about (?:the |my )?(?:food|eating|meals?|lunch|dinner)\b|\b(?:what|where)\b.*\b(?:eat|dish\w*)\b|\b(?:famous|local|special|best) (?:food|dish\w*|snacks?)\b|^\W*(?:the )?food\W*$"
ANCHOR = r"(?P<what>college|university|school|exam\w*|cent(?:re|er)|venue|office|interview|wedding|hospital|station|i|we)\b(?: \w+)? (?:is|am|are|will be)(?: held)? (?:in|at|near|on|around|close to|next to) (?:the )?(?P<name>[a-z][a-z .-]{2,40})"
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
    if not at and (not (wants or free) or re.search(NOT, x)): return None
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
