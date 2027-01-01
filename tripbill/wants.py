"""Questions that the map answers, and the words people use for a train class.

"Shops near the hotel" is a question and not a yes to a hotel; "ac 2 tier" is a class and not a mistake. This runs before the rest of the conversation. Without the map it says nothing, and the conversation goes on as before."""
import difflib
import re
import threading
import urllib.parse

from . import apps, around, bill as B, cheaper, guide, places, services as S, talk

KIND = (('cafes', r'caf[eé]s?|coffee'), ('shops', r'shops?|shopping|markets?|bazaars?|malls?|souvenirs?'), ('food', r'street food|food|restaurants?|eat|dinner|lunch|breakfast|dhabas?|veg(?:etarian)? places?'),
        ('sights', r'sights?|sightseeing|attractions?|places to (?:see|visit)|things to (?:do|see)|what (?:to|can (?:i|we)) see'))
ASKS = r"\b(?:(?:is|are) there|near|around|close|nearby|where|which|what|any|best|good|famous|show|find|suggest|recommend|love)\b|\?|^\W*(?:the )?(?:local )?\w+(?: \w+)?\W*$"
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


# A vehicle, with nothing else said: "what about bus", "any bus?", "bus with one stop", "train instead", "can we take a cab"
VEHICLE = (('bus', r'bus(?:es)?|volvo|coach'), ('train', r'trains?|rail(?:way)?'), ('road', r'cabs?|taxis?|cars?|drive|driving|road'), ('plane', r'flights?|planes?|fly|flying|air'))
ROUND = r"(?:\W|\b(?:what|how|about|any|is|are|there|a|an|the|with|one|1|single|stops?|changes?|stopover|connecting|connection|instead|then|by|go|going|take|use|book|via|on|in|or|and|ok|okay|no|yes|but|so|can|could|should|shall|will|would|we|i|us|you|me|my|our|for|all|of|to|do|want|prefer|like|please|pls|options?|possible|available|check|find|show|see|get|try|other|also|even|maybe|private|direct|it|that|this|rather|hey|bhai|full|whole|way|ways|family|everyone)\b)*"
WHICH = r"\b(?:less|shorter|lower) (?:travel(?:l?ing)? )?time\b|\b(?:faster|quicker|fastest|quickest)(?: (?:way|option|one|travel|route))?\W*$|\b(?:which|what)(?: one| way)? (?:is|would be|will be)(?: the)? (?:better|best|good|cheapest|fastest)\b|\b(?:best|cheapest|fastest|easiest|good|other|another|different|any) (?:ways?|modes?|options?|means) (?:to (?:go|get|travel|reach)|of (?:transport\w*|travel\w*))|\b(?:compare|options?|ways?)\b.*\b(?:travel|transport\w*|get there|go there|reach)\b|^\W*(?:so |and |but )?how (?:do|can|should|to|will|would)(?: (?:i|we))? (?:go|get|reach|travel)(?: there| to (?P<to>[a-z ]+?))?\W*$|\b(?:bus|train|cab|car|flight|plane) or (?:a )?(?:bus|train|cab|car|flight|plane)\b"


def vehicle(x):
    """(kind, asked) or None. asked: a question about it, so nothing is changed yet."""
    hit = [k for k, words in VEHICLE if re.search(rf'\b(?:{words})\b', x)]
    if len(hit) != 1 or re.search(r'\b(?:can change|no|not|without|there|around|local|sightseeing|airport|station|price|how much)\b(?!\s+(?:a|an|any)\b)', re.sub(r'\b(?:is|are) there\b', '', x)): return None
    return (hit[0], bool(re.search(r'\b(?:any|is there|are there|about|possible|available|options?|check)\b|^\W*\w+\?', x))) if re.fullmatch(ROUND, re.sub(rf"\b(?:{dict(VEHICLE)[hit[0]]})\b", ' ', x)) else None


def _way(w, t):
    return f"{w['name'] or 'Flights'}: {'about ' if w['guess'] else ''}₹{w['rs']:,} there and back" + (f" for all {t['people']}" if t['people'] > 1 else '') + (f", about {w['hours']} hour{'s' * (w['hours'] > 1)} each way" + (', most of your trip on the road' if w['icon'] != 'plane' and B.tight(w['hours'], t['go'], t['back'], t['to']) else '') if w['hours'] else '')


