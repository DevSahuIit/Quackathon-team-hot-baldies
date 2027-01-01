"""Questions that the map answers, and the words people use for a train class.

"Shops near the hotel" is a question and not a yes to a hotel; "ac 2 tier" is a class and not a mistake. This runs before the rest of the conversation. Without the map it says nothing, and the conversation goes on as before."""
import difflib
import re
import threading
import urllib.parse

from . import apps, around, bill as B, cheaper, guide, places

KIND = (('cafes', r'caf[eé]s?|coffee'), ('shops', r'shops?|shopping|markets?|bazaars?|malls?|souvenirs?'), ('food', r'street food|food|restaurants?|eat|dinner|lunch|breakfast|dhabas?|veg(?:etarian)? places?'),
        ('sights', r'sights?|sightseeing|attractions?|places to (?:see|visit)|things to (?:do|see)|what (?:to|can (?:i|we)) see'))
ASKS = r"\b(?:near|around|close|nearby|where|which|what|any|best|good|famous|show|find|suggest|recommend|love)\b|\?|^\W*(?:the )?(?:local )?\w+(?: \w+)?\W*$"
NOT = r'₹|\bhow much\b|\bcosts?\b|\bprices?\b|\bbudget\b|\bincluded?\b|\bcheaper\b|\b(?:hotels?|rooms?|stay) (?:near|close|next|with|by|in|around)\b|\d{3}|\b(?:remove|without|skip|count|add)\b|\b(?:open|close[sd]?|when|how|tell|history|dish(?:es)?)\b(?! to\b)'
CLASS = (('by sleeper train', r'sleeper(?: class)?|\bsl\b(?: class)?|(?:non|no)[ -]?ac (?:train|sleeper)'), ('by 1A train', r'(?:ac )?(?:first|1st)(?: class)?(?: ac)?(?= train)|(?<=train )(?:in |with |on )?(?:ac )?(?:first|1st)(?: class| ac)+|ac (?:first|1st)(?: class)?|(?:first|1st) ac|1 ?ac?\b(?= class| train|\W*$)|first class train'),
         ('by 2A train', r'(?:ac )?(?:2|two|second|2nd)[ -]?tier(?: ac)?|(?:2nd|second) ac|2 ?ac?\b(?= class| train|\W*$)|ac 2\b'), ('by AC train', r'(?:ac )?(?:3|three|third|3rd)[ -]?tier(?: ac)?|(?:3rd|third) ac|3 ?ac?\b(?= class| train|\W*$)|ac 3\b'))
SMALL = r"(?:\W|\b(?:please|pls|i|we|want|prefer|take|go|like|would|by|in|on|with|the|a|an|ok|okay|yes|then|and|make|it|book|use|train|class|travel|instead|us|for|to|me|let|s|d|'ll|can|could|do|change|switch|berths?|tickets?|all|of)\b)*"
TRAINS = r"\W*(?:(?:is|are) there (?:an? |any )?(?:direct )?trains?|(?:any|which|what) trains?(?: options?| classes)?|(?:show|see|list)(?: me)? (?:the )?trains?(?: options?| classes)?|what about (?:the |a )?trains?|trains? options?|can (?:we|i) (?:go|travel) by train)(?: there| available| to \w+| for (?:us|this)| we can take)?\W*"


def train(x):
    """The sentence the conversation knows for a class of the train, or None when more was said than that."""
    for say, words in CLASS:
        if re.search(words, x) and re.fullmatch(SMALL, re.sub(words, ' ', x, count=1)): return say
    return None


def _like(x, *words):
    """Is one of the words in it, also with a typing mistake?"""
    return any(w in words or len(w) > 4 and difflib.get_close_matches(w, words, 1, .8) for w in re.findall(r'[a-z]+', x))