def travel(state, x):
    """(text, reply) for a question or a wish about the way itself."""
    t, hit, which = state['trip'], vehicle(x), re.search(WHICH, x)
    if which and which.groupdict().get('to') and which['to'].strip() not in (t['to'].lower(), 'there'): which = None
    if not hit and not which: return None, None
    rows = [w for w in around.ways(state, threading.Lock()) if w['rs']]; now = next((w for w in rows if w['now']), None)
    if which and len(rows) > 1:
        cheap, quick = min(rows, key=lambda w: w['rs']), next((w for w in rows if w['icon'] == 'plane'), None) or min(rows, key=lambda w: (w['hours'] or 99, w['kind'] == 'sleeper', w['rs']))
        easy = [w for w in rows if w['icon'] != 'plane' and (w['hours'] or 99) <= 15 and w['kind'] != 'sleeper'] or [quick]
        pick = min(easy, key=lambda w: w['rs']); room = t['budget'] and quick['total'] and quick['total'] <= .8 * t['budget']
        if room: pick = quick
        words = f"I would take this. {_way(pick, t)}{', and it fits your budget' if room else ''}." + (f" The cheapest is {_way(cheap, t)[0].lower() + _way(cheap, t)[1:] if cheap['name'] and cheap['name'][:2] != 'AC' else _way(cheap, t)}." if cheap is not pick else '') + (f" The fastest is {(quick['name'] or 'the flight').lower() if quick['icon'] != 'train' else quick['name']}, ₹{quick['rs']:,}." if quick not in (pick, cheap) else '')
        if apps.down('ignav') and not any(w['icon'] == 'plane' for w in rows): words += ' I cannot check flights just now, so a flight is not compared.'
        return None, dict(text=words, mode=pick['icon'])
    if not hit: return None, None
    kind, asked = hit; mine = [w for w in rows if w['icon'] == dict(road='car').get(kind, kind)]
    if now and now in mine: return None, dict(text=f"It is in your plan. {_way(now, t)}.", mode=now['icon'])
    if (mine or kind == 'plane') and not asked: return dict(bus='by bus', train='by AC train', road='by car', plane='by plane')[kind], None
    if mine: return None, dict(text=f"Yes. {_way(mine[0] if kind != 'train' else next((w for w in mine if w['kind'] == 'train'), mine[0]), t)}.{'' if kind == 'road' else ' Free seats are not checked.'} Press Choose, and I add it up.", mode=mine[0]['icon'])
    less = sorted((w for w in rows if not w['guess']), key=lambda w: w['rs'])[:2]; other = ' Instead: ' + '. '.join(_way(w, t) for w in less) + '.' if less else ''
    if kind == 'road':
        a, b = places.where(t['from']), places.where(t['to'])
        if a and b and (km := B.road_km(a, b)): return None, dict(text=f"A cab for about {round(km, -1):,} km each way would take about {round(km / 50)} hours of driving and cost about ₹{2 * round(km * B.KM_CAR[0] * -(-t['people'] // 4), -2):,} there and back, our estimate. I would not do that.{other}", mode=less[0]['icon'] if less else None)
    return None, dict(text=f"I found no {dict(plane='flight', road='road').get(kind, kind)} fare from {t['from']} to {t['to']}{', also not with one change' if kind in ('bus', 'train') else ''}.{other}", mode=less[0]['icon'] if less else None)


# A wish for an idea: no place is named, or only where it should be near
IDEA = r"\b(?:somewhere|some ?place|any ?where|(?:suggest|recommend)(?: me| us)? (?:an? |some |any )?(?:\w+ )?(?:places?|destinations?|trips?|getaways?)|where (?:should|can|could|do) (?:i|we) (?:go|travel)|(?:which|what) (?:place|destination)s?)\b"


def ideas(text, frm, go):
    """Names of places that fit the words, from a web answer."""
    r = S.answer(f'A traveller in India{f" who starts from {frm}" if frm else ""} writes: "{text.strip()[:200]}". Name four towns or holiday places that fit this well in {go:%B}. Answer only with the four names, separated by commas, and nothing else.')
    names = [re.sub(r'\s*[\[(].*|[*.]', '', n).strip() for n in re.split(r',|\n| and ', re.sub(r'\[[^\]]*\]\([^)]*\)', '', str((r or {}).get('answer') or '')))]
    return [n for n in dict.fromkeys(names) if re.fullmatch(r"[A-Z][\w' -]{2,24}", n) and n != frm][:4]


def tidy(x):
    """Small letters in, the same wish in words that the rest knows."""
    pair = r"\b(?:for|on) (?:our|my|the) (?:\w+ )?(?:anniversary|honeymoon)\b(?! on)|\bhoneymoon trip\b"
    if re.search(pair, x): x = re.sub(pair, 'trip', x) + ('' if re.search(r'\b\d+ (?:people|persons?|of us|adults)\b', x) else ', 2 people')
    m = re.search(r"(?:[,.;]|\b(?:people|persons?|kids?|children|friends?|adults?|of us|parents))\s+([a-z]{3,}(?: [a-z]{3,})?) from (?=[a-z])", x)
    if m and not re.search(r'\bto [a-z]', x) and not talk.read_places(x[:m.start(1)])[1] and not set(m[1].split()) & (talk.COMMON | {'coming', 'starting', 'leaving', 'going', 'flying', 'travelling'}): x = f'to {x[m.start(1):]}, {x[:m.start(1)].strip(" ,")}'  # the way first, then who goes
    return x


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