def cheaper_travel(x, waiting):
    """A wish for a lower price of the way itself: "can we get further price reduction in travek", "on travel?" after a list of cheaper ways."""
    if re.search(r'\d|\b(?:hotels?|rooms?|days?|dates?|insurance|class|cheapest way to (?:get|go) (?:around|to))\b', x) or not _like(x, 'travel', 'travelling', 'transport', 'transportation', 'journey', 'fare', 'fares', 'commute'): return False
    return bool(_like(x, 'cheaper', 'cheap', 'reduction', 'reduce', 'lower', 'discount', 'less', 'save', 'saving', 'cheapest') or waiting == 'cheaper' and len(x.split()) < 5)


def where(state, x):
    """The name of a place somebody wants to get to: "how do we get from the hotel to victoria memorial", "how far is amber fort"."""
    m = re.fullmatch(r"\W*(?:so |and |ok |okay )?(?:how (?:do|can|to|should|will)?(?: (?:we|i|you))? ?(?:get|go|reach|travel)|(?:show (?:me )?|what is |what's )?(?:the )?(?:route|way|directions?)|how far(?: is it)?)(?: from (?:the |our |my )?hotel)? ?(?:to |is )?(?:the )?(?P<to>[a-z][a-z' ]{2,40}?)(?: from (?:the |our |my )?(?:hotel|there|here))?(?: by (?P<by>walk\w*|foot|taxi|cab|auto|car|metro|bus))?\W*", x)
    to = m and m['to'].strip()
    return None if not to or to in (state['trip']['to'].lower(), 'there', 'hotel', 'airport', 'the airport') or re.search(r'\bhotel\b|\bthere\b|^(?:from|to) ', to) or re.search(r'\b(?:train|flight)\b', x) else to


def look(name, to):
    """(latitude, longitude) and full name of a place within a trip, from the map, or None."""
    city = guide.middle(to)
    if not city: return None
    found = B.memo(('place', to, name), lambda: next(([p['location']['latitude'], p['location']['longitude'], p['displayName']['text']] for p in around._search(f"{name}, {to}{', India' if places.country(to) == 'IN' else ''}", 2) if B.road_km(city, (p['location']['latitude'], p['location']['longitude'])) <= 80), None))
    return tuple(found) if found else None


# "any nice tea garden to visit", "where can i buy spices", "is there a temple nearby": the map is asked with the words themselves
OWN = r"\W*(?:(?:is|are) there |do you know |can you (?:find|suggest|recommend) (?:me )?|(?:show|find|suggest|recommend)(?: me)? |which |what |any )+(?:an? |any |some |the )?(?P<a>[a-z][a-z' -]{2,50}?) (?:to (?:visit|see|go)|near(?:by| (?:me|us|here|there|the hotel|my hotel|our hotel))|around(?: (?:here|there|us|the hotel))?|close by|(?:can|should) (?:i|we) (?:visit|see|go to))\W*|\W*where (?:can|could|should|do|to) (?:i |we )?(?P<b>(?:buy|eat|have|rent|see|find|get|watch|do|try|play|swim|hike|trek|ski|surf|shop for|drink|taste) [a-z][a-z' -]{2,40}?)(?: (?:there|here|nearby|near (?:the|my|our) hotel))?\W*"


def own(x):
    m = re.fullmatch(OWN, x); words = m and (m['a'] or m['b'])
    return None if not words or re.search(r'\b(?:hotels?|rooms?|flights?|trains?|bus(?:es)?|days?|dates?|time|way|ways|cheaper|price|thing|things|places?|monuments?|ones?|money|refund)\b', words) else re.sub(r'^(?:eat|have|buy|get|find|see|do|try|drink|taste|shop for) |^(?:nice|good|best|famous|more) ', '', words)


def _and(names): return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def _first(places):
    """The list stands on the page, so this names only the one to begin with."""
    p = places[0]
    return f"I would begin with {p['name']}: {'next door' if p['km'] < 1 else format(p['km'], 'g') + ' km away'}, rated {p['rating']:g}" + (f", open {p['hours'].replace('always open', 'all day')}" if p['hours'] else '') + '.' + (f" {len(places) - 1} more are in the list." if len(places) > 1 else '')