THING = r"\W*(?:(?:is|are) there |can (?:i|we) |do (?:they|you) have |where |how to |i |we |want |need |would like |to |find |show |me |us |some |any |an? |the |good |nice |best |please |get |have |go to |go |for )*(?P<t>[a-z][a-z' -]{2,45}?)(?: (?:there|here|nearby|near(?:by)? (?:the|my|our) hotel|near (?:me|us|here)|in the evening|at night|please|places?))*\W*"


def thing(x):
    """What somebody looks for at the place, when nothing else understood the words: "hostel", "rent a bike there", "spa near the hotel", "romantic dinner place"."""
    if m := re.search(r'\b(?:rent|hire|rental)\b.*?\b(bikes?|scooters?|scooty|cycles?|cars?|motorbikes?)\b|\b(bike|scooter|scooty|cycle|car) (?:rent\w*|hire)', x): return f"{(m[1] or m[2]).rstrip('s').replace('scooty', 'scooter')} rental"
    if 'toy train' in x: return 'toy train'
    if m := re.search(r'\b(?:somewhere|some ?place|a place|places?) (?P<how>quiet |nice |good |cheap )?(?:to|for) (?P<do>work|study|read|sit|relax|walk|dance|party|swim|meditat\w+|yoga|photos?|photography)\b', x): return f"{m['how'] or ''}place to {m['do']}" if not m['do'].startswith(('photo', 'yoga')) else f"{m['how'] or ''}place for {m['do']}"
    if re.search(r'\b(?:kids?|child(?:ren)?|family)[ -]friendly\b(?! (?:hotel|room|restaurant|cafe))', x): return 'kid friendly attractions'
    m = re.fullmatch(THING, x); words = m and m['t'].strip()
    return None if not words or len(words.split()) > 5 or re.search(r"\d|\b(?:hotels?|rooms?|flights?|trains?|bus|dates?|days?|nights?|cheaper|budget|price|money|you|your|why|who|what|when|how|yes|no|not|ok|okay|hmm+|thanks?|thank|hello|hi|hey|nothing|idea|don't|sure|maybe|change|cancel|it|this|that|they|is|are|was|do|does)\b", words) else words


DAYS = r"\b(?:plan|make|give|show|suggest|create|need|want)\b.*\b(?:my|our|the|an?|each|every)? ?(?:days?|itinerary|schedule|day plan)\b(?! (?:earlier|later|less|more))|\bitinerary\b|\bday (?:by|wise|to) ?(?:day|plan)?\b|\bwhat (?:to|can (?:we|i)|should (?:we|i)) do (?:each|every|on (?:each|every|which|the first)) day\b"


def days(state):
    """What to see on each full day: places near each other, the best rated first, and somewhere to eat."""
    sights_, food = around.near(state, 'sights', most=14), around.near(state, 'food', most=8)['places']; left = list(sights_['places'])
    if len(left) < 2: sights_ = dict(sights_, places=around.ours(state['trip']['to'])); left = list(sights_['places'])
    if len(left) < 2: return pages(state, 'plan for the days, with places near each other,')
    t, out = state['trip'], []; full = min(max((t['back'] - t['go']).days - 1, 1), 5); each = min(3, max(1, len(left) // full))
    far = lambda p, q: B.road_km(tuple(p['at']), tuple(q['at']))
    for n in range(full):
        if not left: break
        day = [left.pop(0)]
        while left and len(day) < each:
            q = min(left, key=lambda p: far(day[-1], p))
            if far(day[-1], q) > 25: break
            left.remove(q); day.append(q)
        if food: q = min(food, key=lambda p: far(day[-1], p)); food.remove(q); day.append(dict(q, eat=True))
        on = t['go'] + B.D.timedelta(n + 1 if (t['back'] - t['go']).days > 1 else 0)
        out += [dict(p, day=f'{on:%A, %-d %B}') for p in day]
    return dict(text=f"{'A day' if full == 1 else f'{full} days'} with places near each other{', and somewhere to eat at the end' if any(p.get('eat') for p in out) else ''}. Tell me what you like more, and I change it.", near='own', list=dict(sights_, places=out, words='your days', to=t['to']))


def last(state, text):
    """Nothing else understood it: the map may."""
    words = state['bill'] and apps.ON[0] and thing(re.sub(r'\s+', ' ', text.lower().replace('’', "'")).strip())
    n = around.near(state, 'own', words) if words else dict(places=[])
    if len(n['places']) > 1: return dict(text=_first(n['places']), near='own', list=dict(n, words=words, to=state['trip']['to']))
    return pages(state, words) if words else None


def pages(state, words):
    """The map has nothing or cannot be asked: the same wish, answered from web pages."""
    return S.asks() and talk._web(state, f"Where is a good {words} in {state['trip']['to']}?") or None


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
    if inland and not re.search(r'\btime\b', x) and cheaper_travel(x, state['waiting']):
        rows = sorted((w for w in around.ways(state, threading.Lock()) if w['rs'] and not w['guess']), key=lambda w: w['rs']); now = next((w for w in rows if w['now']), None); less = [w for w in rows if not w['now'] and (not now or w['rs'] < now['rs'])]
        called = lambda w: w['name'] or 'flights'
        if less: return None, dict(text=(f"You travel for ₹{now['rs']:,} now. " if now else '') + 'Cheaper on the way: ' + _and([f"{called(w)} ₹{w['rs']:,}" for w in less[:3]]) + (f". The {'bus' if less[0]['kind'] == 'bus' else 'train'} takes about {less[0]['hours']} hours each way" if less[0]['hours'] else '') + '. Press one, and I add it up.' + (' Or say "other days" for a cheaper flight.' if not now or now['kind'] == 'plane' else ''), mode=less[0]['icon'])
        if now: return None, dict(text=f"{called(now)[0].upper() + called(now)[1:]} for ₹{now['rs']:,} is the cheapest way I know for this trip. Other days or another room can still save: say \"make it cheaper\".", mode=now['icon'])
    if inland:
        say, r = travel(state, x)
        if say or r: return say, r
    if not apps.ON[0]: return None, None
    if (to := where(state, x)) and (spot := look(to, t['to'])):
        h = cheaper.named(b); n = around.near(state, 'sights')['start']
        base = h and B.memo(('hotel spot', t['to'], h['name']), lambda: None) or guide.middle(t['to'])
        km = B.road_km(tuple(base), spot[:2]); walk = km <= 1
        link = 'https://www.google.com/maps/dir/?' + urllib.parse.urlencode(dict(api=1, origin=f"{n}, {t['to']}", destination=f"{spot[2]}, {t['to']}", travelmode='walking' if walk else 'driving'))
        return None, dict(text=f"{spot[2]} is {'under 1 km' if km < 1 else f'about {km:g} km'} from {n if n != t['to'] else 'the middle of ' + n}. {'You can walk.' if walk else 'Take a taxi or an auto.'}", go=link)
    if re.search(DAYS, x) and not re.search(r'\d|₹|\bhotel\b', x) and (plan := days(state)): return None, plan
    if re.search(NOT, x): return None, None
    words = own(x) or re.search(r'\b(?:toy train|hostels?|homestays?|spas?|rent|hire|rental|nightlife|clubs?|pubs?|gyms?|salons?|atms?|pharmac\w+|hospitals?)\b|\b(?:somewhere|some ?place|a place|places?) (?:quiet |nice |good |cheap )?(?:to|for) (?:work|study|read|sit|relax|walk|dance|party|swim|meditat\w+|yoga|photos?|photography)\b|\b(?:near(?:by)?|near (?:the|my|our) hotel)\W*$|\b(?:dinner|lunch|kid|kids|child|family|romantic|quiet|veg|vegan|halal|jain)[ -](?:friendly )?(?:places?|restaurants?|spots?)\b', x) and thing(x)
    if words and not any(re.fullmatch(rf'(?:local |good |nice )?(?:{k})', words) for _, k in KIND):
        n = around.near(state, 'own', words)
        if n['places']: return None, dict(text=_first(n['places']), near='own', list=dict(n, words=words, to=t['to']))
        if r := pages(state, words): return None, r
        if apps.ON[0]: return None, dict(text=(f'I cannot reach the map just now, so I do not know the {words} there.' if apps.down('google') else f"I find no well rated {words} near {n.get('start') or t['to']} on the map.") + f" The same search on Google Maps is in the list, or tell me another wish.", near='own', list=dict(n, words=words, to=t['to']))
    if not re.search(ASKS, x): return None, None
    for kind, words in KIND:
        if re.search(rf'\b(?:{words})\b', x):
            n = around.near(state, kind)
            if not n['places']: return None, apps.ON[0] and apps.down('google') and pages(state, dict(food='place to eat', cafes='cafe', shops='place for shopping', sights='place to see')[kind]) or None
            return None, dict(text=_first(n['places']), near=kind)
    return None, None