def read(state, text):
    """(new text, None) when other words say it better; (None, reply) when the map has the answer; (None, None) otherwise. reply: dict(text, near) or dict(text, pages)."""
    x, b = re.sub(r'\s+', ' ', text.lower().replace('’', "'")).strip(), state['bill']
    if not b or state.get('open'): return None, None
    t = state['trip']; inland = places.country(t['from']) == places.country(t['to']) == 'IN'
    if inland and (say := train(x)): return say, None
    if inland and re.fullmatch(TRAINS, x):
        rows = [w for w in around.ways(state, threading.Lock()) if w['icon'] == 'train' and w['rs']]
        if rows: return None, dict(text='Yes. ' + 'For all of you, there and back: ' + _and([f"{w['name']} ₹{w['rs']:,}" for w in rows]) + (f". About {rows[0]['hours']} hours each way" if rows[0]['hours'] else '') + '. Free seats are not checked.', mode='train')
    if state['waiting'] == 'cheaper' and re.fullmatch(r"\W*(?:(?:any|some|show|me|see|give|ok|and|is there|anything|what|something|no|even|still|few|a) )*(?:more|else|others?|other (?:ways?|options?)|further|next)(?: (?:please|ways?|options?|ones?))*\W*", x): return 'make it cheaper', None
    if inland and cheaper_travel(x, state['waiting']):
        rows = sorted((w for w in around.ways(state, threading.Lock()) if w['rs'] and not w['guess']), key=lambda w: w['rs']); now = next((w for w in rows if w['now']), None); less = [w for w in rows if not w['now'] and (not now or w['rs'] < now['rs'])]
        called = lambda w: w['name'] or 'flights'
        if less: return None, dict(text=(f"You travel for ₹{now['rs']:,} now. " if now else '') + 'Cheaper on the way: ' + _and([f"{called(w)} ₹{w['rs']:,}" for w in less[:3]]) + (f". The {'bus' if less[0]['kind'] == 'bus' else 'train'} takes about {less[0]['hours']} hours each way" if less[0]['hours'] else '') + '. Press one, and I add it up.' + (' Or say "other days" for a cheaper flight.' if not now or now['kind'] == 'plane' else ''), mode=less[0]['icon'])
        if now: return None, dict(text=f"{called(now)[0].upper() + called(now)[1:]} for ₹{now['rs']:,} is the cheapest way I know for this trip. Other days or another room can still save: say \"make it cheaper\".", mode=now['icon'])
    if not apps.ON[0]: return None, None
    if (to := where(state, x)) and (spot := look(to, t['to'])):
        h = cheaper.named(b); n = around.near(state, 'sights')['start']
        base = h and B.memo(('hotel spot', t['to'], h['name']), lambda: None) or guide.middle(t['to'])
        km = B.road_km(tuple(base), spot[:2]); walk = km <= 1
        link = 'https://www.google.com/maps/dir/?' + urllib.parse.urlencode(dict(api=1, origin=f"{n}, {t['to']}", destination=f"{spot[2]}, {t['to']}", travelmode='walking' if walk else 'driving'))
        return None, dict(text=f"{spot[2]} is {'under 1 km' if km < 1 else f'about {km:g} km'} from {n if n != t['to'] else 'the middle of ' + n}. {'You can walk.' if walk else 'Take a taxi or an auto.'}", go=link)
    if re.search(NOT, x) or not re.search(ASKS, x): return None, None
    if words := own(x):
        n = around.near(state, 'own', words)
        if n['places']: return None, dict(text=_first(n['places']), near='own', list=dict(n, words=words, to=t['to']))
    for kind, words in KIND:
        if re.search(rf'\b(?:{words})\b', x):
            n = around.near(state, kind)
            if not n['places']: return None, None
            return None, dict(text=_first(n['places']), near=kind)
    return None, None
