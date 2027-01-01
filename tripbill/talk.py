"""The conversation, read by plain code. "I'm planning Goa" gives a rough bill at once, then at most 4 questions, then "what if".

    state = start()
    answer = say(state, "I'm planning Goa")   # dict: text, question, bill, changed, calls
Try it: python3 -m tripbill.talk"""
import copy
import datetime as D
import re
from . import bare as bare_, ask, freeter, guide, bill as B, hotels as H, places, rooms, services as S, world, sights
from . import cheaper, choices
from .fares import CITY, M, _M

MONTH = rf'({_M})'
# In this order, and only what was not said yet. An empty answer takes the default: best value, flights without a stop at normal hours, a well rated room.
QUESTIONS = {'budget': 'What is your budget for the whole trip? A rough number is fine, or say "not sure".',
             'aim': 'What kind of trip: best value, cheapest, comfort or luxury?',
             'dates': 'Which dates? For example "8 to 12 January".', 'people': 'Who is travelling: just you, a couple, family or friends? And how many in all?',
             'elder': 'Is an elder with you?',
             'wish': 'Any wishes? For example "no early flight", "only IndiGo" or "hotel near Baga". Else I keep it as it is.'}
CALLED = {'usual': 'best value', 'saving': 'cheapest', 'comfort': 'comfort', 'luxury': 'luxury'}
WORDS = dict(one=1, two=2, three=3, four=4, five=5, six=6, a=1, an=1)
NUM = r'(\d+|' + '|'.join(WORDS) + ')'
HELP = 'You can tell me a place, the city you start from, dates, how many people, a budget, or a wish such as "no early flight". For example: "What if we are 3?"'


def start(today=None):
    today = today or D.date.today()
    friday = today + D.timedelta((4 - today.weekday()) % 7 + 7)
    return dict(trip={'from': 'Delhi', 'to': None, 'go': friday, 'back': friday + D.timedelta(4), 'people': 2, 'budget': None, 'each': None, 'style': 'usual', 'elder': False, 'near': None, 'aim': None, 'hotel': None, 'by': None, 'wish': None}, area=False, q='', who=None, pair=[], offers=[], cheap=None, looked=False, told=set(), asked=[], waiting=None, choice={}, unsure=False, bill=None, past=[], today=today)


def _n(w):
    return int(w) if w.isdigit() else WORDS[w]


def _date(day, month, year, today):
    """The next such day from today on, unless a year is given."""
    mo = M.index(month[:3]) + 1
    for y in [int(year)] if year else [today.year, today.year + 1]:
        try:
            d = D.date(y, mo, int(day))
        except ValueError:
            continue
        if year or d >= today:
            return d
    return None


def read_places(x):
    """(from, to). "from Mumbai to Goa", "Mumbai to Goa", "planning Goa", "from Pune"."""
    names = {n: r for n, r in CITY.items() if n in places.FIXED} | {n: re.compile(rf'\b{n}\b', re.I) for n in places.GATE if n in places.FIXED}
    hits = sorted((m.start(), n) for n, r in names.items() for m in r.finditer(x))
    frm = to = None
    for pos, n in hits:
        if re.search(r'\b(?:from|leaving|starting in|start in|(?:live|living|based) (?:in|near|at))\s+$', x[:pos]) or (re.match(r'\w+(?: \w+)?\s+to\s+', x[pos:]) and any(p > pos for p, _ in hits)):
            frm = frm or n
        else:
            to = to or n
    return frm, to


# Words that can follow "to", "visit" or "planning" and are not a place.
COMMON = set('''a an the my our your his her their this that these those some any another other next last new nice good great best more less much many few very really just only also back again
for from in on at with without and or by of to near around about before after during until till into over under than if so but because as not no yes ok okay please maybe instead
is are was be been am do does did have has had can could would will should may might it its there here where when who what why how which we i me us you he she they them
want wants wanted need needs like love wish hope let lets looking interested ready able say tell show give think thinking hello hi hey
go going get getting make making take taking see seeing visit visiting stay staying spend spending save saving relax relaxing enjoy eat eating sleep bed breakfast lunch dinner book booking buy pay paying change changing keep try know find add remove drop come coming leave leaving fly flying travel traveling travelling start plan planning think explore exploring work working meet meeting attend celebrate rest swim surf trek trekking hike hiking ski party shop shopping dive
trip trips tour holiday holidays vacation honeymoon weekend week weeks day days night nights month months year today tomorrow tonight morning evening early late later earlier mid middle end start
january february march april may june july august september october november december jan feb mar apr jun jul aug sep sept oct nov dec monday tuesday wednesday thursday friday saturday sunday christmas diwali holi
one two three four five six seven eight nine ten people person persons adults adult children child kids kid baby friends friend family couple solo alone everyone group elder elders wife husband partner mother father mom mum dad parents grandmother grandfather grandma grandpa grandparents brother sister son daughter colleagues
comfort comfortable cheap cheaper cheapest low lower high higher price prices cost costs budget money business usual normal saving luxury economy class expensive simple big small bigger smaller longer shorter warm cold cool quiet sunny safe fun far close closer closest central
surprise proposal reunion gathering event something birthday anniversary bachelor bachelorette gift retreat outing picnic adventure escape break babymoon celebration festival concert match exam interview
south north east west southeast asia europe africa america snow casino church boss home national park
starting departing departure returning return coming arriving moving romantic getaway beautiful lovely sunny leisure
guest farm homestay villa villas cottage apartment airbnb tent idea ideas
somewhere anywhere someplace something everything nothing place places location area hotel hotels room rooms hostel resort flight flights plane train trains bus car taxi airport station home house office beach beaches sea mountain mountains hill hills lake lakes river temple temples museum city town village country abroad centre center conference wedding first second both either all half rupees rs lakh thousand k freeter undo'''.split())
_NAME = r"([a-z][a-z'-]+(?: [a-z][a-z'-]+){0,3})"
OLD = {'mysore', 'pondicherry', 'allahabad', 'baroda', 'calicut', 'tanjore', 'trichy', 'gurgaon', 'mangalore', 'belgaum', 'hubli', 'benares', 'poona', 'simla', 'ooty'}  # old names that Indian ticket and hotel sites still use
ABROAD = re.compile('|'.join(re.escape(v[0].lower()) for c, v in world.LAND.items() if c not in ('IN', 'GE')))
KINDS = {'national', 'park', 'island', 'islands', 'lake', 'lakes', 'valley', 'bay', 'falls', 'mountain', 'temple', 'fort', 'palace', 'museum', 'garden', 'gardens', 'cave', 'caves', 'beach', 'hills', 'desert', 'glacier', 'pass', 'waterfall', 'waterfalls', 'peak', 'canyon', 'sanctuary', 'reserve', 'trek', 'flowers'}  # they end a name: Zion National Park is not Zion
BEFORE = {'new', 'south', 'north', 'east', 'west', 'lake'}  # New York, South Korea, Lake Como
SHORT = {'kl': 'kuala lumpur', 'nyc': 'new york', 'hk': 'hong kong', 'uk': 'united kingdom', 'usa': 'united states', 'uae': 'united arab emirates'}
_KNOWN = '|'.join([*(v[1] for v in places.AIR.values()), *(n.lower() for n in places.GATE)])
SLOTS = [('to', rf"\b(?:trips?|tour|travel\w*|go|going|fly|flying|flights?|head|heading|holiday|vacation|honeymoon|move|take (?:me|us))\s+to\s+{_NAME}"),
         ('to?', rf"\b(?:visit|visiting|planning|plan|explore|exploring)\s+(?:an? |my |our |the )?(?:(?:\w+ )?(?:trip|tour|holiday|vacation|visit|weekend)\s+)?(?:to |in |for )?{_NAME}"),
         ('to', rf"\b(?:trip|holiday|vacation|honeymoon|weekend|week|days|nights)\s+in\s+{_NAME}"),
         ('to', rf"\bfrom\s+[a-z]+(?: [a-z]+)?\s+to\s+{_NAME}"), ('to?', rf"\b(?:want|like|love|wish|hope) to see\s+{_NAME}"), ('to', rf"\b(?:{_KNOWN})\s+(?:to|se|-|–|→)\s+{_NAME}"),
         ('from', rf"\b(?:from|start in|starting in|live in|leaving)\s+{_NAME}"), ('from', rf"(?:^\W*|\b(?:flights?|tickets?|trip) ){_NAME}\s+(?:to|-|–|→)\s+(?:{_KNOWN})\b"),
         ('to', rf"^\W*(?:(?:and|or|so|ok|okay|then|no|actually|hmm|well)\W+)*(?:(?:what|how) about |make it |maybe |rather |let'?s (?:do|try|visit) |try |to )?(?:going to |a trip to )?{_NAME},?\s+from\s+(?:{_KNOWN})\b"), ('to?', rf"^\W*{_NAME}\s+(?:trip|tour|holiday|vacation|honeymoon)\b")]  # to? : only when no known destination is named, "planning a bachelor party in Goa"


def read_stranger(x):
    return next(strangers(x), None)


def strangers(x):
    """Every place that stands where a start or a destination stands, but is not on our own list: ('to', 'Singapore').
    Without this, "Bangalore to Singapore" would become a trip to Bangalore."""
    known = read_places(x)[1]
    for role, slot in SLOTS:
        if role == 'to?':
            if known: continue
            role = 'to'
        for m in re.finditer(slot, x):
            words, all_ = [], m[1].split()
            while all_ and all_[0] in COMMON - BEFORE and role == 'from': all_ = all_[1:]
            whole = next((' '.join(all_[:k]) for k in (4, 3, 2) if len(all_) >= k and ' '.join(all_[:k]) in world.cities()[0] and (len(all_) == k or all_[k] in COMMON - KINDS)), None)  # Salt Lake City, although "lake" is an ordinary word
            if whole and not any(r.search(whole) for n, r in CITY.items() if n in places.FIXED): yield role, whole.title(); continue
            if role == 'to' and re.match(r'nice(?: (?:for|from|in|on|with|and)\b|$)', m[1]) and not re.match(r'\s*[a-z]', x[m.end():] if len(all_) == 1 else ''): yield role, 'Nice'; continue  # "a trip to Nice", not "to nice places"
            for i, w in enumerate(all_):
                if not words and w in ('school', 'office', 'gym', 'bathroom', 'toilet', 'doctor'): break  # "go to school"; London School keeps its name
                if w == 'great' and i + 1 < len(all_) and all_[i + 1] in ('barrier', 'wall', 'ocean', 'smoky', 'himalayan', 'pyramid', 'rann'): words.append(w); continue  # not "a great place"
                if w in BEFORE and i + 1 < len(all_) and all_[i + 1] not in COMMON: words.append(w); continue
                if w in KINDS | {'city', 'town'} and words: words.append(w); continue  # Cape Town, Mexico City
                if w == 'of' and words and words[-1] in ('isle', 'rann', 'valley', 'gulf', 'statue', 'bay', 'cape', 'lake', 'gateway', 'gate', 'temple', 'tomb', 'tower', 'wall', 'caves', 'hall') and i + 1 < len(all_): words.append(w); continue  # Isle of Skye
                if w in COMMON or w.startswith("i'"):
                    if words or role == 'to': break
                    continue
                words.append(w)
            name = ' '.join(words)
            if len(name) > 2 and not any(r.search(name) for n, r in CITY.items() if n in places.FIXED) and not any(n.lower() in name for n in places.GATE if n in places.FIXED): yield role, name.title()


BARE = re.compile(rf"^\W*(?:(?:what|how) about |make it |maybe |let'?s (?:do|go to|try|visit) |to |in |from |i (?:mean|meant) |the )?{_NAME}(?=\W*$|\W+\d|,|\s+(?:for|in|from|with|next|instead|please)\b)")
BOTH = re.compile(rf"(?:^\W*|\bfrom ){_NAME}\s+(?:to|-|–|→)\s+{_NAME}")


def bare(x):
    """The name in a message that is little else than a name: "Dubai", "what about Hanoi", "Kyoto for 5 days"."""
    m = BARE.search(x)
    words = [w for w in m[1].split()] if m else []
    while words and words[-1] in COMMON and not (len(words) > 1 and words[-1] in KINDS | {'city', 'town'}): words.pop()
    return ' '.join(words) if words and not set(words) & (COMMON - BEFORE - KINDS - {'city', 'town'}) and len(' '.join(words)) > 2 else None


def confirmed(text):
    """For an agent, that cannot say yes: the full name from our question, sent back as the place."""
    r = find(re.split(r'\s*[(,]', text)[0].lower())[2]
    one = next((o for o in r if o['label'].lower() == text.strip().lower()), None) if isinstance(r, list) else None
    return places.learn(one) if one else None


def _famous(name, r):
    """Our lists are not sure about this name. A famous place has an article with a position: that one is offered first, and always asked."""
    article = B.memo(('famous', name.lower()), lambda: S.famous(re.sub(r' Of ', ' of ', name)) or (None if ' ' in name else S.famous(f'{name}, India') or S.famous(f'{name} district')), lambda v: v)  # Auli alone is a list of meanings, "Auli, India" is the place
    one = world.from_article(article) if article else None
    if one:
        if r.get('spelled') or r['kind'] == 'unknown': return dict(kind='which', small=True, options=[one])
        close = [o for o in r['options'] if world.km(o['spot'], one['spot']) < 60]
        if close: return dict(r, options=[close[0], *(o for o in r['options'] if o is not close[0])])
        if r.get('small'): return dict(kind='which', small=True, options=[one])
        return dict(r, options=[one, *r['options']][:4])
    if r.get('small') and r['options'][0]['code'] != 'IN' and r['options'][0]['people'] < 1000 and world.plain(r['options'][0]['name']) != world.plain(name): return dict(kind='unknown')  # "lets go to dinner" is no trip to Dinner Island
    return r


def find(name, x='', country=None, sure=True):
    """The place that is meant by this name: (its name in our tables, None), or (None, what to say, options).
    x: the message, in which "Paris, Texas" or "London, Canada" says which one. sure=False: the word may be no place at all, so only a town counts."""
    if world.ALSO.get(name.lower(), ('',))[0] in places.FIXED and not country: return world.ALSO[name.lower()][0], None, []
    if not country and not re.search(r',', x) and name.title() in places.FIXED: return name.title(), None, []  # Kochi, as an answer: the one on our own list
    for city in (name.lower().split(),):  # "Bali Indonesia", without a comma
        for k in (3, 2, 1):
            head, tail = ' '.join(city[:-k]), ' '.join(city[-k:])
            if not country and head and head not in BEFORE and world.plain(name) not in world.cities()[0]:
                land = next((c for c, v in world.LAND.items() if v[0].lower() == tail), None)
                if land and not any(v[0].lower() == name.lower() for v in world.LAND.values()):
                    got = find(head.title(), '', land, sure)
                    if got[0]: return got
    after = re.search(rf"\b{re.escape(name.lower())},? (?:in )?([a-z][a-z ]+)", x)
    if not country and after: country = next((c for c, v in world.LAND.items() if re.match(rf'{re.escape(v[0].lower())}\b', after[1]) and c != 'GE'), None)
    named = bool(country and after)  # "London, Canada" keeps its country in the name
    part = None if country or not after else next((n for k in (3, 2, 1) for n in [' '.join(after[1].split()[:k])] if n in world.cities()[2] and any(x['admin1'] and world.plain(x['admin1']) == n for x in world.cities()[0].get(world.plain(name), []))), None)  # "Paris, Texas"
    named = named or bool(part)
    key = ('place', name.lower(), country, part)
    r = B.memo(key, lambda: world.look(name.lower(), country, part), lambda v: v['kind'] != 'failed')
    if sure is not False and not country and not part and not re.search(r' (?:city|town)$', name.lower()) and (r['kind'] == 'unknown' or r['kind'] == 'which' and max(o['people'] for o in r['options']) < 20000 or r.get('spelled')):
        r = _famous(name, r)
    head = name.lower().rsplit(' ', 1)[0]  # "Dubai beach" is Dubai, but Golden Temple is not Golden in Colorado: only a big city counts without its last word
    if r['kind'] == 'unknown' and (re.search(r' (?:city|town)$', name.lower()) or re.search(rf" (?:{'|'.join(KINDS)})$", name.lower()) and (head.title() in places.FIXED or max((c['population'] for c in world.cities()[0].get(world.plain(head), [])), default=0) >= 300000)): return find(name.rsplit(' ', 1)[0], x, country, sure)  # "Dubai City"
    if r['kind'] in ('place', 'which') and after:
        region = [p for p in [*r.get('options', []), *([r] if r['kind'] == 'place' else [])] if any(w and re.match(rf'{re.escape(w.lower())}\b', after[1]) for w in (p['region'], p['country']))]
        if len(region) == 1: r = dict(region[0], kind='place')
    if r['kind'] == 'place':  # the old name too: a hotel page can say Mysore for Mysuru
        mine = next((c for c in world.cities()[0].get(world.plain(r['name']), []) if c['country_code'] == r['code'] and world.km((c['latitude'], c['longitude']), r['spot']) < 30), None)
        old_names = [n for n, c in world.cities()[1].items() if any(x is mine for x in c)] if mine and r['code'] == 'IN' else []
        r = dict(r, names=[n for n in old_names if n in OLD])
    if r['kind'] == 'place' and named: r = dict(r, shared=True)
    if r['kind'] == 'place' and (sure or r['people'] >= 15000):
        got = places.learn(r)
        return (got, None, []) if got else (None, f"I found {r.get('label', name.title())}, but no airport with regular flights near it.", [])
    if r.get('spelled'):
        names = '; '.join(f"{i}. {o['label']}" for i, o in enumerate(r['options'], 1)) if len(r['options']) > 1 else r['options'][0]['label']
        return None, f'I do not know {name.title()}. Did you mean {names}?' if sure is not False else '', r['options'] if sure is not False else []
    if r.get('small'): return None, (f"I found only a small place with this name: {r['options'][0]['label']}. Do you mean that one?" if 0 < r['options'][0]['people'] < 20000 else f"I found {r['options'][0]['label']}. Do you mean that one?") if sure else '', r['options'] if sure else []
    if r['kind'] == 'region': return None, f"{r['name']} is a region of {r['country']}, and prices differ from city to city. Which city? For example {max(((c['population'], c['name']) for n in places.FIXED for c in world.cities()[0].get(n.lower(), []) if r['code'] == 'IN' and c['country_code'] == 'IN' and c['admin1'] == r['name'] and c['population'] > 25000), default=(0, r['city']))[1]}.", r['code']
    if r['kind'] == 'which' and (sure or r['options'][0]['people'] >= 15000):
        return None, 'There is more than one: ' + '; '.join(f"{i}. {o['label']}" for i, o in enumerate(r['options'], 1)) + '. Which one do you mean?', r['options']
    if r['kind'] == 'country':
        return None, f"{r['country']} is a whole country, and prices differ from city to city. Which city?" + (f" For example {r['capital']}." if r['capital'] else ''), r['code']
    if r['kind'] == 'failed': return None, f'I could not look up {name.title()} right now. Please try again.' if sure else '', []
    if sure and ' ' in name and re.fullmatch(r'[a-z .\'-]+', name.lower()):  # "Green Park Kanpur": the city stands at the end, after the sight. It is asked, never priced at once
        parts = name.lower().split()
        for tail in (*(' '.join(parts[-k:]) for k in (2, 1) if len(parts) > k), *(' '.join(parts[:k]) for k in (3, 2, 1) if len(parts) > k)):  # the end first, then the beginning: "New York Marathon"
            if tail in KINDS or tail in COMMON: continue
            towns = [c for names in world.cities()[:2] for c in names.get(world.plain(tail), []) if c['population'] >= (20000 if c['country_code'] == 'IN' else 100000)]
            if not towns and tail.title() not in places.FIXED: continue
            got = world.look(tail)
            one = max(got.get('options', [got]), key=lambda o: (o.get('people', 0) >= 20000, o.get('code') == 'IN', o.get('people', 0))) if got['kind'] in ('place', 'which') else None
            if one: return None, f'I do not know {name.title()}, but I know {one["label"]}. Do you mean that city?', [one]
    return None, f'I do not know a place called {name.title()}. Which town or city is it near?' if sure else '', '?' if sure else []


LEAD = re.compile(r"^\W*(?:(?:" + '|'.join((
    r"(?:i|we)(?: have|'ve)? changed (?:my|our) minds?", r"ok(?:ay)?|no|nah|actually|well|hmm|so|and|or|but|then|now|maybe|sorry|wait|please|to|for|is|prefer|try",
    r"(?:what|how) about|make it|go(?: to)?|let'?s (?:go|do|try|visit|take)", r"(?:change|switch|move)(?: it| that| the trip)?(?: to)?",
    r"(?:i|we)(?: would|'d)?(?: rather| now)?(?: want| prefer| like| choose| pick| mean| meant)?(?: to)?(?: go| visit| do)?", r"show(?: me| us)?|compare(?: it| that)?(?: with| to)?",
    r"(?:the )?same (?:trip|dates?|days|budget|thing|plan)(?: but)?", r"(?:my |the )?(?:\w+ )?(?:wants?|prefers?|likes?|would like)", r"would|will|(?:what|how much) (?:does|would|will|is)|(?:scrap|forget|leave|drop|cancel) (?:that|it|this)",
    r"add|how much (?:is|for|would|does)|what (?:would|does|is)|(?:can|could) (?:we|i|you) (?:do|go|try|visit|take)")) + r")\b\W*)+")
TRAIL = re.compile(r"(?:\W*\b(?:it is|instead|then|now|please|cheaper|better|cost(?:s)?|be|too|also|with the same (?:budget|dates?|days)|(?:for |on )?the same (?:budget|dates?|days)))+\W*$")


MOVES = re.compile(r"\b(?:(?:switch|change|move)(?: it| that| the trip)? to|replace \w+ (?:with|by)|same trip but)\b|\binstead\W*$")


_THEIR = r"(?:friends?|brother|sister|cousin|uncle|aunt|son|daughter|parents?|mother|father|mom|dad|family|office|boss|relatives?|girl|guy|colleague|buddy)"


def corrected(x):
    """"not 4 nights, 5" means 5 nights, "not 2 people but 3" means 3 people, "not 90000, 70000" is a budget."""
    n = rf"\d[\d,]*|{'|'.join(WORDS)}"
    def new(m):
        unit = m[1] or m[3]
        return f"{m[2]} {unit}" if unit else f"budget {m[2]}" if m[2].replace(',', '').isdigit() and int(m[2].replace(',', '')) >= 1000 else m[0]
    return re.sub(rf"\bnot (?:{n})(?<!,)(?: (nights?|days?|people|persons?))?(?:,? but|,)\s*({n})\b(?: (nights?|days?|people|persons?)\b)?", new, x)


JOINING = re.compile(rf"\b((?:my|our|his|her|a|\d|{'|'.join(WORDS)}) (?:\w+ )?{_THEIR}) from ({_KNOWN})\b(?=[^,.;]*\b(?:joins?|joining|comes?|coming)\b)")


def elsewhere(x, *trip):
    """The cities on our own list that a message names besides those of this trip: "Goa and Jaipur"."""
    names = {n: r for n, r in CITY.items() if n in places.FIXED} | {n: re.compile(rf'\b{n}\b', re.I) for n in places.GATE if n in places.FIXED}
    return [n for _, n in sorted((m.start(), n) for n, r in names.items() if n not in trip for m in [r.search(x)] if m)]


def asides(x, trip):
    """Take out the places that are no destination: "not Jaipur", "my friend in Mumbai likes Goa". "Mumbai is where we start" becomes "from Mumbai"."""
    x = re.sub(r"^\W*(?:forget|scrap|leave|cancel|drop) (?:it|that|this)\b[,.;]\s*", '', x)
    x = re.sub(rf"\b({_KNOWN})\s+is\s+(?:where (?:we|i) (?:start|live|leave|begin|are|am)(?: from)?|(?:my |our )?(?:home|start(?:ing (?:point|city))?))\b", r'from \1', x)
    if not re.search(r'\b(?:visit|see|meet)', x): x = re.sub(rf"\b((?:my|our|his|her|their|a) (?:\w+ )?{_THEIR}) (?:who )?(?:(?:is|are|lives?|stays?|works?) )?in (?:{_KNOWN})\b", r'\1', x)
    x = re.sub(r'\bwhy not (?=[a-z])', 'what about ', x)  # "why not Jaipur?" is a wish for Jaipur
    x = re.sub(rf"\b(?:my|our|his|her) {ONE} (?:is|comes) from (?:{_KNOWN})\b", ' ', x)
    x = re.sub(rf"\b(?:(?:i|we)(?: have|'ve)? (?:already )?(?:been to|seen|visited|did|done)|via|(?:stops?|layover|change)(?: over)? (?:in|at)|how far is|(?:is|are) (?=(?:{_KNOWN}) (?:warm|hot|cold|safe|far|crowded|nice|good)\b)) ?(?:{_KNOWN})\b(?:\s+(?:already|before|last \w+))?", ' ', x)  # a city that is only talked about
    x = re.sub(rf"\b({_KNOWN}) (?:is|was|looks?|seems?) (?:too |so |very |really |quite |nice |good |great )*(?:cold|hot|far|crowded|boring|expensive|dirty|polluted|last (?:year|month|time|week))\b", lambda m: m[0] if (trip['to'] or '').lower() == m[1] else ' ', x)  # "Goa is too expensive" is about this trip
    here = CITY[trip['to']] if trip['to'] in CITY else re.compile(re.escape((trip['to'] or '-').lower()))
    return re.sub(rf"\b(?:not|(?:anywhere|anything) but|except|no more)(?: to| in)?\s+({_KNOWN})\b(?:\s*airport)?(?!\s*(?:railway|station))", lambda m: m[0] if here.fullmatch(m[1]) else ' ', x)


def another(x, trip, bill):
    """Another destination in the middle of a chat: "is Jaipur cheaper?", "not Goa, Kochi", "same trip but Mathura". Gives (the place, the rest of the sentence), (None, our question, its options), or None.
    Only a word that is really a town counts. A sight or a hotel of the trip on the page is no new destination."""
    here = CITY[trip['to']].pattern if trip['to'] in CITY else re.escape(trip['to'].lower())
    y = re.sub(rf"(?:\bbut )?\b(?:not|forget(?: about)?|instead of|rather than|skip|no more|drop|cancel)\s+(?:{here})\b(?: trip)?", ' ', x)
    y = re.sub(rf"^\W*(?:{here}) or ", ' ', y)
    y = re.sub(rf"\b(?:replace|swap|change|switch)\s+(?:{here})\s+(?:with|for|to|by)\b|\b(?:than|over|or)\s+(?:{here})\b", ' ', y)
    parts = [p for p in re.split(r'[,.;!?]+', y) if p.strip()]
    if len(parts) > 1 and re.search(rf"\b(?:{here})\b|\b(?:scrap|forget|leave|cancel|changed)\b", y): y = parts[-1]  # "Goa is boring, Jaipur?"
    y = TRAIL.sub('', LEAD.sub('', y)).strip(' ,.!?')
    m = re.match(r"([a-z][a-z'-]+(?: [a-z][a-z'-]+){0,3}?)(?=$|[,.!?]| (?:for|from|with|on|in|and|but|instead|next|this|\d))", y)
    name = m and bare(m[1])
    if not name or name != m[1] or sights.where(name, trip['to']) or any(name in h['name'].lower() for h in bill['hotels']['all']): return None
    got, words, more = next(((c, None, []) for c, r in CITY.items() if r.fullmatch(name)), None) or find(name, x, sure=False)
    if not got and not words:  # a small place, or one that we do not know: it is asked when the sentence clearly means a place, and never dropped without a word
        there, asked, more = find(name, x)
        clear = MOVES.search(x) or re.match(r' for \d', y[m.end():])
        if there and (clear or any(c['country_code'] == 'IN' for c in world.cities()[0].get(world.plain(name), []))): got = there  # Manali has 8,000 people
        elif not there and (MOVES.search(x) or clear and more and more != '?'): words = asked
    if words: return None, words, more
    return (got, y[m.end():]) if got and got != trip['to'] else None


BUILDING = r"(?:house|bhavan|bhawan|sadan|niwas|nivas|gate|mess)"


def building(x, trip, bill):
    """"Jaipur House" stands in Delhi. (the words, the cities it can mean, what is said about it) when a known city is followed by such a word, else None.
    The article about it says where it is. A building in its own city gives only that city."""
    end = rf" {BUILDING}\b(?! (?:party|parties|music|rent\w*|stay|boat|warming|of|full))"
    hits = [(c, m) for c, r in CITY.items() if c in places.FIXED for m in [re.search(rf"(?<!not )\b(?:{r.pattern}){end}", x, re.I)] if m]
    m = None if hits else re.search(rf"(?<!not )\b([a-z]{{4,}}){end}", x)  # Patiala is not on our own list
    if m and m[1] not in COMMON and any(c['country_code'] == 'IN' and c['population'] >= 50000 for names in world.cities()[:2] for c in names.get(m[1], [])): hits = [(m[1].title(), m)]
    for city, m in hits:
        if read_near(x) is not None or bill and (sights.where(m[0], trip['to']) or any(m[0] in h['name'].lower() for h in bill['hotels']['all'])): continue
        name = m[0].title(); a = B.memo(('famous', m[0]), lambda: S.famous(name), lambda v: v)
        if not a: return m[0], [city], f'I do not know {name}. Do you mean the city {city}?'
        far = lambda c: min((world.km((a['lat'], a['lon']), places.SPOT[k]) for k in places.codes(places.gateway(c))), default=9e9)
        own = [(c['latitude'], c['longitude']) for names in world.cities()[:2] for c in names.get(city.lower(), [])]
        if city in places.FIXED and far(city) < 60 or any(world.km((a['lat'], a['lon']), p) < 30 for p in own): return m[0], [city], None
        there = min((c for c in places.FIXED if c in places.AIR), key=far)
        if far(there) > 60: return m[0], [city], f"{name} is not in {city}: {a['what'] or 'it is far away'}. Do you mean the city {city}?"
        return m[0], [there, city], f'{name} is a building in {there}. Which city do you mean: 1. {there}; 2. {city}?'


def pick(x, options):
    """The one of these places that an answer means: "1", "the second", "England", "in Alabama"."""
    if len(options) == 1 and re.match(r'\W*(?:yes|yeah|yep|ok|okay|sure|right)\b', x): return options[0]
    n = re.fullmatch(r'\W*(?:the |number |no\.? )?(\d|first|second|third|fourth)(?: one)?\W*', x)
    if n:
        i = 'first second third fourth'.split().index(n[1]) if n[1].isalpha() else int(n[1]) - 1
        return options[i] if 0 <= i < len(options) else None
    short = {'GB': 'uk|england|britain', 'US': 'us|usa|america', 'AE': 'uae|emirates'}
    hit = [o for o in options if any(re.search(rf'\b(?:{w})\b', world.plain(x)) for w in (re.escape(world.plain(o['region'] or '-')) or '-', re.escape(world.plain(o['country'])), short.get(o['code'], '-')))]
    return hit[0] if len(hit) == 1 else None


DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
WEEKDAY = r'(mon|tue|tues|wed|wednes|thu|thur|thurs|fri|sat|satur|sun)(?:day)?'


def read_dates(x, trip, today):
    """(go, back) or None."""
    if m := re.search(rf'\b(next |this |coming )?{WEEKDAY} (?:to|till|until|-) (?:the )?(?:next )?{WEEKDAY}\b', x):  # "next friday to monday"
        a, b = (DAYS.index(m[k][:3]) for k in (2, 3))
        go = today + D.timedelta((a - today.weekday()) % 7 or 7)
        if m[1] == 'next ' and go.isocalendar()[:2] == today.isocalendar()[:2]: go += D.timedelta(7)
        return go, go + D.timedelta((b - a) % 7 or 7)
    nights = (trip['back'] - trip['go']).days
    m = re.search(r'(20\d\d-\d\d-\d\d)\D+(20\d\d-\d\d-\d\d)', x)
    if m:
        try:
            return D.date.fromisoformat(m[1]), D.date.fromisoformat(m[2])
        except ValueError:
            return None
    m = re.search(r'\b(\d{1,2})/(\d{1,2})(?:/(?:20)?(\d\d))?\s*(?:to|-|–|until|till)\s*(\d{1,2})/(\d{1,2})(?:/(?:20)?(\d\d))?', x)  # 8/1 is 8 January here
    if m and 1 <= int(m[2]) <= 12 and 1 <= int(m[5]) <= 12:
        y = lambda v: v and '20' + v
        x = f"{m[1]} {M[int(m[2]) - 1]}{' ' + y(m[3]) if m[3] else ''} to {m[4]} {M[int(m[5]) - 1]}{' ' + y(m[6]) if m[6] else ''}"
    m = re.search(r'\b(this|next|the)\s+weekend\b', x)
    if m:
        friday = today + D.timedelta((4 - today.weekday()) % 7 + (7 if m[1] == 'next' else 0))
        return friday, friday + D.timedelta(2)
    m = re.search(rf'\b(early|start of|beginning of|mid|middle of|late|end of)[ -]{MONTH}\b', x)
    if m:
        a = _date({'e': 5, 's': 5, 'b': 5, 'm': 15, 'l': 25}[m[1][0]] if m[1] != 'end of' else 25, m[2], None, today)
        return a, a + D.timedelta(nights)
    day, year = r'(\d{1,2})(?:st|nd|rd|th)?', r'(?:,?\s+(20\d\d)(?![\d,]*\d))?'
    til = r'\s*(?:to|-|–|until|till|and|through)\s*(?:the\s+)?'
    stay = re.search(rf'\b{NUM}\s+nights?\b', x)
    two = re.search(rf'\b{day}\s+(?:of\s+)?{MONTH}{year}{til}{day}\s+(?:of\s+)?{MONTH}{year}', x)
    if two:
        a, b = _date(two[1], two[2], two[3] or two[6], today), _date(two[4], two[5], two[6], today)
        if a and b and b < a and not two[6] and two[2][:3] != two[5][:3]:
            b = _date(two[4], two[5], str(a.year + 1), today)
        return (a, b) if a and b else None
    one = re.search(rf'\b{day}{til}{day}\s+(?:of\s+)?{MONTH}{year}', x) or re.search(rf'\b{MONTH}\s+{day}{til}{day}{year}', x)
    if one:
        a, b, mo, y = (one[1], one[2], one[3], one[4]) if one[1].isdigit() else (one[2], one[3], one[1], one[4])
        a = _date(a, mo, y, today)
        b = a and _date(b, mo, str(a.year), today)
        return (a, b) if a and b else None
    single = re.search(rf'\b{day}\s+(?:of\s+)?{MONTH}{year}', x) or re.search(rf'\b{MONTH}\s+{day}{year}', x)
    if single:
        a = _date(single[1], single[2], single[3], today) if single[1].isdigit() else _date(single[2], single[1], single[3], today)
        if a and not stay and re.search(r'\b(?:till|until|back|return\w*|leave|end)\b[a-z ]*$', x[:single.start()]):
            return trip['go'], a  # only the way back was named
        if a and not stay:  # the way back stands apart: "20 january from chennai, back on 21st", "return the next day", "20 january to 21st"
            rest = x[single.end():]; home = r'\b(?:back|return\w*|home|till|until|leav\w+ (?:there|again))\b[a-z ,]{0,24}?'
            if re.search(home + r'\b(?:the )?(?:next|following) day\b|\b(?:the )?(?:next|following) day\b[a-z ]{0,12}\b(?:back|return|home)\b', rest): return a, a + D.timedelta(1)
            if re.search(r'\bsame day\b', rest): return a, a
            if end := re.search(rf'{home}\b{day}(?:\s+(?:of\s+)?{MONTH}{year})?(?!\s*(?:{NUM}|people|persons?|nights?|days?|pm|am|[:,.]\d))\b', rest) or re.match(rf'\s*(?:to|-|–)\s*(?:the )?(\d{{1,2}})(?:st|nd|rd|th)\b()()', rest):
                b = _date(end[1], end[2], end[3] or str(a.year), today) if end[2] else next((d for i in range(1, 32) if (d := a + D.timedelta(i)).day == int(end[1])), None)
                if b and b < a and end[2] and not end[3]: b = _date(end[1], end[2], str(a.year + 1), today)
                if b and b >= a: return a, b
        return (a, a + D.timedelta(_n(stay[1]) if stay else nights)) if a else None
    more = re.search(rf'\b{NUM}\s+(?:more|extra)\s+(?:night|day)s?|\b{NUM}\s+(?:night|day)s?\s+(?:more|longer)', x)
    if more:
        return trip['go'], trip['back'] + D.timedelta(_n(more[1] or more[2]))
    less = re.search(rf'\b{NUM}\s+(?:night|day)s?\s+(?:less|shorter)|\b{NUM}\s+(?:less|fewer)\s+(?:night|day)s?', x)
    if less:
        return trip['go'], trip['back'] - D.timedelta(_n(less[1] or less[2]))
    move = re.search(rf'\b{NUM}\s+(day|week)s?\s+(later|earlier)', x)
    if move:
        k = D.timedelta(_n(move[1]) * (7 if move[2] == 'week' else 1) * (1 if move[3] == 'later' else -1))
        if re.search(r'\b(?:back|return\w*|home)\b', x): return trip['go'], trip['back'] + k  # "come back a day earlier" moves only the way back
        if re.search(r'\b(?:leave|start|fly out|arrive|reach)\b', x): return trip['go'] + k, trip['back']
        return trip['go'] + k, trip['back'] + k
    if stay:
        return trip['go'], trip['go'] + D.timedelta(_n(stay[1]))
    return None


LONG = 'January February March April May June July August September October November December'.split()


def bad_day(x, today):
    """'31 February' when a day is named that does not exist, else None."""
    day, year = r'(\d{1,2})(?:st|nd|rd|th)?', r'(?:,?\s+(20\d\d)(?![\d,]*\d))?'
    til = r'\s*(?:to|-|–|until|till|and|through)\s*(?:the\s+)?'
    named = [(d, m[3], m[4]) for m in re.finditer(rf'\b(?:{day}{til})?{day}\s+(?:of\s+)?{MONTH}\b{year}', x) for d in (m[1], m[2]) if d]
    named += [(d, m[1], m[4]) for m in re.finditer(rf'\b{MONTH}\s+{day}(?!\d)(?:{til}{day}(?!\d)(?!\s+{MONTH}))?{year}', x) for d in (m[2], m[3]) if d]
    named += [(m[3], M[int(m[2]) - 1], m[1]) for m in re.finditer(r'\b(20\d\d)-(\d\d)-(\d\d)\b', x) if 1 <= int(m[2]) <= 12]
    for d, mo, y in named:
        mo = M.index(mo[:3]) + 1
        def real(year):
            try: return bool(D.date(year, mo, int(d)))
            except ValueError: return False
        if not any(real(int(v)) for v in ([y] if y else [today.year, today.year + 1])): return f"{int(d)} {LONG[mo - 1]}{' ' + y if y else ''}"


KID = r'(?:child|children|kids?|baby|babies|toddlers?|infants?|sons?|daughters?)'
ONE_MORE = r'(?:wife|husband|partner|girlfriend|boyfriend|friend|brother|sister|mother|father|mom|mum|dad|cousin|colleague)'


ONE = rf'(?:wife|husband|partner|girlfriend|boyfriend|friend|brother|sister|mother|father|mom|mum|dad|cousin|colleague|uncle|aunt|aunty|nephew|niece|grandmother|grandfather|grandma|grandpa|grandson|granddaughter|child|kid|baby|toddler|infant|son|daughter)'
MANY = r'(?:friends|brothers|sisters|cousins|colleagues|uncles|aunts|nephews|nieces|children|kids|babies|toddlers|infants|sons|daughters|grandchildren)'
PERSON = re.compile(rf"\b(?:(my|our|his|her|their|the|an?)\s+)?(?:{NUM}\s+)?(?:(?:\d+|{'|'.join(WORDS)})[ -]?(?:year|yr|month)s?[ -]?old\s+)?(?:(?:old|elderly|aged|little|small|young|younger|elder|older|best|close)\s+)?(?:({ONE})|({MANY})|(parents|grandparents|in-laws|twins))\b(?!'s)")
JOINS = r"\b(?:joins?|joining|comes?|coming|tags? along|travels? with)\b(?! (?:back|home|from))"
STAYS = r"\b(?:(?:not|cannot)\b(?! (?:able to )?(?:walk|climb|stand))|no longer|drops? out|dropped out|cancel\w*|stays? (?:at )?home|staying (?:at )?home)\b|n't\b(?! (?:walk|climb|stand))"


def _named(x):
    """The people named in the text: (how many or None when it is not clear, where the first starts, where the last ends). A couple counts as two before this."""
    hits = [m for m in PERSON.finditer(x) if m[1] or m[2] or re.search(r'(?:\bwith|\band|\bplus|\bwithout|,|^)\s*$', x[:m.start()])]
    if not hits: return None
    # "my friends" is no number, so it has to be asked
    each = [2 if m[5] else (_n(m[2]) if m[2] else 1) if m[3] else _n(m[2]) if m[2] else None for m in hits]
    return (None if None in each else sum(each)), hits[0].start(), hits[-1].end()


def read_party(x, now):
    """(people or None, said): said is True when companions are named, also when their number stays open: "with my kids"."""
    x = re.sub(r"\b(?:visit|visiting|see|seeing|meet|meeting)\s+(?:my|our|his|her|their|a)\s+[a-z-]+(?:\s+and\s+(?:my\s+)?[a-z-]+(?=\s+in\b))?", ' ', x)  # they live there
    who = _named(x)
    if not who: return None, False
    n, a, z = who
    if re.search(r'\bhusband,? (?:and |& )?wife\b|\bwife,? (?:and |& )?husband\b', x): return n, True
    couple = re.search(r'\bcouple\b(?! of)|\bhoneymoon\b', x)
    me = re.search(r"(?:\bwith|\b(?:me|i|myself|us))[ ,]*(?:and |plus )?$", x[:a]) or re.match(r'[ ,]*(?:and |plus )?(?:me|i|myself)\b', x[z:]) \
        or any(re.match(r'[ ,]*(?:and |plus )?(?:me|i|myself)\b(?! (?:want|need|can|will|have|am))', x[m.end():]) for m in PERSON.finditer(x)) \
        or any(re.search(r'\bwith\s+$', x[:m.start()]) for m in PERSON.finditer(x))
    if couple: return (None if n is None else 2 + n), True
    if not me:
        if re.match(r'\W*(?:remove|without|drop|minus|leave out)\b', x) or re.search(STAYS, x[z:]): return (None if n is None else now - n), True
        if re.search(JOINS, x[z:]) or re.match(r'\W*(?:and|plus|also|add|bring|include)\s*$', x[:a]) and not re.match(r"\s*(?:who )?(?:can|is|are|has|have|needs?|wants?|will|would|likes?)", x[z:]): return (None if n is None else now + n), True
        return None, False
    if re.search(r'\band (?:the |my |our )?family\b', x): n = None
    return (None if n is None else 1 + n), True


def read_people(x, waiting, now=2):
    """How many people travel, the speaker included. None when nothing is said or the number is not clear."""
    x = re.sub(r'\bw/?(?=\s)', 'with', re.sub(r'\s(?:n|&)\s', ' and ', x))
    if re.search(r'\b(?:just me|only me|alone|solo|by myself)\b', x):
        return 1
    m = re.search(rf'\b{NUM}\s+couples\b', x)
    if m: return 2 * _n(m[1])
    m = re.search(rf'\b(?:family|group|party|team|gang)\s+of\s+{NUM}\b', x)
    if m:
        return _n(m[1])
    m = re.search(rf"\b{NUM}\s+(?:person|people|friends?|of us|{KID})\s+(?:drops?|dropped|backs?|cancels?|can't|cannot|won't|is not|isn't|are not|aren't|less|fewer)\b|\b{NUM}\s+(?:less|fewer)\s+(?:person|people)", x)
    if m:
        return now - _n(m[1] or m[2])
    m = re.search(rf'\b{NUM}\s+(?:more|extra|other)\s+(?:person|people|friends?|{KID})|\b{NUM}\s+(?:person|people|friends?)\s+(?:more|joins?|extra)', x)
    if m:
        return now + _n(m[1] or m[2])
    if not re.search(rf"\b{NUM}\s+(?:people|persons?|adults?|travell?ers|of us)\b|\b(?:we are|we're|if we were|total)\s+{NUM}\b(?!\s*(?:night|day|week|{KID}))|\bfor (?:\d\d?|two|three|four|five|six)\s+(?:with|from|in|on)\b", x):  # a total that was said counts more
        n, said = read_party(x, now)
        if said: return n
    kids = sum(_n(k) for k in re.findall(rf'\b{NUM}\s+{KID}\b', x))
    m = re.search(rf'\b(?:with|and|plus)\s+(?:my\s+)?{NUM}\s+(?:\w+\s+)?(?:friends?|cousins?|colleagues?)\b', x)
    if m:
        return 1 + _n(m[1]) + kids
    m = re.search(rf'\b{NUM}\s+(?:people|persons?|adults?|friends|travell?ers|of us)\b', x) or re.search(rf"\b(?:we are|we're|if we were|for us|total)\s+{NUM}\b(?!\s*(?:night|day|week|{KID}))", x)
    if m and m[1] not in ('a', 'an'):
        return _n(m[1]) + (kids if 'adult' in m[0] else 0)
    m = re.search(r'\bfor (\d\d?|one|two|three|four|five|six)(?=\s*(?:$|[.?!;]|,(?!\d)|(?:from|in|on|with|and|please|we|at|next|this|flying|leaving|starting)\b))', x)  # "Goa for 3 from Delhi", not "for 3 nights"
    if m:
        return _n(m[1])
    if re.search(r'\bcouple\b(?! of)|\bhoneymoon\b', x):
        return 2 + kids
    if re.search(rf'\b(?:me|i|with),? (?:and )?(?:my|a) {ONE_MORE}\b', x):
        return 2 + kids
    if kids and re.search(r'\b(?:me|i|my|with)\b', x):
        return 1 + kids
    m = re.fullmatch(rf'\W*{NUM}\W*', x)
    return _n(m[1]) if m and waiting == 'people' and _n(m[1]) < 1000 else None


def read_budget(x, waiting):
    """Rupees, False for "no budget", None when nothing is said."""
    if re.search(r"\b(?:forget|drop|remove|ignore|skip|cancel|without|no|not have) (?:about )?(?:the |my |our |any |a )?budget\b(?! (?:hotel|trip|room|flight|airline))", x): return False
    if re.search(ask.MONEY, x): return False
    if ask.seen(x) or ask.nightly(x): return None
    if waiting == 'budget' and re.fullmatch(r"\W*(?:no|none|nope|not really|no (?:budget|idea|limit)|skip|(?:i am |i'm )?(?:not sure|flexible)(?: yet)?|(?:i )?(?:don't|do not) (?:know|have one)(?: yet)?|any(?:thing)?|open|whatever|what (?:do|would) you (?:suggest|recommend|think)|you (?:choose|decide))\W*", x):
        return False
    m = re.search(r'(₹|\brs\.?|\binr|budget|under|below|within|at most|max(?:imum)?|(?:i|we) (?:only |just )?have (?:only |just |got )?(?:about |around )?(?=\d[\d,]{3,}))\D{0,12}(\d[\d,]*(?:\.\d+)?)\s*(k\b|thousand|lakhs?|lacs?|l\b)?(?!\s*(?:people|night|day|person|adult))', x) \
        or (re.search(r'()(\d[\d,]*(?:\.\d+)?)\s*(k\b|thousand|lakhs?|lacs?|rupees|rs\b)', x)) or re.search(r'()(\d[\d,]{3,})()\s*(?:each|per person|per head|a head|a person|pp)\b', x) \
        or (waiting == 'budget' and (re.fullmatch(r'()\W*(\d[\d,]*(?:\.\d+)?)()\W*', x) or re.search(r'()\b(?!20\d\d\b)(\d[\d,]{3,})()\b', x)))
    if not m:
        return None
    v = float(m[2].replace(',', '')) * {'k': 1000, 't': 1000, 'l': 100000}.get((m[3] or ' ')[0], 1)
    return round(v) if v >= 1000 else None


OPTIONAL = {'insurance': r'insurance', 'activities': r'activit\w+|tickets|sightseeing', 'seats': r'seats?'}
ALWAYS = {'food': r'food|meals?', 'bag': r'bags?|baggage|luggage', 'booking': r'booking fee', 'room': r'room|hotel', 'local': r'local travel|taxis?'}


STYLE = {'business': r"(?:business|work|office|client) (?:trip|travell?er|travel|person|meeting)|(?:for|on) (?:business|work)\b(?! class)|conference|i am a business|i'm a business|^\W*business\W*$",
         'luxury': r'luxur\w+|extravagan\w+|lavish\w*|splurge|fancy|(?:go )?all out|(?:5|five)[- ]stars?' + '|' + ask.MONEY,
         'comfort': r'comfort(?:able|ably)?|(?:nice|good|better|premium) (?:hotel|room)|honeymoon',
         'saving': r'(?:cheap|low[- ]cost|budget|saver|saving) (?:trip|hotel|room|stay|travell?er|style)|backpack\w*|save money|as cheap as possible|cheapest|less comfort\w*',
         'usual': r'(?:usual|normal|ordinary|standard) (?:trip|hotel|room|style|way|bill)'}


def read_style(x):
    """How the person travels: business, comfort, saving or usual. None when nothing is said. "Not a business trip" is usual."""
    for k, w in sorted(STYLE.items(), key=lambda s: s[0] != 'saving'):  # "less comfort" before "comfort"
        m = re.search(rf"(\bnot? (?:a |an |for |on )?|n't (?:a |need |want )?(?:a )?)?\b(?:{w})", x)
        if m: return 'usual' if m[1] else k


ELDER = r"\b(?:elder(?:s|ly)?(?! (?:brother|sister|son|daughter|cousin))|senior citizens?|seniors?|old (?:parents?|people|man|woman)|grand(?:ma|pa|mother|father|parents?|mom|dad)|(?:old|aged) (?:mother|father|mom|dad)|can(?:'t|not) walk (?:much|far|long)|wheelchair)\b"
NEAR = re.compile(r"\b(?:hotel|room|stay|staying|place|resort)\b[^.,]*?\b(?:near|close to|close by|closeby|next to|around(?!\s*(?:₹|rs|inr|\d))|beside)\b\s*(?:to\s+)?(?:the\s+|my\s+)?([a-z][a-z ]*)?", re.I)
STOP = re.compile(r"\b(?:even|if|and|but|with|for|please|is|are|okay|ok|so|because|though|although|from|in|at|,)\b.*", re.I)



def read_aim(x, waiting):
    """'both' for comfort within a budget; a style for a bare answer to the question."""
    if re.search(r"\b(?:comfort\w*|nice|good)\b.{0,40}\b(?:within|in|on|inside|under)\b.{0,20}\bbudget\b|\bbudget\b.{0,60}\bcomfort", x): return 'both'
    if waiting != 'aim':
        return 'both' if re.fullmatch(r'\W*(?:actually |rather |now )?both\W*', x) else 'saving' if re.search(r'\b(?:low|lower|lowest) (?:price|cost)\b', x) else None
    if re.search(r'\b(?:both|balance\w*|mix|middle|in between|in the middle)\b', x): return 'both'
    return 'saving' if re.search(r'\b(?:low|price|cheap\w*|budget|money|save|saving|cost)\b', x) and not re.search(r'\d', x) and read_budget(x, None) is None and not read_style(x) else None  # "budget 90000" is an amount and not a kind of trip


def read_hotel(x, bill, pair, waiting):
    """The hotel the person picks: by name at any time, or by "the closer one", "the second", "the cheaper one" after we asked."""
    every = bill['hotels']['all'] if bill else []
    for h in every:
        if h['name'].lower() in x: return h
    if waiting != 'hotel' or not pair: return None
    if re.search(rf'\b(?:people|persons?|friends?|adults?|{KID}|nights?|days?|weeks?|budget|lakhs?|trip|flights?|we are|if we)\b', x): return None  # "2 friends drop out" is not the second hotel
    for words, key in ((r'cheap\w*|saves?|low\w*|less', lambda h: h['rs']), (r'clos\w+|near\w*|central|less far', lambda h: h['away']['km'] if h['away'] else 999), (r'better|best|rat\w+|review\w*', lambda h: -h['rating']), (r'farther|further', lambda h: -h['away']['km'] if h['away'] else 0)):
        if re.search(rf'\b(?:{words})\b', x): return min(pair, key=key)
    if re.search(r'\bfirst\b', x) or re.fullmatch(r'\W*(?:number |no\.? |hotel |option )?1\W*', x): return pair[0]
    if len(pair) > 1 and (re.search(r'\b(?:second|other)\b', x) or re.fullmatch(r'\W*(?:number |no\.? |hotel |option )?2\W*', x)): return pair[1]
    if len(pair) == 1 and re.fullmatch(r'\W*(?:yes|ok|okay|sure|fine|take it)\W*', x): return pair[0]
    words = lambda h: set(re.findall(r'[a-z]{4,}', h['name'].lower())) - {'hotel', 'resort', 'with', 'by'}
    hit = [h for h in pair if (words(h) - set().union(*[words(o) for o in pair if o is not h])) & set(re.findall(r'[a-z]{4,}', x))]
    return hit[0] if len(hit) == 1 else None


CANCEL = r'\b(?:any|no|another|other|different) hotels?\b|\b(?:cancel|drop|forget|remove|undo) (?:the |this |that |my )?hotel\b'


def read_sort(x):
    if not re.search(r'\b(?:sort|show|list|compare|order)\b.*\bhotels?\b|\bhotels? by\b|\bsort\b', x): return None
    return 'distance' if re.search(r'\b(?:distance|near\w*|clos\w+|far)\b', x) else 'rating' if re.search(r'\b(?:rat\w+|review\w*|best)\b', x) else 'price'


def _far(h, sight):
    return f"{format(h['away']['km'], 'g') + ' km' if h['away']['km'] else 'less than 0.1 km'} from {sight} ({h['away']['minutes']} min {h['away']['by']})" if h['away'] else (f"in {h['area']}, " if h.get('area') else '') + 'distance not given'


def ask_hotel(state, new, make, old=None):
    """Two real hotels and what each one means for the whole trip, or one, or nothing to ask."""
    t = state['trip']
    band, stay = B.band(t['style'], t['near'], t['to']), places.STAY.get(t['to'], t['to'])
    in_bill = lambda b: next((l['name'].rsplit(',', 1)[0] for l in b['lines'] if l['id'] == 'room'), None)
    def options(band):
        b = make(t['style'], same_flights=True)
        here = lambda h: h['away'] or not t['near'] and (h.get('here') or rooms.about(h['url'], places.NAMES.get(stay, (stay,))))  # near a place somebody asked for: only with a distance
        ok = [h for h in b['hotels']['all'] if here(h) and (h['rating'] or 0) >= 7 and band[0] <= h['rs'] <= band[1]] \
            or [h for h in b['hotels']['all'] if h['away'] and not h['rating'] and band[0] <= h['rs'] <= band[1]]  # no rated one: show one without a rating and say so
        if t['budget']: ok = [h for h in ok if make(t['style'], same_flights=True, hotel=h)['budget']['fits']] or ok
        return b, ok
    b, ok = options(band)
    if not H.two([h for h in ok if h['away']], band) and not state['looked']:
        state['looked'] = True
        B.more_hotels(t['to'], t['near'], t['go']); b, ok = options(band)
    two, sight = H.two(ok, band, in_bill(b)), b['hotels']['sight']
    state['bill'] = b
    if not two:
        if not ok: return None
        h = min(ok, key=lambda h: h['away']['km'] if h['away'] else 999)
        if old and h['name'] == in_bill(old) == in_bill(b):  # never the one that the person has already: the next price up
            h = min([o for o in b['hotels']['all'] if o['name'] != h['name'] and o['rs'] >= h['rs'] and (o['rating'] or 0) >= 7 and (o['away'] or not t['near'])], key=lambda o: o['rs'], default=h)
        state['pair'] = [h]
        return f"One hotel I can show you: {h['name']}, {_far(h, sight)}, {format(h['rating'], 'g') + ' out of 10 on ' + h.get('on', 'Expedia') if h['rating'] else 'no guest rating on its page'}. The trip would be about {_rs(make(t['style'], same_flights=True, hotel=h)['total']['likely'])}. Shall I take it?"
    a, z, why = two; state['pair'] = [a, z]
    d = make(t['style'], same_flights=True, hotel=a)['total']['likely'] - make(t['style'], same_flights=True, hotel=z)['total']['likely']
    other = any(not str(t['go']) <= h['day'] < str(t['back']) for h in two[:2])
    when = lambda h: '' if str(t['go']) <= h['day'] < str(t['back']) else f", its price is from {D.date.fromisoformat(h['day']):%-d %B}"
    return (f"\n{a['name']}: {_far(a, sight)}, {a['rating']:g} out of 10 on {a.get('on', 'Expedia')}{when(a)}.\n{z['name']}: {_far(z, sight)}, {z['rating']:g} out of 10, and the whole trip costs {_rs(abs(d))} {'less' if d > 0 else 'more'}{when(z)}.\nWhich one do you prefer?" + (' Prices for your nights can differ.' if other else ''))


CLOCK = r'(\d{1,2})(?::([0-5]\d))?\s*(am|pm|a\.m\.|p\.m\.|o\'?clock)?'
AIRLINE = {'IndiGo': r'indigo', 'Air India Express': r'air india express', 'Air India': r'air india(?! express)', 'Akasa Air': r'akasa(?: air)?', 'SpiceJet': r'spice ?jet'}
NO = r"(?:\bno|\bnot|\bavoid|\bwithout|\bnothing|n't(?: want| like| do)?|\bnever|\b(?:hate|dislike)s?)"
FLY = r'(?:(?:flights?|departures?|planes?)(?: (?:there|back|home))?)'
TIMES = [(rf"{NO}\b(?: an?| any| the| too| so| very| that| to (?:wake|get) up| leave| fly| start){{0,3}} early(?: in the morning| mornings?)?(?: {FLY})?|\blater {FLY}|\b{FLY} (?:is |are )?(?:too|so) early", dict(after=8)),
         (rf"{NO}\b(?: an?| any| the| too| so| very| that| land| arrive| fly){{0,3}} (?:late(?:[- ]night)?|red[- ]?eye|night)(?: at night| nights?)?(?: {FLY}| arrivals?)?|\bearlier {FLY}", dict(land_by=22, after=5)),
         (rf"\b(?:early )?morning {FLY}|\b{FLY} in the morning|\bmornings?(?: {FLY})? (?:is|are|would be|works?)(?: also| even)? (?:fine|ok|okay|good|better|best)|\b(?:leave|fly|go|depart) in the morning|\b(?:change|switch|move|make) (?:it|that|them) (?:to )?(?:the )?morning", dict(after=5, before=12)),
         (rf"\bafternoon {FLY}|\b{FLY} in the afternoon|\bafternoons?(?: {FLY})? (?:is|are|would be|works?)(?: also| even)? (?:fine|ok|okay|good|better|best)|\b(?:leave|fly|go|depart) in the afternoon|\b(?:change|switch|move|make) (?:it|that|them) (?:to )?(?:the )?afternoon", dict(after=12, before=17)),
         (rf"\bevening {FLY}|\b{FLY} in the evening|\bevenings?(?: {FLY})? (?:is|are|would be|works?)(?: also| even)? (?:fine|ok|okay|good|better|best)|\b(?:leave|fly|go|depart) in the evening|\b(?:change|switch|move|make) (?:it|that|them) (?:to )?(?:the )?evening", dict(after=17, before=22))]
DIRECT = rf"\b(?:direct|non[- ]?stop)(?: {FLY})?(?: only)?|\b(?:no|without) (?:stops?|stopovers?|layovers?|connections?)\b"
VALUE = r"\b(?:the )?(?:best|good|better|most) (?:value(?: for (?:the )?money)?(?: deal)?|deals?)\b|\bvalue for money\b"
ANY = rf"\bany (?:flight(?: times?)?|time|airline)(?: is (?:fine|ok|okay))?\b|\b{FLY} times? (?:do(?:es)?n't|do(?:es)? not) matter\b"


FILLER = r"\b(?:i|we|you|want|need|would|like|prefer|please|the|an?|me|us|my|our|it|make|get|give|find|show|book|take|only|just|ok|okay|and|but|also|now|is|are|with|for|to|so|be|flights?|can|could|instead|actually|rather|really|then|deal|on|of|in|both|ways?|there|back|home)\b|'d|'s"


def _clock(m, i, late):
    """Hours of "10", "10:30", "6 pm". A bare small number is the evening only where that is the usual meaning: "back after 6"."""
    h, half = int(m[i]), m[i + 2] or ''
    if h > 23: return None
    if half.startswith('p') and h < 12 or not half and late and h < 9: h += 12
    if half.startswith('a') and h == 12: h = 0
    return h + int(m[i + 1] or 0) / 60


def read_wish(x):
    """What the person wants of the flights: (wish, the sentence without these words). wish is None when nothing is said, {'clear': True} for any flight,
    else {'out': {...}, 'back': {...}, 'direct': bool, 'value': bool}. The words are cut out, so that "after 10" is not read as a date and "value" not as a place."""
    out, back, more, cut, said = {}, {}, {}, [], []
    def take(m, want):
        cut.append(m.span())
        part = re.split(r'[,.;]|\b(?:and|but)\b', x[:m.start()])[-1] + m[0] + re.split(r'[,.;]|\b(?:and|but)\b', x[m.end():])[0]
        way = 'back' if re.search(r'\b(?:back|return\w*|home)\b', part) else 'out' if re.search(r'\b(?:there|outbound|going|onward)\b', part) else None
        if way is None and want.get('before', 24) <= 12: way = 'out'  # nobody wants to lose the last day by saying "morning flight"
        said.append((way, want))
    if m := re.search(ANY, x): return {'clear': True}, x[:m.start()] + ' ' + x[m.end():]
    for r, want in TIMES:
        m = re.search(r, x)
        if m and not any(s < m.end() and m.start() < e for s, e in cut): take(m, want)
    for word, key in (('after', 'after'), ('before', 'before')):
        for m in re.finditer(rf"\b(?P<do>leave|leaving|fly|flying|flights?|depart\w*|land|landing|arrive|arriving|reach|back|return\w*)\b(?: (?:home|there|back|flights?|only|at|goa))? {word} {CLOCK}(?!\s*(?:st|nd|rd|th|jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*|days?|nights?|people)\b|\d)", x):
            h = _clock(m, 2, word == 'before' or bool(re.search(r'\b(?:back|return|home)', m[0])))
            if h is None: continue
            lands = m['do'].startswith(('land', 'arriv', 'reach'))
            if lands and key == 'after': continue
            take(m, {'land_by' if lands else key: h})
    for name, r in AIRLINE.items():
        m = re.search(rf"({NO} (?:with |on )?)?\b(?:only |with |on |prefer |by )?(?:{r})\b(?: only| {FLY})?", x)
        if m and not m[1] and re.match(r' (?:is|would be) (?:also )?(?:fine|ok|okay|good)', x[m.end():]): cut.append((m.start(), m.end() + re.match(r' (?:is|would be) (?:also )?\w+', x[m.end():]).end())); more['fine'] = name  # not a wish, only no objection any more
        elif m: take(m, {'not_airline' if m[1] else 'airline': name})
    for r, k in ((DIRECT, 'direct'), (VALUE, 'value')):
        if m := re.search(r, x): cut.append(m.span()); more[k] = True
    if not cut: return None, x
    for way, want in sorted(said, key=lambda w: w[0] is not None):  # "evening is fine, but no early flight back": what is said of one way wins there
        for k, d in (('out', out), ('back', back)):
            if way in (None, k): (out if k == 'out' else back).update(want)
    for s, e in sorted(cut, reverse=True): x = x[:s] + ' ' + x[e:]
    return dict(out=out, back=back, **more), x


def merge_wish(old, new):
    """A new wish is added to the ones before. The last word on the same thing wins: "evening flight" after "morning flight"."""
    if new.get('clear'): return None
    r = {}
    for k in ('out', 'back'):
        was, now = dict((old or {}).get(k) or {}), new[k]
        if was.get('not_airline') == new.get('fine'): was.pop('not_airline', None)
        if {'after', 'before', 'land_by'} & set(now): was = {a: b for a, b in was.items() if a in ('airline', 'not_airline')} if 'after' in now and 'before' in now or 'land_by' in now and 'after' in now else was
        if {'airline', 'not_airline'} & set(now): was = {a: b for a, b in was.items() if a not in ('airline', 'not_airline')}
        was.update(now)
        if was.get('after', 0) >= was.get('before', 24): was = {a: b for a, b in was.items() if a in ('airline', 'not_airline')} | dict(now)  # the two cannot both hold, so the new one counts
        r[k] = was
    if new.get('direct') or (old or {}).get('direct'): r['direct'] = True
    return r if r['out'] or r['back'] or r.get('direct') else None


def _wish_words(w):
    """The wish in words, so that a wrong reading is seen at once."""
    t = lambda h: f'{int(h)}:{round(h % 1 * 60):02d}'
    def one(d):
        when = f"leaving between {t(d['after'])} and {t(d['before'])}" if 'after' in d and 'before' in d else f"leaving after {t(d['after'])}" if 'after' in d else f"leaving before {t(d['before'])}" if 'before' in d else ''
        return ', '.join([p for p in (when, f"landing by {t(d['land_by'])}" if 'land_by' in d else '',
                                 f"with {d['airline']}" if 'airline' in d else '', f"not with {d['not_airline']}" if 'not_airline' in d else '') if p])
    a, b = one(w['out']), one(w['back'])
    return _and(([f'flights {a}'] if a else []) if a == b else ([f'the flight there {a}'] if a else []) + ([f'the flight back {b}'] if b else []))


def read_elder(x):
    m = re.search(rf"(\bno |\bwithout (?:an? |the |my |our )?|n't |\bnot )?{ELDER}(.*)", x)
    if not m: return None
    stays = re.search(r"\b(?:not|cannot|never|no longer|stays? (?:at )?home|staying (?:at )?home|cancel\w*|drops? out|dropped out)\b|n't\b", re.sub(r"\b(?:cannot|can't|can not|not able to|doesn't|does not) (?:walk|climb|stand)\b", '', m[2]))
    return not (m[1] or stays)


def read_near(x):
    """The area a hotel must be close to: a name, '' when no name is given, None when nothing is said."""
    m = NEAR.search(x)
    if not m or read_sort(x): return None
    name = STOP.sub('', m[1] or '').strip()
    name = re.sub(r' (?:beach|area)$', '', name)  # the place is found as Baga, not as Baga Beach
    return '' if name in ('', 'location', 'office', 'me', 'us', 'venue', 'work', 'place', 'meeting', 'there', 'beach', 'airport', 'city', 'centre', 'center') else name.title().replace(' Of ', ' of ')


def _area(name, to):
    """Is this area within 80 km by road of where the trip goes? A place with the same name far away does not count."""
    b = B.memo(('spot', places.STAY.get(to, to)), lambda: places.WHERE.get(to) or S.locate(places.STAY.get(to, to)))
    near = lambda a: bool(a and b and B.road_km(a, b) <= 80)
    if b and not near(B.MEMO.get(('spot', name))):
        a = sights.where(name, to) or (S.locate(name, b) if places.country(to) == 'IN' else S.locate(name, b, places.country(to)))
        if near(a): B.MEMO[('spot', name)] = a
        else:  # a lake or a temple that the list of places does not know: the map does
            from . import wants
            if a := wants.look(name, to): B.MEMO[('spot', name)] = a[:2]
    return near(B.MEMO.get(('spot', name)))


def _kinds(rows, t, covers='flights, room and tax'):
    """One sentence with the real price of each kind of trip. rows: from choices.py, in the order best value, cheapest, comfort, luxury."""
    out = []
    for r in rows:
        name = CALLED[r['style']]
        if r.get('same_as'): out.append(f"{name} is the same trip as {CALLED[r['same_as']]} here"); continue
        if r['total'] is None: out.append(f'{name}: I look it up if you want it' if r['style'] == 'luxury' else f"{name}: {r['why'] or 'a price is missing'}"); continue
        out.append(f"{name} {_rs(r['total'])}" + (f" (over your budget by {_rs(r['over'])} with food and rides)" if t['budget'] and r.get('over') else ''))
    if all(r.get('same_as') or r['total'] is None for r in rows[1:]): return QUESTIONS['aim']
    return ('What kind of trip? ' + f'With {covers}: ' + '; '.join(out) + '. If you are not sure, I take best value.') if out else QUESTIONS['aim']


def suggest(bill, make):
    """One idea that follows from the budget, from prices we already have. Nothing is searched for it."""
    if not bill['budget'] or bill['missing'] or bill['trip']['near'] or bill['trip']['hotel']: return None
    style, amount = bill['trip']['style'], bill['budget']['amount']
    if bill['budget']['fits']:
        if style not in ('usual', 'saving'): return None
        other, up = ('comfort' if style == 'usual' else 'usual'), True
    else:
        if style == 'saving': return None
        other, up = ('usual' if style in ('comfort', 'business') else 'saving'), False
    b = make(other, same_flights=True)
    if b['missing'] or choices.guessed(b) != choices.guessed(bill) or b['total']['likely'] == bill['total']['likely'] or (up and not b['budget']['fits']) or b['total']['likely'] >= bill['total']['likely'] and not up: return None
    t, other = _rs(b['total']['likely']), {'usual': 'best value'}.get(other, other)
    return f"A {other} trip would also fit: about {t}." if up else f"A {other} trip would be about {t}" + (' and fits.' if b['budget']['fits'] else f", still {_rs(-b['budget']['left'])} over.")


def read_choice(x):
    """{'insurance': False} for "remove insurance", True for "add seats". A line that always counts gives its name instead."""
    m = re.search(r"\b(?:(remove|without|drop|skip|exclude|take out|leave out|no|not? need|don't need|don't want)|(add|include|with|count|put back))\b(.*)", x)
    if not m:
        return None
    hit = {k: not m[1] for k, w in OPTIONAL.items() if re.search(rf'\b(?:{w})\b', m[3])}
    return hit or (next((k for k, w in ALWAYS.items() if re.search(rf'\b(?:{w})\b', m[3])), None) if m[1] else None)


LINES = [(('road_out', 'road_back'), r'cars?|road|driv\w+|trains?|bus(?:es)?|travel there'), (('flight_out',), r'(?:flight|fare|ticket)s? (?:there|out)|outbound'), (('flight_back',), r'(?:flight|fare|ticket)s? (?:back|home)|return (?:flight|fare)|way back'), (('flight_out', 'flight_back'), r'flights?|fares?|air ?tickets?'),
         (('room_tax',), r'gst|(?:room |hotel )?tax(?:es)?'), (('bag',), r'bags?|baggage|luggage'), (('booking',), r'booking fees?|fees?'), (('ride_there', 'ride_home'), r'airport (?:rides?|taxis?|cabs?|transfers?)|rides?|transfers?'),
         (('local',), r'local (?:travel|transport)|getting around|taxis?|cabs?'), (('food',), r'food|meals?|eating'), (('activities',), r'activit\w+|sightseeing'), (('insurance',), r'insurance'), (('visa',), r'visas?'), (('seats',), r'(?:choosing )?seats?'),
         (('room', 'room_tax'), r'hotels?|rooms?|stay')]
ASKS = r"\bwhy\b|\bexplain\b|\bsources?\b|\bhow sure\b|\bhow (?:do|did) you (?:know|get|find|calculate)\b|\bwhere (?:do|does|did|is|are)\b.*\b(?:from|get|find)\b|\bhow much (?:is|are|of|for|does|do)\b|\bwhat (?:is|are|does|do|did)\b.*\b(?:assume|assumed|found|calculated|cost|include|included|fees?|tax|reserve)\b|\b(?:which|what)\b.*\b(?:assumed?|guess\w*|not found)\b"


def explain(bill, x):
    """Answers "why is food assumed?" from the bill itself: number, label, note, source and quote. None when it is not such a question. Nothing is searched."""
    if not re.search(ASKS, x) or re.search(r'\bwhat if\b', x): return None
    site = lambda u: re.sub(r'^https?://(?:www\.)?|/.*$', '', u)
    def one(l):
        if l['likely'] is None: return f"{l['name']}: I found no price for it. {l['note'] or ''}".strip()
        how = {'found': f"Found on {site(l['source'])}" if l['source'] else 'Found', 'calculated': 'Calculated', 'assumed': 'Assumed, not found on a page'}.get(l['label'], l['label'])
        if l['source'] and l['label'] != 'found': how += f", with help from {site(l['source'])}"
        if l['quote']: how += f': "{l["quote"][:140]}"'
        return f"{l['name']}: {_rs(l['likely'])}, between {_rs(l['low'])} and {_rs(l['high'])}. {how}. {l['note'] or ''}".strip() + (f" {l['deal']}" if l.get('deal') else '') + ('' if l['included'] else ' It is not counted.')
    for ids, words in LINES:
        if re.search(rf'\b(?:{words})\b', x):
            hit = [l for l in bill['lines'] if l['id'] in ids]
            return '\n'.join(map(one, hit)) if hit else None
    if not re.search(r"\b(?:assum\w+|guess\w*|sources?|numbers?|prices?|sure|calculated|found|come from|know)\b", x): return None
    on = [l for l in bill['lines'] if l['included'] and l['likely']]
    part = lambda k: [l for l in on if l['label'] == k]
    say_ = [f"{_rs(sum(l['likely'] for l in part(k)))} is {k} ({', '.join(l['name'] for l in part(k))})" for k in ('found', 'calculated', 'assumed') if part(k)]
    return f"The total is {_rs(bill['total']['likely'])}, only prices with a source. Our own estimates stand beside it, {_rs(bill['plan']['likely'])}: " + '; '.join(say_) + '. Ask about one of them, for example "Why this price for food?"'


def _and(words): return ' and '.join([', '.join(words[:-1]), words[-1]] if len(words) > 1 else words)


def _names(bill, ids):
    return ', '.join(l['name'] for l in bill['lines'] if l['id'] in ids)


def _sure(l):
    """How sure a line is: 3 found or calculated for the day, 2 for a nearby date, 1 assumed, 0 no price."""
    return 0 if l['likely'] is None else 1 if l['label'] == 'assumed' else 2 if l['nearby'] else 3


def _problem(t, today):
    if t['go'] < today: return 'That date is in the past.'
    if t['back'] <= t['go']: return 'The way back must be after the way there.'
    if (t['back'] - t['go']).days > 30: return 'I can only price trips up to 30 nights.'
    if not 1 <= t['people'] <= 12: return 'I can price a trip for 1 to 12 people.'
    if t['from'] == t['to']: return 'Start and destination are the same place.'
    a, b = places.gateway(t['from']), places.gateway(t['to'])
    if a and b and set(places.codes(a)) & set(places.codes(b)) and not B.by_road(t['from'], t['to'], t.get('by')): return f"{t['from']} and {t['to']} use the same airport, and I could not find how far apart they are."


SAID = {'usual': 'Now the best value: rooms up to 7,500 a night.', 'saving': 'Now a saving trip: rooms up to 4,500 a night, the low end for food and rides.',
        'comfort': 'Now a comfort trip: rooms from 7,500 to 20,000 a night, the high end for food and rides.',
        'luxury': 'Now a luxury trip: the best rated rooms, the high end for food and rides.',
        'business': 'Now a business trip: a room each, 4,000 to 12,000 a night.'}


def _said(style, to):
    """What a style means here. Abroad the room prices are other ones than in India."""
    if B.times(to) == 1: return SAID[style]
    low, high = B.band(style, None, to)
    return f"Now {'the best value' if style == 'usual' else f'a {style} trip'}: rooms from {_rs(int(low))} to {_rs(int(high))} a night."


def _plan(b):
    """Our own estimates, always beside the total and never in it."""
    names = dict(road_out='the car', road_back='the car', booking='booking fee', ride_there='rides', ride_home='rides', food='food', local='local travel', activities='activities', insurance='insurance', seats='seats', room='the room', room_tax='tax')
    w = list(dict.fromkeys(names.get(l['id'], l['name']) for l in b['lines'] if l['included'] and l['likely'] and l['label'] == 'assumed'))
    few = [x for x in w if x in ('the car', 'the room', 'tax', 'food', 'rides')]
    return f"Plan about {_rs(b['plan']['likely'])} more for {_and(few + ['extras'] * (len(w) > len(few)))}, our own estimate." if w else ''


def _rs(v):
    """Indian grouping: 1,35,885."""
    s = str(v)
    return '₹' + (re.sub(r'(?<=\d)(?=(\d\d)+$)', ',', s[:-3]) + ',' + s[-3:] if len(s) > 3 else s)


UNDO = r'\W*(?:undo(?: (?:that|it|this|the last (?:change|one)))?|go back|take (?:that|it) back|(?:change|put) (?:it|that) back)(?: please)?\W*'

AFRESH = r'\W*(?:start (?:over|again|afresh|from (?:scratch|the beginning))|restart|reset|new trip|begin again)(?: please)?\W*'


def say(state, text, choice=None):
    """One message. Every reply carries the cheaper ways that are open now, also after "undo"."""
    text = bare_.plain(text, '|'.join(f'(?:{p.pattern})' for p in CITY.values()), not state['trip']['to'], state['waiting'] == 'from')
    if re.search(r'weekend|\bafter\b', text.lower()): text = bare_.weekend(text.lower(), state['today'])
    from . import wants  # it needs this file too
    if not state['bill']:
        text = wants.tidy(text.lower()) if wants.tidy(text.lower()) != text.lower() else text
        if not state['trip']['to'] and re.search(wants.IDEA, text.lower()) and not read_places(re.sub(r'\b(?:near|around|close to|from) [a-z ]+', ' ', text.lower()))[1] and (r := _ideas(state, text)): return r
    better, r = wants.read(state, text)
    held = state['bill']; was = state['bill'] and (state['bill']['trip']['from'], state['bill']['trip']['to'])
    asked = state['waiting'] if not state['bill'] and not state.get('open') else None
    r = dict(_ask(state, ''), **r) if r else _small(state, better or text) or _message(state, better or text, choice)
    one = state.get('open')
    if one and isinstance(one[2], list) and len(one[2]) == 1 and r['text'].endswith('Do you mean that one?') and 'India' in one[2][0]['label'] and one[2][0]['label'].split(' (')[0].split(',')[0].lower() in text.lower():  # only one place in the country has this name: take it, and say so
        state['note'] = f"I take {one[2][0]['label']}."; r = _message(state, 'yes')
    if asked == state['waiting'] == 'people' and not state['bill'] and not state.get('open') and not re.search(rf'\d|\b(?:{NUM}|yes|family|friends|group|parents|kids|children|wife|husband|partner)\b', text.lower()):  # the same for the people: two, and it is said
        state['note'] = 'I plan for 2 people. Say so if you are more or fewer.'; r = _message(state, '2 people'); state['waiting'] = r['question']
    elif asked == state['waiting'] == 'budget' and not state['bill'] and not state.get('open') and not re.search(r'\d|\b(?:yes|yeah|yep|sure|ok|okay|i do)\b', text.lower()) and read_people(text.lower(), 'people') is None and not re.search(rf'\b(?:{NUM})\b', text.lower()):  # no budget in the answer: the question is not put twice, the price comes without one
        r = _message(state, 'not sure')
    if state['bill'] and re.match('I do not check hostels', r['text']) and (m := wants.last(state, text)): r = {**_ask(dict(state, waiting=None), ''), 'question': state['waiting'], **m}
    if state['bill'] and r['text'].startswith('I did not understand'):
        x = text.lower()
        r = _about(state, text) or _topic(state, text) or ((m := wants.last(state, text)) and {**_ask(dict(state, waiting=None), ''), 'question': state['waiting'], **m}) or (_web(state, text) if re.search(guide.ASKED, x) and len(x.split()) > 2 and not re.search(guide.NOT, x) else None) or dict(r, text=_nearest(state, text) + (' ' + state['q'] if state['waiting'] and not state.get('open') else ''))
    t = state['trip']  # no flight to this place: nobody is left with a hole in the plan, when a train or a bus goes there, also with a change
    from . import apps as apps_
    if r['bill'] and {'flight_out', 'flight_back'} <= set(r['bill']['missing']) and was != (t['from'], t['to']) and not t['by'] and places.country(t['from']) == places.country(t['to']) == 'IN':
        way = min((g for g in (B.ground.fare(k, t['from'], t['to'], B.memo) for k in ('train', 'bus')) if g), key=lambda g: g['likely'] * (1 if (g['hours'] or 0) <= 24 else 1.3), default=None)
        if way:
            state['note'] = f"{'I cannot check flights just now' if apps_.down('ignav') else 'I find no flight'} from {t['from']} to {t['to']}{'' if apps_.down('ignav') else ' for these days'}, so I plan this way."
            waiting = state['waiting']; r = dict(_message(state, 'by bus' if way['kind'] == 'bus' else 'by AC train'), choices=r.get('choices')); state['waiting'] = r['question'] = state['waiting'] or waiting
    g, h = ((b or {}).get('trip', {}).get('ground') or {} for b in (r['bill'], held))
    if g.get('tight') and g['tight'] != h.get('tight'): state['note'] = f"{state.get('note', '')} {g['tight']}".strip()
    if note := state.pop('note', ''): r = dict(r, text=f"{note} {r['text']}")
    return dict(r, must=str(state['must'][1]) if state.get('must') else None, keep=sorted(state.get('keep') or ()), gap=state.get('gap', '') if state['waiting'] == 'cheaper' else '', cheaper=[{k: o[k] for k in ('label', 'total', 'saves', 'note', 'brief', 'say', 'gives', 'level', 'plan', 'over') if k in o} for o in (state.get('offers') or []) if state['waiting'] == 'cheaper'])


def _ideas(state, text):
    """No place is named: four that fit, to choose from. The rest of the sentence is kept."""
    from . import wants
    x = text.lower(); frm = next((c for m in [re.search(r'\b(?:near|around|close to|from) (?P<c>[a-z ]+)', x)] if m for c in [read_places('from ' + m['c'])[0]] if c), None)
    names = wants.ideas(text, frm, state['trip']['go'])
    if len(names) < 2: return None
    rest = re.sub(wants.IDEA, ' ', re.sub(r'\b(?:near|around|close to) (?=[a-z])', 'from ', x)); _message(state, rest if frm else rest + ' ')
    if 'weekend' in x and 'dates' not in state['told']:
        day = state['today'] + D.timedelta(3); state['trip']['go'] = day + D.timedelta((4 - day.weekday()) % 7); state['trip']['back'] = state['trip']['go'] + D.timedelta(2); state['told'].add('dates')
    if frm: state['trip']['from'] = frm; state['told'].add('from')
    state.update(waiting='to', q='Which one do you like?', open=None)
    return dict(text=f"These would fit: {', '.join(names)}. Which one do you like? You can also name another place.", question='to', bill=None, changed=[], calls=1, ideas=names, must=None, keep=[], gap='', cheaper=[])


def _small(state, text):
    """Changes and questions that need the trip as it is: fewer friends, another month, the whole bill, and what we cannot know."""
    x, b, t = re.sub(r'\s+', ' ', text.lower().replace('’', "'")).strip(), state['bill'], state['trip']
    if (b or 'dates' in state['told'] or state.get('must')) and (m := re.fullmatch(rf"\W*(?:(?:and|but|so|ok|okay|no|actually|we|i|can|could|will|would|want|like|need|have|must|to|should|then|'ll|'d)\W*)*(?:(?:come|coming|be|get|getting|fly|flying|go|going|travel) (?:back|home)|return(?:ing)?)(?: home)? (?:on |by )?(?:the )?(\d\d?)(?:st|nd|rd|th)?(?: (?:only|please|instead|{MONTH}))?\W*", x)):  # only the day of the way back
        back = next((d for i in range(1, 32) if (d := t['go'] + D.timedelta(i)).day == int(m[1])), None)
        if back: return _message(state, f"{t['go']:%-d %B %Y} to {back:%-d %B %Y}")
    if not b: return None
    if m := re.fullmatch(r"\W*(?:(?:and|but|so|ok|okay) )*(?:what|how) about (?:the |my )?(taxis?|cabs?|rides?|local travel|insurance|tax|gst|activities|tickets|seats?)\W*", x):
        if words := explain(b, 'how much is ' + {'ride': 'taxi', 'rides': 'taxi', 'tax': 'gst'}.get(m[1], m[1])): return _ask(state, words)
    if state['waiting'] not in ('dates', 'people', 'budget', 'from', 'to'):
        if guide.about(x) and (r := _web(state, text)): return r
        if r := guide.reply(state, x, lambda name, to: B.MEMO.get(('spot', name)) if not any(w in COMMON for w in name.split()) and _area(name, to) else None):
            return dict(_ask(state, r[0]), places=r[1], guide=True)
    if re.search(r'\b(?:recommend\w*|suggest\w*|good)\b.*\bhotels?\b', x) and not re.search(r'\bnear\b|\bbest (?:rated )?hotel', x) and state['waiting'] != 'hotel': return _message(state, 'sort hotels by rating')
    if r := _own(state, x): return r
    if m := re.search(rf'\b({NUM}|one|two|three) (?:of (?:them|us|my friends|the group)|friends?|people) (?:might |may |will |are |have )?(?:drop\w*|back\w* out|cancel\w*|not com\w+|can(?:\'?t|not| not) (?:come|join|make it)|leav\w+|bail\w*)', x):
        n = t['people'] - _n(m[1])
        return _message(state, f'we are {n} people') if n >= 1 else None
    names = '|'.join(f'{a}|{a[:3]}' for a in bare_.MONTHS)
    if (m := re.fullmatch(rf"\W*(?:(?:can|could|what if|should) (?:i|we) (?:go|do it|travel) |(?:what|how) about |and |maybe |or )?(?:in |during )?({names})(?: instead| then| maybe)?\W*", x)):
        k = next(i for i, a in enumerate(bare_.MONTHS, 1) if a.startswith(m[1]))
        state['waiting'], state['offers'], state['q'] = 'dates', [], f'Which days in {bare_.MONTHS[k - 1].title()}?'
        return dict(text=state['q'], question='dates', bill=b, changed=[], calls=0, month=k)
    if re.fullmatch(r"\W*(?:(?:can|could|please|pls) )?(?:you )?(?:(?:send|show|share|give|see|open|confirm|tell|what is|what's)(?: me)? )?(?:the |a |my |full |whole |complete |detailed |cost |price )*(?:break ?up|break ?down|bill|details?|split|itemi[sz]ed bill|every price|all prices|(?:final )?(?:total|amount|price)|quotation|quote|estimate)(?: please| pls)?\W*", x):
        return dict(text='Here is every price, each with its page.', question=state['waiting'], bill=b, changed=[], calls=0, view='full')
    if re.fullmatch(rf"\W*(?:(?:how much|what)(?: is it| does it cost| is the (?:price|cost|total))?|price|cost) (?:for|per) (?:one|1|a|each|every|single)(?: single)? ?(?:person|people|head|of us)?\W*", x): return _message(state, 'how much per person')
    if (m := re.fullmatch(r"\W*(?:no|not|sorry)\W+(\d\d?)(?: people)?\W*", x)) and state['past'] and state['past'][-1]['trip']['people'] != t['people']: return _message(state, f'we are {m[1]} people')
    if m := re.fullmatch(r"\W*(?:and |also |but )?(?:from )?(?:the )?(\d\d?)(?:st|nd|rd|th)? ?(?:-|to|till|until) ?(?:the )?(\d\d?)(?:st|nd|rd|th)?\W*", x):  # only the days: the month of the trip stays
        if 1 <= int(m[1]) < int(m[2]) <= 31: return _message(state, f"{m[1]} to {m[2]} {t['go']:%B}")
    if m := re.search(r"\b(?:cut|reduce|lower|less|cheaper|down|save|bring)\b.*?\b(\d\d?) ?(?:%|percent)", x):
        whole = round((b['total']['likely'] + b['plan']['likely']) * (100 - int(m[1])) / 100) if b['total'].get('likely') else 0
        if whole:
            _message(state, f'budget {whole}'); state['note'] = f"{m[1]}% less for the whole trip, with food and rides, is {_rs(whole)}."
            return _message(state, 'find a way')
    if state.get('offers') and re.fullmatch(r"\W*(?:(?:ok|okay|yes|fine|great|good|sure|alright|cool)\W+)*(?:(?:i|we)(?: will|'ll|'d like to| want to| would like to)? |let's |lets )?(?:take|do|book|go with|go for|choose|accept|have) (?:it|this|that)(?: one| plan| option)?(?: then| please)?\W*", x): return _message(state, state['offers'][0]['say'])  # what lies on the table, never the old plan
    if m := re.search(rf"\b(?:extend|add|stay|longer|more)\b.*?\b{NUM} (?:more |extra )?(?:day|night)s?\b", x):
        if re.search(r'\b(?:extend|add|more|extra|longer)\b', x): return _message(state, f"{t['go']:%-d %B %Y} to {t['back'] + D.timedelta(_n(m[1])):%-d %B %Y}")
    if state['waiting'] == 'hotel' and len(state.get('pair') or ()) < 2 and re.fullmatch(CHEAPER, x): state['waiting'] = None; return _message(state, 'make it cheaper')  # one hotel on the table: cheaper means the trip
    if re.search(r"\b(?:can'?t|cannot|can not|won'?t|hates?|no|not|without|pain|(?:do|does)(?:n'?t| not) (?:like|want|do))\b.*\b(?:train|bus|journeys?|rides?)\b", x) and re.search(r'\b(?:kids?|child\w*|son|daughter|baby|mother|father|mom|mum|dad|parents?|wife|husband|grand\w+|long)\b', x) and not t.get('by'):
        state['note'] = 'Then I keep the plane, the shortest way.'; return _message(state, 'keep the flight')
    if re.search(r'\b(?:train|bus)\b.*\b(?:back|return\w*|home)\b.*\b(?:plane|flight|fly\w*|air)\b|\b(?:plane|flight|fly\w*)\b.*\b(?:back|return\w*|home)\b.*\b(?:train|bus)\b|\b(?:train|bus)\b.*\bone way\b|\bone way\b.*\b(?:train|bus)\b', x): return _ask(state, 'I price the same way there and back. Say "by train" for both ways, and compare it with the plane on the bill.')
    if re.fullmatch(r"\W*(?:what|which|show|list)\b(?: \w+){0,3} (?:assumptions|guesses|estimates)\b.*", x): return _message(state, 'how sure are you')
    if re.search(r'\bcheapest (?:days?|dates?|time)\b', x): return _message(state, 'make it cheaper')
    if re.fullmatch(r"\W*(?:not|no|i (?:don't|do not) (?:like|want)) (?:that|this|the) hotel\W*", x): return _message(state, 'another hotel')
    if re.search(r"\b(?:[45]|four|five)[ -]?stars?\b", x) and re.search(r'\b(?:below|less|under|least|only|minimum|above|want|need|not)\b', x): state['note'] = 'I do not read star ratings, so I take the class of rooms from 7,500 a night.'; return _message(state, 'comfort')
    if m := re.fullmatch(r"\W*(?:the |a )?(bus|train) (?:is|would be|will be) (?:ok|okay|fine|good|alright|possible)\b.*", x): return _message(state, f'by {m[1]}')
    if state.get('offers') and re.fullmatch(r"\W*(?:i |we )?(?:want to |would like to |will )?(?:stay|keep) (?:for )?(?:all|every|the full|all the|all \d+) ?(?:nights?|days?)\W*", x) and (o := next((o for o in state['offers'] if o['label'].lower().startswith('stay all')), None)): return _message(state, o.get('say') or o['label'])
    if re.search(r'\bvisa\b', x) and places.country(t['from']) == places.country(t['to']): return _ask(state, f"From {t['from']} to {t['to']} is a trip inside one country, so I count no visa. If you come from another country, check the visa for entering India yourself." if places.country(t['to']) == 'IN' else 'This trip stays inside one country, so I count no visa.')
    if re.fullmatch(r"\W*(?:(?:what|which)(?:'?s| is| are)? )?(?:the )?best (?:rated )?hotels?(?: there| here| is best)?\W*|\W*which hotel is (?:the )?best\W*", x): return _message(state, 'sort hotels by rating')
    if re.search(r"\bwheel ?chairs?\b|\b(?:is|are) (?:it|this|that|goa|the \w+) safe\b|\bsafe for\b|\bdisabled\b|\bwomen safety\b", x):
        return _ask(state, 'I compare prices, so I cannot promise that. Ask the hotel and the airline before you pay; both answer such questions by phone.')
    if re.fullmatch(r"\W*(?:ok(?:ay)? )?(?:thanks?|thank you|thx|shukriya|dhanyavaad|bye)\b.{0,30}", x):
        state['waiting'], state['offers'] = None, []
        return dict(text=f"You are welcome. The total is {_rs(b['total']['likely'])}. Open each page once more before you book.", question=None, bill=b, changed=[], calls=0)
    if re.search(r'\b(?:trust|reliable|real|fake|genuine)\b.*\b(?:rating|review)s?\b', x): return _ask(state, 'The ratings are from guests on Expedia or Google, out of 10. I show them as they stand there, and I say it when a hotel has none.')
    if m := re.search(rf"\b(?:one|a|an|my|our|1|2|two|some)(?: of (?:us|them|my friends))? ?(?:\w+ )?(?:{_THEIR}|person|people)? (?:is|are|will be|will|would)? ?(?:coming|come|flying|fly|joining|join|travelling|starting|start)\w* from ({_KNOWN})\b", x):
        if not re.search(r'\bwe\b', x) and m[1] != t['from'].lower(): return _ask(state, f"In this bill everyone starts from {t['from']}. For somebody who starts from {m[1].title()}, open a second trip with that city, and add the two totals.")
    if m := re.fullmatch(r'\W*(?:what if |and if |if |can )?(?:we|i) (?:leave|start|go|fly|travel|depart)(?: out)?(?: on)? (?:the )?(\d\d?)(?:st|nd|rd|th)?(?: instead)?\W*', x):  # the day alone: the month and the nights stay
        try: go = t['go'].replace(day=int(m[1]))
        except ValueError: go = None
        if go and go > state['today']: return _message(state, f"{go:%-d %B %Y} to {go + (t['back'] - t['go']):%-d %B %Y}")
    if re.search(r"\b(?:separate|single|own|different) (?:bed ?)?rooms?\b|\b(?:would|will|can|could|want to|to)? ?share\b(?! (?:the |a )?(?:bill|quot\w+|link|details?|plan|trip))|\bsingles\b", x): return _ask(state, 'I count one room for two people and cannot change that yet. Every room more costs the room price on the bill again.')
    if re.search(r"\b(?:late|delay\w*|cancel\w*|miss(?:es|ed)?)\b", x) and re.search(r'\b(?:train|flight|bus|plane)\b', x): return _ask(state, 'I do not know about delays. If one day matters, arrive a day before it: say for example "exam on 6 January", and I keep that day.')
    if re.fullmatch(r"\W*(?:i|we) (?:can'?t|cannot|can not|must not) miss (?:it|this|that|(?:the|my|our|her|his) \w+)\W*|\W*(?:it is|it's|its|this is) (?:very |really |so )?(?:important|urgent)\W*", x):
        if not state.get('must'): return _ask(state, 'On which day must you be there? Say for example "exam on 6 January".')
        state['note'] = f"Noted: you are there the day before {state['must'][1]:%-d %B}, and I keep that day."
        return _message(state, 'find a way') if t['budget'] and b['total']['likely'] > t['budget'] else _ask(state, '')
    return None


WEEK = 'monday|tuesday|wednesday|thursday|friday|saturday|sunday'
KIN = r"(?:uncle|aunt\w*|friends?|brother|sister|cousins?|parents|family|relatives?|in-?laws|son|daughter|mother|father|grand\w+|colleague)(?:'s)?"


def _own(state, x):
    """What the person has already, a small number as the budget, a day of the week: read before the general rules, which took these for something else."""
    b, t = state['bill'], state['trip']
    has = lambda p: re.search(rf'\b(?:{p})\b', x)
    sum_ = lambda *ids: sum(l['likely'] or 0 for l in b['lines'] if l['id'] in ids and l['group'] == 'must pay')
    if has(rf"(?:stay\w*|sleep\w*|live|living|crash\w*) (?:with|at) (?:my |our |a |an |his |her |the )?{KIN}|(?:have|got|booked) (?:a |an |my |our |the )?(?:own )?(?:hotel|room|house|flat|apartment|place)(?: \w+)? already|already (?:have|got|booked)(?: \w+){{0,2}} (?:hotel|room|place)|(?:don'?t|do not) need (?:a |the |any )?(?:hotel|room)|(?:flights?|tickets?|travel) only|(?:only|just) (?:the )?(?:flights?|tickets?)(?: \w+)? no (?:hotel|room)") and (rest := sum_('room', 'room_tax')) and b['total']['likely']:
        return _ask(state, f"Then take the room and its tax off: {_rs(b['total']['likely'])} less {_rs(rest)} is {_rs(b['total']['likely'] - rest)} for the way there and back. The bill itself keeps the room line.")
    if has(r'already (?:have|got|booked|bought|paid)(?: \w+){0,3} (?:tickets?|flights?)|(?:have|got|booked|bought)(?: \w+){0,3} (?:tickets?|flights?) already|(?:tickets?|flights?) (?:is|are) (?:already )?(?:booked|bought|done|paid)') and (rest := sum_('flight_out', 'flight_back', 'road_out', 'road_back')) and b['total']['likely']:
        return _ask(state, f"Then take the way there and back off: {_rs(b['total']['likely'])} less {_rs(rest)} is {_rs(b['total']['likely'] - rest)} for the room and its tax. The bill itself keeps these lines.")
    if (m := re.fullmatch(r"\W*(?:(?:no|sorry|actually|but|and|well)\W+)*(?:my |our |the )?(?:max |total |whole |real )?budget (?:is |was |= ?)?(?:actually |only |just |really |around |about |max )*(\d\d\d?)(?: only| max| total)?\W*", x)) and (t['budget'] or 0) >= 1000:
        state['note'] = f'I read {m[1]} as {_rs(int(m[1]) * 1000)}.'; return _message(state, f'budget {int(m[1]) * 1000}')
    if has(r'(?:better|nicer|bigger|good|nice) (?:room|hotel)') and has(r'(?:same|within|in|without) (?:the |my |our |this )?(?:budget|price|money|cost|paying more|more money)'):
        now = next((l['likely'] for l in b['lines'] if l['id'] == 'room'), None); rooms_ = b['trip']['rooms'] * b['trip']['nights']
        up = next((h for h in sorted(b['hotels']['all'], key=lambda h: h['rs']) if now and h['rs'] * rooms_ > now), None)
        if not up: return None
        more, over = up['rs'] * rooms_ - now, bool(t['budget'] and b['total']['likely'] > t['budget'])
        return _ask(state, f"The next room up is {up['name']}{', in ' + up['area'] if up.get('area') else ''}: {_rs(up['rs'])} a night, {_rs(more)} more for the stay, before tax. " + (f"You are over {_rs(t['budget'])} now, so something else has to give for it: say \"find a way\" first. " if over else '') + 'Say its name, and I take it.')
    if re.fullmatch(r"\W*(?:is there |do you have |anything |something |maybe |or |give me |show me |a |the )*(?:in between|in the middle|middle (?:one|option|way))\W*", x): return _message(state, 'both')
    if m := (has(rf"(?:skip|drop|cut|remove|minus|less|reduce|shorten)(?: it)?(?: by)? ({NUM}|one|two|three|a) (?:nights?|days?)|({NUM}|one|two|three|a) (?:nights?|days?) (?:less|fewer|shorter)") or has(r'(?:shorter|shorten|fewer|less) (?:the |our |my )?(?:stay|trip|nights?|days?)|(?:stay|trip) (?:a bit |a little )?shorter')):
        k = next((g for g in m.groups() if g), 'a'); k = 1 if k in ('a', 'one') else _n(k); back = t['back'] - D.timedelta(k)
        return _message(state, f"{t['go']:%-d %B %Y} to {back:%-d %B %Y}") if back > t['go'] else _ask(state, 'One night is the shortest stay I price.')
    if has(rf"(?:not (?:to )?|(?:bored|tired|sick) of ){t['to'].lower()}\W*$|(?:somewhere|some ?place|anywhere|another place|other place|different place) (?:else|cold\w*|warm\w*|hot|cheap\w*|near\w*|quiet\w*|different|other)|(?:another|other|different) (?:place|city|destination)") and not has('hotel|room') and not has(rf"(?:but|to|go) (?!{t['to'].lower()})({_KNOWN})"):
        from . import wants
        names = [n for n in wants.ideas(f"{x}, but not {t['to']}", t['from'], t['go']) if n != t['to']] if S.asks() else []
        if len(names) > 1: return _ask(state, f"These would fit: {', '.join(names)}. Say \"to {names[0]}\", and I price it with the same days and people.")
        return _ask(state, f"Then name the place, for example \"to Manali\", and I price it with the same days and people. I do not choose places myself.")
    if m := re.fullmatch(r"\W*(?:can you |could you |please )?(?:do|make|get|manage|fit|finish|bring|keep)(?: it| this| that| everything)? (?:in|for|within|under|to) (\d\d?\d?)(?: ?k)?(?: only| max| please)?\W*", x):
        if (t['budget'] or 0) >= 1000: state['note'] = f'I read {m[1]} as {_rs(int(m[1]) * 1000)}.'; _message(state, f'budget {int(m[1]) * 1000}'); return _message(state, 'find a way')
    if has(r'(?:night|overnight|sleeper) trains?'): return _message(state, 'by sleeper train')
    if has(r'instal+ments?|emi|pay later|credit card|debit card|upi|cash|gpay|paytm'): return _ask(state, 'How you can pay is up to the site that sells it. Open the page of the line, and it shows the ways to pay before you confirm.')
    if m := re.fullmatch(r"\W*(?:(?:no|sorry|i|we|said|meant?|mean|want|wanted|it is|its|it's|actually|please|days?|dates?|from|the)\W+)*(\d\d?)(?:st|nd|rd|th)? ?(?:-|to|till|until) ?(?:the )?(\d\d?)(?:st|nd|rd|th)?(?: please)?\W*", x):
        if int(m[1]) < int(m[2]) <= 31: return _message(state, f"{m[1]} to {m[2]} {t['go']:%B}")
    if re.fullmatch(r"\W*(?:(?:make|do|let us|lets|let's|we|i|want|stay|it|for|can|the|trip|to|be) )*(?:a|one|1|full|whole|a full|a whole) week(?: please| instead| long| trip)?\W*", x): return _message(state, f"{t['go']:%-d %B %Y} to {t['go'] + D.timedelta(7):%-d %B %Y}")
    if (m := has(r'(?:start|leave|go|fly|depart|travel)\w*(?: \w+){0,2} (?:1|one|a|2|two) days? (before|earlier|early)')) and not has(EVENT):
        go = t['go'] - D.timedelta(2 if re.search(r'\b(?:2|two) days?', x) else 1)
        return _message(state, f"{go:%-d %B %Y} to {t['back']:%-d %B %Y}") if go > state['today'] else _ask(state, 'That day is over already.')
    if has(r'(?:train|bus)') and has(r'plane|flight|fly\w*') and has(r'which|cheaper|or|vs|versus|compare|better'): return _message(state, 'make it cheaper') if not t.get('by') else None
    if has(r'(?:taxis?|cabs?|rides?)') and has('airport') and (l := next((l for l in b['lines'] if l['id'] == 'ride_there' and l['likely']), None)): return _ask(state, f"The airport rides there are {_rs(l['likely'])} in our own estimate, from {_rs(l['low'])} to {_rs(l['high'])}. {l['note'] or ''}")
    if has(r'(?:two|2|different) (?:different )?hotels') and has(r'stay|sleep|split|book'): return _ask(state, 'I price one hotel for all the nights. For two hotels, open a second trip for the other nights and add the two totals.')
    if has(r'(?:for|is) (?:my )?(?:parents|mom and dad|friends?|boss|sister|brother)') and has(r'not (?:for )?(?:me|us)'): return _ask(state, f"That is fine: the bill counts {t['people']} {'person' if t['people'] == 1 else 'people'}, whoever goes. Tell me if the number is another one.")
    if re.fullmatch(r"\W*(?:would|will|is|could|can) (?:a |the )?(?:bus|train)s? (?:be |is )?(?:cheaper|less|better)\W*", x) and not t.get('by'): return _message(state, 'make it cheaper')
    if m := has(r'(?:only|just)(?: have| get| got)? (\d) days?(?: off| free| leave| holiday)|(?:have|get|got)(?: only| just)? (\d) days? (?:off|free|leave|holiday)'):
        k = int(m[1] or m[2])
        if k > 1: return _message(state, f"{t['go']:%-d %B %Y} to {t['go'] + D.timedelta(k - 1):%-d %B %Y}")
    if has(r'(?:upgrade|better|nicer|different|change|other)') and has(r'(?:room|hotel)') and has(r'(?:for )?(?:one|1|a|the last|the first|last|first) night'): return _ask(state, 'I price one room for all the nights. For one better night, open a second trip for that night and compare the two.')
    if has(r'(?:return|back|home|flight|plane)') and (m := has(r'too (late|early)')): return _message(state, ('morning' if m[1] == 'late' else 'evening') + ' flight' + (' back' if has('return|back|home') else ''))
    if has(r"(?:can'?t|cannot|cant|don'?t|dont|no|not|won'?t)(?: \w+){0,2} (?:leave|holiday|off|free|available|go|travel)") and (m := has(WEEK)): return _ask(state, f"Then name the days that suit you, for example \"{t['go'] + D.timedelta(1):%-d} to {t['back'] + D.timedelta(1):%-d %B}\". {t['go']:%-d %B} is a {t['go']:%A} and {t['back']:%-d %B} is a {t['back']:%A}.")
    if m := has(r'(south|north) goa'):
        if t['to'].lower() == 'goa' and re.fullmatch(r"\W*(?:(?:what about|how about|and|we|i|want|prefer|would like|like|rather|to|stay|be|in|the|a|hotel|room|near|around|please|instead|is|better) )*(?:south|north) goa(?: please| instead| then)?\W*", x):
            place = 'Colva' if m[0].startswith('south') else 'Calangute'
            state['note'] = f"I look around {place}, in the {m[0].split()[0]}."; return _message(state, f'hotel near {place}')
    if (m := re.search(rf'\b(?:on |this |next |by )?({WEEK})\b', x)) and not re.search(r'\d', x) and len(set(re.findall(WEEK, x))) == 1 and not has(r'which|closed|open'):
        near = lambda d: min((d + D.timedelta(i) for i in range(-3, 4)), key=lambda e: (e.strftime('%A').lower() != m[1], abs((e - d).days)))
        if has(r'(?:come|coming|get|getting|be|fly\w*|go|going|travel\w*) (?:back|home)|return\w*'):
            back = near(t['back']); back += D.timedelta(7) if back <= t['go'] else D.timedelta(0)
            if back == t['back']: return _ask(state, f"You come back on {back:%A, %-d %B} already.")
            return _message(state, f"{t['go']:%-d %B %Y} to {back:%-d %B %Y}")
        if has(r'leav\w+|start\w*|go|going|fly\w*|depart\w*|travel\w*'):
            go = near(t['go']); go += D.timedelta(7) if go <= state['today'] else D.timedelta(0)
            if go == t['go']: return _ask(state, f"You leave on {go:%A, %-d %B} already.")
            return _message(state, f"{go:%-d %B %Y} to {go + (t['back'] - t['go']):%-d %B %Y}")
    return None


def _about(state, text):
    """Free sentences by their subject, before the wider topics."""
    x, b, t = re.sub(r'\s+', ' ', text.lower().replace('’', "'")).strip(), state['bill'], state['trip']
    has = lambda p: re.search(rf'\b(?:{p})\b', x)
    line = lambda k: next((l for l in b['lines'] if l['id'] == k), None)
    full = lambda words: dict(_ask(state, words), view='full')
    if has(r'whats ?app|e-?mail|sms|pdf|print|download|screenshot|send (?:it|this|me)|share (?:it|this)'): return full('I cannot send messages. Here is the full bill with every page: copy it, or take a picture of it.')
    if has(r'(?:how|where) (?:do|can|to|should|shall) ?(?:i|we)? ?(?:pay|book|buy|reserve)|(?:what|whats|what\'s) (?:is )?next|next step|now what|what now|what (?:do|should) (?:i|we) do|ready to (?:book|pay)|book (?:it|this|now|everything|all)'):
        return full('Open the page of each line, look at the price once more, and pay there: first the way there and back, then the room. I take no money.')
    if (m := re.fullmatch(rf"(?:\W*(?:sorry|no|oh|wait|actually|i|we|meant?|mean|it is|in))+ ({'|'.join(bare_.MONTHS)})\W*", x)): return _small(state, f'in {m[1]}')
    if has(rf'{EVENT}') and (m := has(r'(?:on |the )*(\d\d?)(?:st|nd|rd|th)')) and not re.search(MONTH, x): return _message(state, f"{re.search(EVENT, x)['what']} on {m[1]} {t['go']:%B}")
    if has(r'(?:office|company|work|boss|client|dad|father|parents) (?:pays?|is paying|will pay|covers?)') and has(r'flights?|tickets?|travel'): return _own(state, 'the flights are paid')
    if has(r'(?:scared|afraid|fear|nervous|hates?)\w*(?: \w+)? (?:fly\w*|flights?|planes?)'): return _message_with(state, 'Then without a plane.', 'by train')
    if has(r'(?:is|does|are)(?: \w+){0,3} (?:for |include )?(?:the )?(?:return|both ways|round trip|two ways?|coming back)'): return _ask(state, 'Yes, the total is for the way there and the way back.' if any(l['id'] in ('flight_back', 'road_back') and l['likely'] for l in b['lines']) else 'I have no price for the way back in this total.')
    if has(r'simpl[ey]|short version|in short|too many (?:numbers|words)|confus\w+|summary|paying for|what (?:is|all is|do i get)(?: \w+){0,2} (?:included|get)'):
        return _ask(state, f"In short: {_rs(b['total']['likely'])} for {t['people']} {'person' if t['people'] == 1 else 'people'}, {t['go']:%-d} to {t['back']:%-d %B}, for " + _and([l['name'].split(',')[0] for l in b['lines'] if l['group'] == 'must pay' and l['likely'] and l['id'] != 'room_tax']) + f", with the room tax. Food and rides are about {_rs(b['plan']['likely'])} more.")
    if has(r'(?:let me|i will|need to|have to|want to|wait|i\'ll) (?:think|see|ask|check|discuss|talk)|thinking|later then|one (?:minute|sec\w*|moment)'): return _ask(state, 'Take your time. The plan stays here as it is.')
    if has(r'photos?|pictures?|pics?|images?|where (?:exactly )?is (?:the |my |this )?(?:hotel|room)|address'): return full('The room line has the page of the hotel, with its pictures and its place.')
    if has(r'(?:have to|must|need to) pay|pay (?:everything|all|now|later)'): return _ask(state, 'You pay me nothing. Each site takes its own payment when you book there.')
    if has(r'students?|senior citizen|coupons?|promo\w*|offers?|cashback'): return _ask(state, 'I do not know such discounts. The site can show one when you pay, so the price could only be lower. Say "cheaper", and I look for other ways.')
    if has(r'what time|when (?:do|does|is|will)|how (?:many hours|long)') and has(r'fly|flight|leave|plane'): return _ask(state, 'I read the price of the day and not the hour of the flight here. The page of the flight line shows the times.')
    if has(r'are you (?:sure|certain)|really|confirm\w*'): return _message(state, 'how sure are you')
    if has(r'(?:hotel|room)') and has(r'name|which (?:one|hotel|room)|what hotel|called'): return _ask(state, 'The room is in ' + _room_words(b))
    if has(r'(?:check|look|search|try) (?:it |this )?(?:again|once more|one more time)'): return _message(state, 'make it cheaper')
    if has(r'(?:two|2|three|3|more|some|other) (?:options?|choices|plans)'): return _message(state, 'make it cheaper')
    if has(r'(?:above|over|below|at least|minimum) (?:\d|\w+) (?:rating|stars?|points)|rat(?:ing|ed) (?:above|over|at least|of)'): return _message(state, 'sort hotels by rating')
    if has(r'(?:my own|own|have a|our) (?:car|bike)'): return _message(state, 'by car')
    if has(r'keep (?:it|this)|decide'): return _ask(state, 'Take your time. The plan stays here as it is.')
    if has(r'stop (?:at|in|over)|on the way|via'): return _ask(state, 'I price one place for each trip, without stops. Open a second trip for the other place and add the totals.')
    if has(r'(?:hotel|room|it) (?:is )?(?:too |very |so |that )*far'): return _message(state, 'sort hotels by distance')
    if has(r'(?:which|what) airport|where (?:will|do|does|would) (?:we|i|it|the flight) (?:land|arrive|start)') and (l := line('ride_there')): return _ask(state, l['note'] or 'I have no airport for this trip.')
    if has(r'(?:which|what) (?:web ?)?(?:site|page|app)'): return full('Every line of the bill has its own page. Here they are.')
    if has(r'(?:kids?|child\w*|son|daughter|baby|infant|toddler)') and has(r'pay|free|ticket|count|charge|fare|years?|is \d'): return _ask(state, 'I count every traveller at the full price. A child can cost less: under 2 on a plane, and under 5 on a train, are the usual limits, so check it on the page before you pay.')
    if has(r'trust|sure about|safe|for couples|unmarried|couple friendly|local id') and has(r'hotel|room|this|it'): return _ask(state, 'I only read its price and its guest rating. Look at its page, or say "another hotel".') if not has('price') else _message(state, 'how sure are you')
    if has(r'what do you think|your view|good time|right time|best time|good season'): return _topic(state, 'would you recommend it')
    if has(r'(?:other|different|another) (?:airlines?|flights?|plane)'): return _ask(state, 'Name the airline, for example "IndiGo" or "Air India", or say "morning flight" or "evening flight".')
    if has(r'(?:later|earlier|end|middle|beginning|start) (?:in|of) (?:the month|\w+ary|' + '|'.join(bare_.MONTHS) + ')') or has(r'book (?:it )?(?:later|tomorrow|next week|now or)'):
        return _ask(state, 'I know only the prices of today. Prices can go up or down until you book.') if has('book') else _ask(state, 'Tell me the two dates, for example "' + f"{t['go'] + D.timedelta(7):%-d} to {t['back'] + D.timedelta(7):%-d %B}" + '", and I price them.')
    if has(r'3 ?-?stars?|three ?-?stars?|2 ?-?stars?'): return _ask(state, 'I do not read star ratings. I take rooms by price and guest rating: say "cheapest", "best value" or "comfort".')
    if has(r'(?:hotel|room)') and has(r'accha|acha|achha|badhiya|mast|sahi'): return _message(state, 'better hotel')
    if has(r"(?:no|not|don'?t|dont|without)(?: \w+){0,2} (?:taxis?|cabs?|rides)"): return _ask(state, f"The rides are not in the total of {_rs(b['total']['likely'])}. They stand beside it in our own estimate, so you can leave them out.")
    if has(r'(?:like|as|how) (?:it was )?before|as it was|previous (?:one|plan)|old (?:one|plan)|go back to (?:the )?(?:first|old|last)'): return _message(state, 'undo')
    if has(r'festivals?|events?|holidays?|things to do|what to do|sightsee\w*|places to (?:see|visit)|party|nightlife'): return _ask(state, 'I only compare prices, so I do not know what is on there. The dates and the total stay as they are.')
    if has(r'reach|arrive|land|be there') and has(r'by|before'): return _ask(state, 'I can choose by the time a flight leaves, not by when it lands. Say for example "morning flight".')
    if has(r'(?:two|twin|double|single|extra|separate|2|3|three|king|queen|one|big) ?-?beds?|bed for'): return _ask(state, f"I count {b['trip']['rooms']} room{'s' * (b['trip']['rooms'] > 1)} for {t['people']}. The pages do not tell me the beds: ask the hotel for them before you pay.")
    if has(r'(?:how many|need|another|extra|more|two|three|2|3|one|1) (?:\w+ )?rooms?'): return _ask(state, f"I count {b['trip']['rooms']} room{'s' * (b['trip']['rooms'] > 1)} for {t['people']}, two people in a room. Every room more costs the room price on the bill again.")
    if has(r'later|evening|late') and has(r'in the day|time|leave|fly|flight|depart') and not has(r'days? later|later (?:date|month|week)|wake|night less'): return _message(state, 'evening flight')
    if has(r'earlier|early') and has(r'in the day|flight') and not has(r'no|not|days? earlier'): return _message(state, 'morning flight')
    if has(r'airport|station') and has(r'close|near|far|distance|how long|away') and (l := line('ride_there')) and (m := re.match(r'(.*?about \d+ km each way)', l['note'] or '')): return _ask(state, f"{m[1]}. I count {_rs(l['likely'])} for these rides, our own estimate.")
    if has(r'split|share the (?:cost|bill)|each pays?|pay for my own|my share|per head|divide'): return _message(state, 'how much per person')
    if has(rf'(?:friend|{KIN}|he|she|they|one)') and has(r'join\w*|come|comes|coming|leav\w*') and has(r'(?:second|third|2(?:nd)?|3(?:rd)?|last|next|other|different) (?:day|date|flight)|later|early|earlier'): return _ask(state, 'I count everyone for the same days. For somebody with other days, open a second trip and add the two totals.')
    if has(r'(?:only|just)') and has(r'flights?|tickets?') and has(r'show|cost|price|much|tell|see|need|want'):
        way = [l for l in b['lines'] if l['id'] in ('flight_out', 'flight_back', 'road_out', 'road_back') and l['likely']]
        if way: return _ask(state, f"{_rs(sum(l['likely'] for l in way))} for the way there and back: " + '; '.join(f"{l['name']} {_rs(l['likely'])}" for l in way) + '.')
    if has(r'(?:just|only) (?:need |want )?(?:a )?(?:bed|place to sleep)|(?:don\'?t|do not|dont|not) (?:care|mind|bother)\w*(?: \w+){0,2} (?:hotel|room)|any (?:hotel|room) (?:is|will)|(?:basic|simple) (?:hotel|room|place)|hostels?|dorm\w*'):
        low = min(b['hotels']['all'], key=lambda h: h['rs'], default=None)
        if t['style'] != 'saving': return _message(state, 'cheapest hotel')
        return _ask(state, f"You have the cheapest class already. The lowest named hotel I read is {low['name']}, {_rs(low['rs'])} a night." if low else 'You have the cheapest class of rooms already.')
    if has(r'quieter|calmer|cleaner|nicer|cosier|prettier|less crowded|not crowded'): return _message_with(state, 'I cannot check that, but I can show what guests rate best.', 'sort hotels by rating')
    if has(r'dirty|ugly|bad|horrible|awful|looks? old|don\'?t like|dont like|not good|hate') and has(r'hotel|room|place'): return _message(state, 'another hotel')
    if has(r'veg|vegetarian|vegan|jain|halal|non-?veg|allerg\w+|diet') or has(r'eat\w*|food|cook\w*|restaurants?|street food|meals?') and has(r'small|cheap|simple|local|only|street|own|cook\w*|less|little|dhabas?'):
        l = line('food'); return _ask(state, f"Food is {_rs(l['likely'])} in our own estimate, from {_rs(l['low'])} for simple places to {_rs(l['high'])}. It stands beside the total and not in it.") if l and l['likely'] else None
    if has(r'scoot\w+|bikes?|motor ?bikes?|activa|rent a car|self ?drive|public transport|local bus|walk everywhere'):
        l = line('local'); return _ask(state, f"Getting around is {_rs(l['likely'])} in our own estimate, from {_rs(l['low'])} to {_rs(l['high'])}. Two scooters are the low end.") if l and l['likely'] else None
    if has(r'bags?|baggage|luggage|suitcases?|kg|kilos?'): return _ask(state, 'Checked bags are not in the total. Some of the cheapest fares are cabin bag only, and the price pages do not say which: look at the fare before you book.')
    if m := has(r'(?:is|are|age|aged) (6\d|7\d|8\d|9\d)|(6\d|7\d|8\d|9\d) ?(?:years?|yrs?)'):
        state['old'] = True
        return _message_with(state, 'Then I keep the plane, the shortest way.', 'keep the flight') if not t.get('by') else _ask(state, 'For that age I would take the plane, the shortest way. Say "by plane" to go back to it.')
    if has(r'(?:last time|before|earlier|yesterday|previous\w*|other site|makemytrip|goibibo|skyscanner|google|online|website)') and has(r'more|less|cheaper|higher|lower|different|changed|was|than|shows?|says?'): return _ask(state, 'Prices move, and every site has its own. Each line on the bill has its page and the day I read it: compare there, with the same dates and people.')
    if m := re.search(r'\b(?:near|close to|next to|around|beside)(?: to)? (?:the )?([a-z]+)(?: beach| area| side)?\W*$', x):
        if m[1] not in ('here', 'there', 'it', 'me', 'us', 'that', 'airport', 'station') and not re.search(r'\d', x): return _message(state, f'hotel near {m[1]}')
    return None


def _room_words(b):
    """The room of the bill. Without one name it is the middle of several prices, and the hotels that were read stand next to it."""
    l = next(l for l in b['lines'] if l['id'] == 'room')
    if not l['name'].startswith('Room in '): return l['name'].rsplit(',', 1)[0] + (f", in {h['area']}" if (h := next((h for h in b['hotels']['all'] if l['name'].startswith(h['name'])), None)) and h.get('area') else '') + '.'
    some = b['hotels']['all'][:3]
    return f"{l['name'][8:].split(',')[0]}, not one hotel yet: the price is the middle of several pages." + (' Hotels I read there: ' + '; '.join(f"{h['name']}, {_rs(h['rs'])} a night" for h in some) + '. Say a name, and I take it.' if some else ' Open the page of the room line to choose one.')


def _message_with(state, note, words):
    state['note'] = note; return _message(state, words)


def _web(state, text):
    """A question about the place, answered from web pages. The bill stays as it is."""
    before, r, x = len(S.CALLS), None, re.sub(r'\s+', ' ', text.lower().replace('’', "'")).strip()
    if S.asks():
        try: from . import apps
        except ImportError: apps = None  # without the Produck program the web answer is enough
        r = apps and guide.maps(state, x, apps.run)
    by = 'Google Maps' if r else ''
    r = r or guide.web(state, text)
    return r and dict(_ask(dict(state, waiting=None), r[0]), question=state['waiting'], pages=r[1], places=r[2], by=by, guide=True, calls=len(S.CALLS) - before)


def _nearest(state, text):
    """The last answer: still about the subject of the sentence, with what can be done there."""
    x = text.lower(); has = lambda p: re.search(rf'\b(?:{p})\b', x)
    if has(r'hotels?|rooms?|stay\w*|beds?|resorts?|villas?|night'): return 'About the room I can do this: another hotel, one near a place, the best rated, or a cheaper one. Which?'
    if has(r'flights?|fly\w*|planes?|airlines?|airport|seats?|tickets?'): return 'About the flight I can do this: a morning or an evening one, one airline, other days, or a train or bus instead. Which?'
    if has(r'days?|dates?|week\w*|month|early|late\w*|time'): return 'About the days: tell me two dates, for example "5 to 9 january", and I price them.'
    if has(r'price|cost\w*|money|pay\w*|rupees|total|bill|amount|spend\w*'): return 'About the money: say "cheaper", tell me your budget, or ask "how sure are you".'
    return 'I am not sure what you mean. Do you want it cheaper, on other days, or with another hotel? You can also change the people, the budget or the way you travel.'


def _topic(state, text):
    """What no rule reads, after there is a price: say what it is about, and do the useful next thing. None when even that is open."""
    x, b, t = re.sub(r'\s+', ' ', text.lower().replace('’', "'")).strip(), state['bill'], state['trip']
    has = lambda p: re.search(rf'\b(?:{p})\b', x)
    over = bool(t['budget'] and b['total']['likely'] and b['total']['likely'] + b['plan']['likely'] > t['budget'])

    def then(words, note=''):
        if note: state['note'] = note
        return _message(state, words)
    if has(r'(?:arrive|reach|be there|get there|come|land)\w*') and has(r'(?:day|evening|night) before|(?:a|one) day (?:early|earlier)') and t['go'] - D.timedelta(1) > state['today']:
        return then(f"{t['go'] - D.timedelta(1):%-d %B %Y} to {t['back']:%-d %B %Y}", 'You arrive one day earlier.')
    if has(r'food|eat\w*|meals?') and has(r'how much|cost|spend|price'): return then('how much is food')
    if has(r'(?:january|february|march|april|may|june|july|august|september|october|november|december)') and has(r'better|cheaper|than|or'): return _ask(state, 'I price only the days that you name. Say other dates, and I tell you what they cost.')
    if has(r'half ticket|child(?:ren)? ticket|kids? ticket|discount for'): return _ask(state, 'I count every traveller at the full fare. Children can cost less on a train: the railway page shows it when you book.')
    if m := has(r'(?:near|around|close to|in|at) ([a-z]+)$') or has(r'(?:near|around|close to) ([a-z]+)'): return then(f'hotel near {m[1]}') if m[1] not in ('here', 'there', 'it', 'the', 'me', 'us') and not has('from|to') else None
    if has(r'land|arrive|reach') and (m := has(r'(?:before|by) (noon|\d\d?(?::\d\d)? ?(?:am|pm)?)')): return _ask(state, 'I can choose by the time a flight leaves, not by when it lands. Say for example "flight before 9 am".')
    if has(r'(?:skip|drop|avoid|without|instead of) (?:the |a |any )?(?:flights?|plane|flying)'): return then('by train')
    if has(r'pain|pregnant|ill|illness|fever|weak|vomit\w*|sick'): return then('keep the flight', 'Then I keep the plane, the shortest way.') if not t.get('by') else _ask(state, 'The plane is the shortest way I price. Say "by plane" to go back to it.')
    if has(r'(?:no|not|don\'?t have|nahi)(?: \w+){0,2} money|money nahi|poor|broke'): return then('find a way' if over else 'make it cheaper')
    if has(r'quiet|peaceful|calm|lonely|clean|good|nice|aesthetic|romantic') and has(r'place|hotel|room|stay|area'): return then('sort hotels by rating', 'I cannot check that, but I can show what guests rate best.')
    if has(r'(?:prices?|rates?|fares?)') and has(r'today|now|current|live|latest|old|fresh|real'): return then('how sure are you')
    if has(r'how (?:long|many hours)') and has(r'take|journey|travel|trip|reach|get there'):
        leg = next((l for l in b['lines'] if l['id'] in ('road_out', 'flight_out')), None)
        return _ask(state, f"{leg['name']}: " + (f"{leg['note']}" if leg.get('note') and re.search('hour', leg['note']) else 'I read the price and not the hours. The page of that line shows them.')) if leg else None
    if has(r'far|distance|how near') and has(r'airport|station|beach'): return then('sort hotels by distance')
    if has(r'prove|proof|evidence|believe|correct|accurate|true'): return then('how sure are you')
    if has(r'robot|bot|human|who (?:are|made) you|your name|ai|chatgpt'): return _ask(state, 'I am Bille, a program that reads prices from web pages and adds them up. No person answers here.')
    if has(r'god bless|bless you|love (?:it|this)|great|awesome|wow|good job|nice'): return _ask(state, f"Thank you. Your total is {_rs(b['total']['likely'])}.")
    if has(r'(?:hates?|tired|tiring|cannot|can\'?t|long|sick) (?:\w+ )?(?:journeys?|travel\w*|rides?|hours|drives?|sitting)'):
        return then('keep the flight') if not t.get('by') else _ask(state, 'The plane is the shortest way I price. Say "by plane" to go back to it.')
    if has(r'fast(?:est|er)?|quick(?:est|er)?|shortest'): return _ask(state, 'The plane is the fastest way I price.' + (' You have it now.' if not t.get('by') else ' Say "by plane" to take it.'))
    if m := has(r'evening|afternoon|morning|night|noon'):
        if has(r'fly\w*|flights?|return\w*|back|leav\w*|depart\w*'): return then(f"{m[0]} flight{' back' if has('back|return') else ''}") if not state.get('asked') else None
    if has(r'refund\w*|cancel\w*|breakfast|meals?|pool|gym|wi-?fi|lift|elevator|stairs?|parking|view|balcony|pets?|smoking|check-?in|check-?out|weather|rain|crowd\w*|seats?|luggage|passport|safe\w*|climb|walk'):
        return _ask(state, 'The pages I read do not tell me that. Every line of the bill has its page: look there, or ask the hotel or the airline before you pay.')
    if has(r'gst|tax(?:es)?|hidden|extra charges?'): return _ask(state, 'The room tax (GST) is its own line in the total. Flight prices are as their page shows them; a checked bag can cost extra.')
    if has(r'lots?|too much|high|expensive|costly|steep|pricey|less|lower|reduce|down|discounts?|save|saving|afford|kam|sasta|mehnga|cheap\w*|budget|tight|bargain') and not has(r'how much|food|eat\w*'): return then('find a way' if over else 'make it cheaper')
    if has(r'would you|should (?:i|we)|recommend\w*|suggest\w*|advi[cs]e|opinion|good (?:price|deal|plan|idea)|fair|worth(?: it)?|right price|which (?:one|is better)|better'):
        if over: return then('find a way', 'I would first bring it into your budget.')
        return _ask(state, f"I would take this plan: {_rs(b['total']['likely'])} is the best value among the pages I read. I have no prices from past seasons, so I cannot say if it is low for this time of year.")
    if re.fullmatch(r"\W*(?:(?:ok|okay|yes|chalo|haan|alright|fine|whatever)\W+)*(?:(?:i |we )?(?:will |'ll )?(?:take|book|want|go with|choose) (?:it|this|that)(?: one)?|(?:the )?(?:first|second|third|last|this|that) one|(?:theek|thik) (?:hai|h)\b.*|yeh? wala|yes|done|deal|(?:whatever )?final\w*|(?:sick|great|nice|cool|super|perfect|awesome)?\W*(?:do|take|book) (?:it|that|this))\W*", x):
        state['waiting'] = None
        return _ask(state, f"Then this is your plan: {_rs(b['total']['likely'])}. I do not book and take no money: open the page of each line, look at the price once more, and book there.")
    return None


def _message(state, text, choice=None):
    """One message. Every change keeps a copy of the trip before it, so "undo" gives back exactly what was there."""
    if re.fullmatch(AFRESH, text.lower()):
        today = state['today']; state.clear(); state.update(start(today))
        return dict(text='All right, from the beginning. Where do you want to go?', question='to', bill=None, changed=[], calls=0, afresh=True, guess=_guess(state))
    if state['past'] and state['past'][-1]['trip']['people'] < state['trip']['people'] and re.fullmatch(r"\W*(?:(?:ok|okay|and|so|then|now|no|actually)\W+)*(?:without (?:her|him|them)|(?:she|he|they) (?:is|are|will|does|do)?(?:n't| not)[ a-z]*)\W*", text.lower().replace('’', "'")): text = 'undo'  # who came last stays at home
    elif state['bill'] and state['trip']['people'] > 1 and re.fullmatch(r"\W*(?:she|he|they) (?:is|are|will|can|does|do)?(?:n't| ?not) (?:come|coming|join|joining|travel\w*|go|going)\W*", text.lower().replace('’', "'")):
        state['waiting'], state['q'] = 'people', 'How many are you now?'
        return dict(text=state['q'], question='people', bill=state['bill'], changed=[], calls=0, guess=_guess(state))
    if re.fullmatch(UNDO, text.lower()) and state['bill']:
        now, past = state['bill'], state['past']
        if past: state.update(past.pop())
        new, was = state['bill'], {l['id']: l['likely'] for l in now['lines']}
        text = ('Undone. ' + (f"The total is about {_rs(new['total']['likely'])} again." if new['total']['likely'] else 'The trip is as it was before.')) if now is not new else 'There is nothing to undo.'
        changed = [dict(id=l['id'], name=l['name'], before=was.get(l['id']), now=l['likely']) for l in new['lines'] if was.get(l['id']) != l['likely']]
        return dict(text=text + (' ' + state['q'] if state['waiting'] else ''), question=state['waiting'], bill=new, changed=changed, calls=0, pair=[h['name'] for h in state['pair']], guess=_guess(state))
    if state['bill'] and re.fullmatch(r'\W*(?:i am a |i\'m a )?freeters?(?: mode)?\W*', text.lower().replace('’', "'")):  # a small secret, see freeter.py
        return dict(text=freeter.say(state['bill'], _rs) + (' ' + state['q'] if state['waiting'] else ''), question=state['waiting'], bill=state['bill'], changed=[], calls=0, pair=[h['name'] for h in state['pair']], guess=_guess(state))
    before = copy.deepcopy({k: v for k, v in state.items() if k not in ('past', 'today')})
    r = _say(state, text, choice)
    if before['bill'] and (before['trip'], before['choice']) != (state['trip'], state['choice']): state['past'] = state['past'][-9:] + [before]
    return dict(r, guess=_guess(state))


CHEAPER = re.compile(r"\W*(?:(?:any|even|still|more|much|a bit|bit|lot|something|anything|make it|get it|go|ok|okay|and|but|so|yes|no|now|again|look for|find|show|a|me|is there|are there)\W+)*(?:cheaper|less expensive|lower)(?:\W+(?:please|options?|ones?|trip|way|ways|now|again|still|flights?|fares?|tickets?|than (?:this|that|it is|then it is)))*\W*"
                     r"|.*\b(?:make|get|bring|keep|cut|reduce|lower|find|look\w*|show|any|another|other|more|there|can|could|how|ways?|options?)\b.*\b(?:cheaper|less expensive|save (?:more |some )?money|save (?:more|some|a bit|anything)|(?:cut|reduce|lower|bring down) (?:the |my |our )?(?:costs?|price|total|bill))\b(?! (?:hotels?|rooms?|than [a-z]+$)).*"
                     r"|\W*(?:please )?(?:cut|reduce|lower|bring down|drop) (?:the |my |our )?(?:costs?|price|total|bill)(?: please)?\W*|\W*(?:can (?:you|we) )?(?:bring|get|push|take) (?:it|this|that|the price|the total) (?:down|lower)(?: (?:a bit|more|further|please))*\W*"
                     r"|\W*(?:(?:can you |please )?(?:find|get|show|give)(?: me| us)? )?(?:a |any )?better (?:deal|price|offer)s?\W*"
                     r"|\W*(?:it is |it's |its |this is |that is |that's |the (?:trip|price|total) is )?(?:still |a bit |way )*(?:(?:too|very|so) )?(?:expensive|costly)(?: for (?:me|us))?\W*")
SASTA = r"(?!.*\b(?:sabse|hotel|room)\b).*\b(?:sasta|saste|sasti)\b.*|.*\b(?:kam karo|kam kar do|mehnga|mehenga|mahanga)\b.*"  # "thoda sasta karo", "isse sasta?", "bahut mehnga hai"
FIND = r".*\b(?:find|see|show|is there|any|look for)\b.*\bways?\b.*|.*\b(?:make|get|have) it (?:fit|work|possible|happen)\b.*|.*\b(?:i|we) (?:still |really |just )?(?:have to|must|need to) (?:go|be there|travel|reach)\b(?!.*(?:\d|\b(?:by|plane|train|bus|car|fly|flight)\b)).*"
EVENT = r'(?P<what>exams?|tests?|interview|wedding|marriage|shaadi|meeting|appointment|function|event|conference|funeral|ceremony|match|concert|party|hearing|surgery|operation|deadline|admission|joining|reporting|engagement|reception|birthday|anniversary)'
AT = rf'(?P<day>(?:\d\d?)(?:st|nd|rd|th)? (?:of )?{MONTH}|{MONTH} (?:\d\d?)(?:st|nd|rd|th)?)(?! ?(?:to|till|until|-|–))'


def read_event(x, today):
    """Something important on one day: "I have an exam on 5 january". (what, day, the words of the day) or None."""
    m = re.search(rf'\b{EVENT}\b(?: \w+){{0,4}}? {AT}', x)
    if not m:  # "in Goa on 6 January for an interview"
        m = re.search(rf'(?:\bon |\bby |^|, ){AT} for (?:an? |my |the |our |his |her )?(?:\w+ )?{EVENT}\b', x)
    if not m: return None
    got = read_dates(m['day'], dict(go=today, back=today + D.timedelta(1)), today)
    return (m['what'], got[0], m['day']) if got else None


KEEP = {'dates': r'(?:dates?|days?)', 'nights': r'(?:\d+ )?nights?|the length', 'way': r'(?:plane|flights?|flying)', 'room': r'(?:hotel|room)'}


def read_keep(x):
    """What must stay, or may change again: "my dates are fixed", "keep the plane", "the dates can change". {part: True or False}"""
    out = {}
    for part, w in KEEP.items():
        w = rf'(?:my |the |our |all |these |those )*(?:{w})'
        if re.fullmatch(rf"\W*(?:(?:i|we) )?(?:must |have to |need to |want to )?(?:keep|not change|(?:can't|cannot|can not|don't|do not) (?:change|move|give up)) {w}(?: as (?:they are|it is))?(?: please)?\W*|\W*{w} (?:is|are|must|can't|cannot|can not|should)(?: be)? (?:a must|needed|fixed|stay|not change|change|move|important|the same)\W*", x) and not re.fullmatch(rf'\W*{w} (?:must|should) (?:change|move)\W*', x): out[part] = True
        if re.fullmatch(rf"\W*(?:i|we) (?:really )?(?:need|want) (?:all )?(?:the |my |our |these |those )+(?:{KEEP[part]})\W*|\W*(?:i|we) (?:really )?(?:need|want) all (?:{KEEP[part]})\W*", x): out[part] = True
        if part == 'way' and re.fullmatch(r"\W*(?:please )?(?:no|not|without|i (?:don't|do not) (?:want|like)) (?:an? |the |by )?(?:trains?|bus|buses)(?: (?:or|and) (?:trains?|bus|buses))*(?: please)?\W*|\W*only (?:by )?(?:plane|flights?|fly|flying)\W*", x): out[part] = True
        if re.fullmatch(rf"\W*{w} (?:can|may|could) (?:change|move|be different)\W*|\W*(?:i|we) (?:can|could) (?:change|move|give up) {w}\W*", x): out[part] = False
    return out


LAST_WAY = r"\W*(?:no|none(?: of (?:them|these|those))?|nothing|neither|keep it|no thanks?|no thank you|leave it|not (?:these|those|any)(?: of them)?|no preference|as it is|keep it as it is)\W*"


def _gap(t, missed):
    """The ways to travel without a fare are named, so that their absence is not taken for an answer."""
    ways, closed = list(dict.fromkeys(missed)), S.mode() == 'saved' and any(('ground', w == 'bus', t['from'], t['to']) not in B.MEMO for w in missed)
    return '' if not ways else f"{' and '.join(ways).capitalize()} fares are not in the saved answers. A live search looks for them." if closed else f"I found no {' or '.join(ways)} fare from {t['from']} to {t['to']}, so {'they are' if len(ways) > 1 else 'it is'} not in this list."


def _cheaper(state, make, find=False):
    """Look for savings from the trip as it is now. Asked again, it looks further."""
    t, now, before = state['trip'], state['bill'], len(S.CALLS)
    c = state['cheap'] if state.get('cheap') and state['cheap']['trip'] == t else dict(trip=dict(t), seen=[], step=0, months=0)
    state['cheap'], state['offers'], found, missed = c, [], [], []
    short = t['budget'] and now['total']['likely'] > t['budget']
    if short and not c['step']: c['step'] = len(cheaper.REACH) - 1  # far from the budget, small steps only waste time: the best days of all come first
    head = f"Now it is {_rs(now['total']['likely'])}. "
    keep, must = tuple(sorted(state.get('keep') or ())), state['must'][1] if state.get('must') else None
    gentle = bool(t['elder'] or state['who'] == 'family' or state.get('old'))
    if must and not t['go'] < must <= t['back']: must = state['must'] = None  # the person has moved the trip away from that day
    if t['budget'] and (now['total']['likely'] > t['budget'] or find and cheaper.whole(now) > t['budget']) and not now['missing'] and c.get('closest') != keep:  # over the budget: the whole way there at once, with what has to give
        c['closest'] = keep; o = cheaper.closest(make, t, now, state['today'], t['budget'], keep, missed, must, gentle)
        if o:
            c['seen'] += [cheaper.key(z['apply']) for z in (o, o['other']) if z]
            for g in o['gives']: g['less'] = f"{_rs(abs(g['saves']))} {'less' if g['saves'] > 0 else 'more'}" if g['saves'] else f"about {_rs(g['guess'])} less in our estimate" if g['guess'] > 0 else 'same price'
            state['gap'] = _gap(t, missed); state['offers'] = [o] + [o['other']] * bool(o['other']); state['waiting'], state['q'] = 'cheaper', 'Shall I take this plan?'
            start_ = f"There is a way for {_rs(t['budget'])}" if o['level'] == 0 else f"Travel and room fit {_rs(t['budget'])}, and food and rides come on top, about {_rs(o['plan'])}" if o['level'] == 1 else f"The closest I get to {_rs(t['budget'])} is {_rs(o['total'])}"
            words = f"{start_}. What changes: " + '; '.join(f"{g['what']}{' (' + g['more'] + ')' if g['more'] else ''}, {g['less']}" for g in o['gives']) + f". Total {_rs(o['total'])}, now {_rs(now['total']['likely'])}."
            if o['other']: words += f" Or {o['other']['say'].lower()}: {_rs(o['other']['total'])}" + (f", {_rs(o['other']['over'])} over your budget." if o['other']['over'] else '.')
            if any(g['part'] == 'way' for g in o['gives']): words += ' Train and bus fares are without a date, I do not check free seats.'
            words += (' ' + state['gap'] if state['gap'] else '') + ' Shall I take it? Or tell me what must stay, for example "my dates are fixed".'
            return dict(text=words, question='cheaper', bill=now, changed=[], calls=len([x for x in S.CALLS[before:] if x['why'] != 'switched off']), pair=[])
        if keep:  # what must stay leaves no room: say so, and what would open the way again
            names = {'dates': 'your dates', 'nights': 'the nights', 'way': 'the plane', 'room': 'the hotel'}
            state['waiting'], state['q'], state['gap'] = 'cheaper', 'What could change?', ''
            return dict(text=f"With {_and([names[k] for k in keep])} kept, {_rs(now['total']['likely'])} is the lowest I find. What could change?", question='cheaper', bill=now, changed=[], calls=len([x for x in S.CALLS[before:] if x['why'] != 'switched off']), pair=[])
    while not found and c['step'] <= len(cheaper.REACH) and not c.get('all'):  # one round more at the widest reach: a round shows one way of each kind, so others can be left
        reach = cheaper.REACH[min(c['step'], len(cheaper.REACH) - 1)]
        found = cheaper.look(make, t, now, state['today'], c['seen'], c['step'], missed, keep + ('gentle',) * gentle, must); c['step'] = min(c['step'] + 1, len(cheaper.REACH) - 1 if found else len(cheaper.REACH) + 1)
    if not found: c['all'] = True
    state['gap'] = _gap(t, missed)
    if now['missing']: words = 'A price is missing in this bill, so I cannot say what would be cheaper.'
    elif found:
        c['seen'] += [cheaper.key(o['apply']) for o in found]
        words = head + 'Cheaper ways, each with its own full bill:\n' + '\n'.join(f"{i}. {o['label'][0].upper() + o['label'][1:]}: {_rs(o['total'])}, {_rs(o['saves'])} less" + (f" ({o['brief']})" if o['brief'] else '') + '.' for i, o in enumerate(found, 1)) + ('\nTrain and bus fares are without a date, I do not check free seats' + (', and a long night on the way can take one night of your stay.' if any(re.search(r'about (?:[89]|\d\d) hours', o['brief']) for o in found) else '.') if any('by' in o['apply'] for o in found) else '')
        if not now['trip'].get('road') and not any('go' in o['apply'] and (o['apply']['back'] - o['apply']['go']).days == now['trip']['nights'] for o in found): words += f'\nOther days, up to {reach} earlier or later: none saves more.'
        if short and all(o['total'] > t['budget'] for o in found): words += f"\nNone of these fits {_rs(t['budget'])}."
        if state['gap']: words += '\n' + state['gap']
        words += '\nWhich one? Or ask again, and I look further.'
        state['offers'] = found
    else:  # everything on our pages is used up: a real search, one month more each time
        c['months'] += 1
        k, b = cheaper.month(make, t, now, c['months'])
        when = f"{k['go']:%-d %B} to {k['back']:%-d %B %Y}"
        head = f"Nothing cheaper is left within {cheaper.REACH[-1]} days on the pages I have, so I searched {when}. "
        if b is None or b['missing'] or cheaper.room(b)['label'] != 'calculated':  # without a dated room the total would look too low
            a, z = b and cheaper.flights(b), cheaper.flights(now)
            words = head + 'I found no full price for these days' + (f": the flights are {_rs(a)}" + (f", against {_rs(z)} now" if z else '') + ', but no room has a price near these nights.' if a else '.')
        elif b['total']['likely'] >= now['total']['likely'] or cheaper.whole(b) >= cheaper.whole(now): words = head + f"It would be {_rs(b['total']['likely'])}, so your trip now is the better price."
        else:
            words = head + f"It would be {_rs(b['total']['likely'])}, {_rs(now['total']['likely'] - b['total']['likely'])} less. Shall I take it?"
            state['offers'] = [dict(label=when, say=f"Take {when.rsplit(' ', 1)[0]}", total=b['total']['likely'], saves=now['total']['likely'] - b['total']['likely'], note='', brief='', apply=k)]
        words += (' ' + state['gap'].replace(', so they are not in this list', '').replace(', so it is not in this list', '') if state['gap'] else '') + ' Ask again, and I look one month further. Or name another place.'
    if state['offers']: state['waiting'], state['q'] = 'cheaper', 'Which of the cheaper ways?'
    elif state['waiting'] == 'cheaper': state['waiting'] = None
    return dict(text=words, question=state['waiting'], bill=now, changed=[], calls=len([x for x in S.CALLS[before:] if x['why'] != 'switched off']), pair=[])


def _which(x, offers):
    """The option the person means: its words, its number, "the train", "all of it". None when it is something else."""
    x = re.sub(r'\s+', ' ', x)
    for o in offers:
        if x.strip(' .!') in (o['say'].lower(), o['label'].lower()): return o
    n = re.fullmatch(r"\W*(?:(?:i |we )?(?:take|want|prefer|choose) |option |number |yes,? )?(?:the )?(1|2|3|4|first|second|third|fourth)(?: (?:one|option))?(?: please)?\W*", x)
    if n: i = dict(first=1, second=2, third=3, fourth=4).get(n[1]) or int(n[1]); return offers[i - 1] if i <= len(offers) else None
    if (len(offers) == 1 or offers and offers[0].get('gives')) and re.fullmatch(r'\W*(?:yes|yeah|yep|ok|okay|sure|take it|do it)(?: please| take it)?\W*', x): return offers[0]
    if re.fullmatch(r"\W*(?:take )?(?:the )?(?:cheapest|all|everything|both|together|all together|all of (?:it|them))(?: one| option)?\W*", x): return min(offers, key=lambda o: o['total'])
    m = re.fullmatch(r"\W*(?:(?:ok|okay|yes|then|i|we|take|go|with|by|want|prefer|the|a) )*(sleeper|train|bus|dates?|days?|room|hotel|night less|fewer nights?)(?: (?:option|one|please|train))?\W*", x)
    if not m: return None
    has = dict(sleeper=lambda k: k.get('by') == 'sleeper', train=lambda k: k.get('by') == 'train', bus=lambda k: k.get('by') == 'bus', room=lambda k: 'style' in k, hotel=lambda k: 'style' in k).get(m[1], lambda k: 'go' in k)
    hit = [o for o in offers if has(o['apply'])]
    return min(hit, key=lambda o: len(o['apply'])) if hit else None


def _take(state, o):
    """Make the trip of this option, with a fresh look at its days, and say what it really costs."""
    old, before, k = state['bill'], len(S.CALLS), o['apply']
    t = {**state['trip'], **k, 'hotel': o.get('hotel')}  # the hotel that was offered, with its price, also after a fresh look at the flights
    if 'style' in k: t['aim'] = None
    new = _maker(state, t)(t['style'])
    if new['missing'] or cheaper.whole(new) >= cheaper.whole(old): new = _maker(state, t)(t['style'], known=True)  # the fresh pages lack a price we have read already
    state['trip'], state['bill'], state['waiting'], state['offers'], state['pair'], state['looked'] = t, new, None, [], [], False
    state['told'] = state['told'] | ({'dates'} if 'go' in k else set())
    was, total = {l['id']: l['likely'] for l in old['lines']}, new['total']['likely']
    d = old['total']['likely'] - total
    car = bool(old['trip'].get('road') and new['trip'].get('ground'))
    words = f"{o['label'][0].upper() + o['label'][1:]} it is. New total: about {_rs(total)}" + (f". With our estimates, the trip is {_rs(cheaper.saving(old, new))} less than by car" if car else f", {_rs(abs(d))} {'less' if d >= 0 else 'more'}") + f". {_plan(new)}"
    if abs(total - o['total']) > 100: words += f" I looked at these days again: that is {_rs(abs(total - o['total']))} {'more' if total > o['total'] else 'less'} than I offered."
    if o['note']: words += f" Remember: {o['note']}."
    if new['budget'] and new['budget']['fits'] is not None: words += f" {_rs(abs(new['budget']['left']))} {'of your budget is left' if new['budget']['fits'] else 'over your budget'}, our estimate counted."
    changed = [dict(id=l['id'], name=l['name'], before=was.get(l['id']), now=l['likely']) for l in new['lines'] if was.get(l['id']) != l['likely']]
    return dict(text=words + ' Still too much? Say "cheaper", and I look further.', question=None, bill=new, changed=changed, calls=len([x for x in S.CALLS[before:] if x['why'] != 'switched off']), pair=[])


def _maker(state, t):
    return lambda style, **k: B.make(t['from'], t['to'], k.pop('go', t['go']), k.pop('back', t['back']), t['people'], t['budget'], state['choice'], style, t['elder'], t['near'], **{'wish': t['wish'], 'by': t['by'], 'hotel': t['hotel'], **k})


def _guess(state): return [k for k in ("dates", "people") if k not in state["told"]]


def _ask(state, words):
    """Say something about a place, and change nothing."""
    return dict(text=words + (' ' + state['q'] if state['waiting'] and not state.get('open') else ''), question=state['waiting'], bill=state['bill'], changed=[], calls=0)


def _say(state, text, choice=None, given=None):
    """choice: what the person ticked on the page since the last message. given: places already found, {'to': 'Dubai'}."""
    x = re.sub(r'\s+', ' ', text.lower().replace('’', "'")).strip()
    if state['waiting'] in bare_.HINT and not state['bill'] and not given and not state.get('open'):
        x, left = bare_.write(state['waiting'], x, state['today'], S.rate)
        if state['waiting'] == 'dates' and not left and x != 'not sure' and not read_dates(x, state['trip'], state['today']) and not read_event(x, state['today']) and (days := bare_.near_day(x, state['today'])):
            x = f'{bare_.written(days[0])} to {bare_.written(days[1])}'; state['note'] = f"I take {days[0]:%-d %B} to {days[1]:%-d %B}, the free days around it."
        if left: return dict(_ask(state, ''), text=left[0], month=left[1])
    x = ask.words(x)
    if re.search(r"\b(?:my|our|with|and) (?:old |elderly )?(?:mother|father|mom|mum|mummy|dad|papa|parents|grand\w+|nani|dadi)\b", x): state['old'] = True
    if not given and (hit := read_event(x, state['today'])):
        what, on, words = hit; t_ = state['trip']; state['must'] = (what, on)
        if state['bill'] and t_['go'] < on <= t_['back']:
            if state.get('cheap'): state['cheap'].pop('closest', None)
            state['note'] = f"The {what} on {on:%-d %B} is within your trip, so I keep you there on that day."
            return _cheaper(state, _maker(state, t_), True) if t_['budget'] and state['bill']['total']['likely'] > t_['budget'] else _ask(state, '')
        a, b = on - D.timedelta(1), max(on + D.timedelta(1), on - D.timedelta(1) + (t_['back'] - t_['go'])) if state['bill'] else on + D.timedelta(1)
        state['note'] = f"For the {what} on {on:%-d %B} you arrive the day before."
        x = x.replace(words, f'{a.day} {M[a.month - 1]} {a.year} to {b.day} {M[b.month - 1]} {b.year}')
    x = re.sub(rf"\b(?:{'|'.join(SHORT)})\b", lambda m: SHORT[m[0]], x)
    x = re.sub(r'\b(to|from|in|visit) la(?=\W*$|[,.!?]| (?:for|from|in|on|with|next|to)\b| \d)', r'\1 los angeles', x)  # not La Paz
    x = re.sub(r'\b(?:maybe|may be|perhaps|probably|i think|i guess)\b', ' ', x)  # "maybe 1 lakh" is not the 1st of May
    x, note = corrected(x), []
    for who in JOINING.finditer(x): note.append(f"I price everyone from the same city, so the way from {who[2].title()} is not in it.")
    x = JOINING.sub(r'\1', x)
    wish, x = read_wish(x)
    if wish and not re.sub(FILLER, '', x).strip(' .,!?'): x = ''  # nothing else was said
    open_place, state['open'] = state.get('open'), None
    if open_place and not given:  # the answer to "which one?" or "which city?": then the first message is read again, with this place
        role, first, options = open_place
        if isinstance(options, dict):  # a building with the name of a city
            cities = options['cities']; n = re.fullmatch(r'\W*(?:the )?(1|2|first|second)(?: one)?\W*', x)
            named = [c for c in cities if re.search(rf'\b{c}\b', x, re.I) or c in CITY and CITY[c].search(x)] or [c for c in read_places(x) if c][:1]  # or another city: "no, Goa"
            one = cities[n[1] in ('2', 'second')] if n and len(cities) > 1 else named[0] if len(named) == 1 else cities[0] if len(cities) == 1 and re.match(r'\W*(?:yes|yeah|yep|ok|okay|sure|right|1)\b', x) else None
            if one: return _say(state, first.replace(options['words'], one.lower()), choice)
            got = None
        elif isinstance(options, str):
            name = bare(x)
            got, words, more = find(name, x, None if options == '?' else options) if name else (None, '', [])
            if words and isinstance(more, list) and more: state['open'] = (role, first, more); return _ask(state, words)
        else:
            one = pick(x, options); got = places.learn(one) if one else None
            if one and not got: return _ask(state, f"I found {one['label']}, but no airport with regular flights near it.")
        if got: return _say(state, first, choice, {role: got})
    what = None if given else building(x, state['trip'], state['bill'])
    if what:
        words, cities, said = what
        if not said: return _say(state, x.replace(words, cities[0].lower()), choice)
        state['open'] = ('to', x, dict(words=words, cities=cities))
        return _ask(state, said + (' I kept the trip as it was.' if state['bill'] else ''))
    if choice:
        state['choice'].update({k: bool(v) for k, v in choice.items() if k in OPTIONAL})
    if not state['bill'] and not given and not state['waiting']: x = asides(x, state['trip'])
    if state['bill']:
        if not given:
            said, x = x, asides(x, state['trip'])
            if said != x and not x.strip(' .,!?'): return _ask(state, ("All right, not that one. " if re.search(r'\b(?:not|but|except|no more)\b', said) else '') + f"I keep {state['trip']['to']}. For another city, say for example: change to Jaipur.")
        new_place = another(x, state['trip'], state['bill']) if not given else None
        if new_place and not new_place[0]:
            state['open'] = ('to', text, new_place[2]) if new_place[2] else None
            return _ask(state, new_place[1] + ' I kept the trip as it was.')
        if new_place: given, x = {'from' if new_place[0] == state['trip']['from'] and 'from' not in state['told'] else 'to': new_place[0]}, new_place[1]  # "Delhi" after "Goa": yes, that start
        B.add_up(state['bill'], state['choice'])
        if not given and state['waiting'] == 'cheaper':
            o = _which(x, state['offers'])
            if o: return _take(state, o)
            if re.fullmatch(LAST_WAY, x):
                state['waiting'], state['offers'] = None, []
                return dict(text='Fine, the trip stays as it is.', question=None, bill=state['bill'], changed=[], calls=0)
            if len(state['offers']) > 1 and re.fullmatch(r'\W*(?:yes|yeah|yep|ok|okay|sure|fine|do it|take it)(?: please)?\W*', x):
                return dict(text=f"Which one, 1 to {len(state['offers'])}?", question='cheaper', bill=state['bill'], changed=[], calls=0)
        raw = text.lower()
        held = read_keep(x) if not given and state['bill']['budget'] and cheaper.whole(state['bill']) > state['bill']['budget']['amount'] else {}
        if held:
            state['keep'] = (set(state.get('keep') or ()) | {k for k, v in held.items() if v}) - {k for k, v in held.items() if not v}
            return _cheaper(state, _maker(state, state['trip']), True)
        if not given and re.fullmatch(FIND, x):  # the plan nearest to the budget, also when it was shown before
            if state.get('cheap'): state['cheap'].pop('closest', None)
            return _cheaper(state, _maker(state, state['trip']), True)
        if not given and (CHEAPER.fullmatch(x) or CHEAPER.fullmatch(raw) or re.fullmatch(SASTA, raw)) and not (state['waiting'] in ('hotel', 'aim') and re.fullmatch(r'\W*(?:the )?(?:cheaper|lower)(?: one| option)?(?: please)?\W*', x)): return _cheaper(state, _maker(state, state['trip']))
        if state['waiting'] == 'cheaper': state['waiting'], state['offers'] = None, []  # something else was said
        back = dict(question=state['waiting'], bill=state['bill'], calls=0)
        again = ' ' + state['q'] if state['waiting'] else ''
        closer = re.search(r'\b(cheaper|closer|nearer) hotels?\b', x) if state['waiting'] != 'hotel' else None
        order = read_sort(x) or closer and ('price' if closer[1] == 'cheaper' else 'distance')
        if order:
            found = sorted(state['bill']['hotels']['all'], key=H.SORT[order])[:3]
            text = f"Hotels by {order}: " + '; '.join(f"{h['name']}, {_rs(h['rs'])} a night, {_far(h, state['bill']['hotels']['sight'])}" + (f", {h['rating']:g} out of 10" if h['rating'] else '') for h in found) + '. The room line on the bill has all of them.' if found else 'I could not read single hotels for this trip.'
            return dict(back, text=text + again, changed=[], sort=order)
        why = None if read_dates(x, state['trip'], state['today']) or read_people(x, None) is not None or read_budget(x, None) else explain(state['bill'], x) or ask.answer(state['bill'], x, _rs, state['waiting'])
        if why: return dict(back, text=why + again, changed=[], pair=[h['name'] for h in state['pair']])
        if state['waiting'] == 'hotel' and len(state['pair']) > 1 and re.fullmatch(r'\W*(?:yes|yeah|ok|okay|sure|fine|take it)\W*', x):
            return dict(back, text='Which one, the first or the second?', changed=[], pair=[h['name'] for h in state['pair']])
        if state['waiting'] == 'hotel' and len(state['pair']) == 1 and re.fullmatch(r'\W*(?:the )?(?:second|other|2)(?: one| hotel)?\W*', x):
            return dict(back, text='I have only this one hotel to show. Shall I take it?', changed=[], pair=[h['name'] for h in state['pair']])
        if state['waiting'] == 'budget' and re.fullmatch(r'\W*(?:yes|yeah|yep|sure|ok|okay|i do|yes i do)\W*', x):
            return dict(back, text='How much for the whole trip? For example 80000.', changed=[])
        want = None if state['trip']['hotel'] and re.search(CANCEL, x) or read_aim(x, state['waiting']) or read_hotel(x, state['bill'], state['pair'], state['waiting']) or read_style(x) or read_elder(x) is not None or read_near(x) is not None else read_choice(x)
        if isinstance(want, str):
            return dict(back, text=f"{_names(state['bill'], [want])} is part of every trip here. You can take out activities, insurance and seats." + again, changed=[])
        if want:
            state['choice'].update(want); B.add_up(state['bill'], state['choice'])
            if not _names(state['bill'], want): return dict(back, text='This trip is by road, so there are no seats to choose.' + again, changed=[])
            return dict(back, text=f"{_names(state['bill'], want)}: {'counted' if list(want.values())[0] else 'taken out'}. {_plan(state['bill'])}" + again, changed=[dict(id=k) for k in want])
        if state['waiting'] not in ('aim', 'hotel') and read_near(x) is None and read_style(x) is None and re.search(r'\b(?:expensive|costly|so much|so high|cheaper|biggest|most money|too much|too high)\b', x):
            top = sorted((l for l in state['bill']['lines'] if l['included'] and l['likely']), key=lambda l: -l['likely'])[:3]
            return dict(back, text='The largest lines are ' + ', '.join(f"{l['name']} {_rs(l['likely'])}" for l in top) + '. Say "make it cheaper", and I look for other days, a train, a bus or another room.' + again, changed=[])
    t, waiting = dict(state['trip']), state['waiting']
    if waiting == 'wish' and re.match(r'\W*(?:near|close to|next to|by) ', x): x = 'hotel ' + x
    near = read_near(x)
    hotel = None if near else read_hotel(x, state['bill'], state['pair'], waiting)  # "hotel near Baga" names a place, it does not choose the closer of two
    if hotel: near = None
    if state['area'] and near is None and not (read_style(x) or read_elder(x) is not None or read_people(x, waiting) or re.search(r'\b(?:night|week|trip|class|budget)', x)) and re.fullmatch(r"\W*(?:near |in |at )?[a-z]+(?: [a-z]+)?\W*", x) and not re.search(r'\b(?:no|not|skip|any|yes|ok)\b', x):
        near = re.sub(r'^\W*(?:near |in |at )?|\W+$', '', x).title()  # the answer to "Near which place?"
    state['area'] = near == ''
    frm, to = (None, None) if hotel else read_places(x if near is None else re.sub(rf'\b{re.escape(near.lower())}\b', ' ', x) if near else x)  # an area for the hotel is not a new destination
    given = dict(given or {})
    if not hotel and near is None:
        for city, r in CITY.items() if ABROAD.search(x) else ():  # "Hyderabad, Pakistan": a country that is named wins over our own list
            m = city in places.FIXED and re.search(rf"(from )?(?:{r.pattern}),? (?:in )?({ABROAD.pattern})\b", x, re.I)
            role = m and ('from' if m[1] or re.match(r'\s+to\s', x[m.end():]) else 'to')
            if not m or role in given: continue
            got = find(city, f'{city.lower()}, {m[2]}')[0]
            if got: given[role] = got; x = x[:m.start()] + ' ' + x[m.end():]; frm, to = read_places(x)
        two = re.match(rf"\W*({_KNOWN}) {_NAME}(?=\W*$|\W+\d|\s+(?:for|in|from|with|next)\b)", x)  # "Mumbai Dubai"
        if two and two[2].split()[0] not in COMMON - BEFORE and bare(two[2]) and 'to' not in given and not any(r.search(two[2]) for n, r in CITY.items() if n in places.FIXED):
            start_, there = read_places(two[1])[1], find(bare(two[2]), sure=False)[0]
            if there and start_ and places.WHERE.get(there) and world.km(places.WHERE[there], places.SPOT[places.codes(places.gateway(start_))[0]]) > 150: given.update({'to': there, 'from': start_})
        seen = list(strangers(x))
        pair = BOTH.search(x)
        if pair and not frm and not to and all(bare(w) for w in pair.groups()): seen += [(r, bare(w).title()) for r, w in zip(('from', 'to'), pair.groups())]  # "Dubai to Bangkok": neither is on our list
        if not seen and not frm and not to and not state['bill'] and bare(x): seen = [('to?', bare(x).title())]
        for role, name in seen:
            sure, role = role != 'to?' or waiting == 'to' and bare(x) == name.lower() or (None if not state['bill'] and bare(x) == name.lower() and len(name) > 5 else False), role.strip('?')  # None: only a name was typed, so a near spelling is offered
            if role in given or state['bill'] and sights.where(name, state['trip']['to']): continue
            got, words, more = find(name, x, sure=sure)
            if got: given[role] = got; continue
            if not words: continue
            state['open'] = (role, text, more) if more else None
            return _ask(state, words + (' I kept the trip as it was.' if state['bill'] else ''))
    if given.get('to') and to and not frm and re.search(rf"(?:{CITY[to].pattern if to in CITY else to.lower()})\s*(?:to|se|-|–|→)\s|\b(?:live|based|staying|am) in ", x): frm = to  # "Delhi to Dubai"
    if given: frm, to = given.get('from', frm), given.get('to', None if 'to' in given else to)
    if waiting == 'from' and to and not frm: frm, to = to, None  # the answer to "Which city do you start from?"
    if frm and frm == to: return _ask(state, f'The start and the destination are both {to}. Where do you start?')
    more = elsewhere(x, frm, to, t['from'], t['to']) if to and not hotel and near is None else []
    if more:
        one = f"I plan one place at a time, so {' and '.join(more)} {'is' if len(more) == 1 else 'are'} not in this. To see {'it' if len(more) == 1 else 'one of them'}, say: change to {more[0]}."
        if state['bill'] and to == t['to'] and not frm and not re.search(r'\d', x): return _ask(state, one)
        note.append(one)
    elif to and state['bill'] and to != t['to'] and re.search(r"\b(?:add|also|after|both)\b", text.lower()): note.append(f"I plan one place at a time, so {t['to']} is not in this.")
    if frm: t['from'] = frm
    if to: t['to'] = to
    dates, people, budget = (None, None, None) if hotel else (read_dates(x, t, state['today']), read_people(x, waiting, t['people']), read_budget(x, waiting))
    if not state['bill'] and not hotel and budget is None and not ask.seen(x) and not ask.nightly(x) and (m := re.search(r'(?<![\d/.-])(\d{2,3},?\d{3}|\d{1,2},\d\d,\d{3})(?![\d/-]|,\d)(?!\s*(?:km|people|nights?|days?|(?:st|nd|rd|th)\b))', x)): budget = read_budget(m[1], 'budget')  # "2 people 90000"
    if not state['bill'] and ask.nightly(x): note.append('I cannot set a limit for one night in a hotel.')
    if not state['bill'] and ask.seen(x): note.append('I did not take the price that you saw as your budget.')
    if waiting == 'budget' and people is None and 'people' not in state['told'] and re.fullmatch(r'\W*(?:[1-9]|1[0-2])\W*', x): people = int(re.search(r'\d+', x)[0])  # no budget is 2 rupees
    if waiting == 'people' and people is None and re.fullmatch(r'\W*(?:just |only )?(?:me|myself|i am alone)\W*', x): people = 1
    if re.search(r'\b(?:family|parents|kids|children)\b', x): state['who'] = 'family'
    party = not hotel and read_party(re.sub(r'\bw/?(?=\s)', 'with', re.sub(r'\s(?:n|&)\s', ' and ', x)), t['people'])[1]
    grew = party and state['bill'] and 'people' not in state['told'] and re.search(rf"{JOINS}|{STAYS}|^\W*(?:and|plus|also|add|bring|include|remove|without|drop)\b", x) and not re.search(r'\b(?:me|i)\b', x)
    old_one_stays = party and state['trip']['elder'] and read_elder(x) is False and not re.search(rf'\bwe are\b|\b{NUM}\s+(?:people|persons?|adults?|of us)\b', x)
    if grew or old_one_stays: people = None  # one more than a number that we only assumed is not a number, and nobody said that the elder was counted
    if (waiting == 'people' and people is None and re.search(r'\b(?:family|friends|group|parents|kids|children)\b', x) or state['bill'] and party and people is None and not old_one_stays) and not (dates or budget or to):
        if read_elder(x) is not None: t['elder'] = read_elder(x)
        state['trip'], state['waiting'], waiting = {**state['trip'], 'elder': t['elder']}, 'people', 'people'
        state['q'] = 'How many of you in all?'
        return dict(text='Nice. ' + state['q'], question=waiting, bill=state['bill'], changed=[], calls=0)
    if dates: t['go'], t['back'] = dates
    if people is not None: t['people'] = people
    aim = None if hotel else read_aim(x, waiting)
    style = None if aim == 'both' or hotel else aim or read_style(x)
    if waiting == 'aim' and not style and (m := re.fullmatch(r'\W*(?:i (?:want|take|like) |take )?(?:the )?(first|second|third|fourth)(?: one)?\W*', x)): style = dict(zip(('first', 'second', 'third', 'fourth'), CALLED))[m[1]]
    if wish and wish.get('value') and (t['style'] != 'usual' or waiting == 'aim') and not style: style = 'usual'
    if style and style not in B.STYLES: style = 'comfort'
    if style: t['style'], t['aim'] = style, None
    if wish: t['wish'] = merge_wish(t['wish'], wish) if wish.get('clear') or wish['out'] or wish['back'] or wish.get('direct') or wish.get('fine') else t['wish']
    if aim == 'both': t['aim'] = 'both'
    if style == 'business' and people is None and 'people' not in state['told']: t['people'] = 1  # most business travellers go alone; it is said as an assumption
    elder, said = read_elder(x), note
    if waiting == 'elder' and elder is None: elder = True if re.match(r'\W*(?:yes|yeah|yep|one|two|my)\b', x) else False if re.match(r'\W*(?:no|none|nope)\b', x) else None
    if elder is None and t['elder'] and people is not None and people < state['trip']['people'] and re.search(r'\b(?:mother|father|mom|mum|dad|parents)\b', x): elder = False  # "remove my mother": her taxis and seats go too
    fewer = elder is False and t['elder'] and people is None  # the elder stays at home, so the number changes too
    if elder is not None: t['elder'] = elder
    if to and to != state['trip']['to']: t['near'] = None
    if to and waiting == 'budget' and budget is None: state['asked'] = [q for q in state['asked'] if q != 'budget']  # another place is no answer, so the budget is asked again
    other = bool(re.search(CANCEL, x)) and not hotel
    keep = t['hotel'] if dates and not (to or near or style or other or hotel) else None  # other nights: the same hotel, when it has a price for them
    if keep: t['hotel'] = None
    if t['hotel'] and (to or dates or near or style or other) and not hotel: t['hotel'] = None; said.append('The hotel you chose no longer counts, so the room is chosen again.')
    if other: state['asked'] = [q for q in state['asked'] if q != 'hotel']
    if hotel: t['hotel'] = hotel
    if to or dates or near: state['looked'], state['asked'] = False, [q for q in state['asked'] if q != 'hotel']
    if near == '': said.append('Near which place? Give me the name of the area.')
    elif near and t['to']:
        if _area(near, t['to']): t['near'] = near
        else: said.append(f"I could not find {near} close to {t['to']}, so the room stays where it was.")
    if re.search(r'\b(?:any|normal|usual) (?:area|location)\b', x): t['near'], near = None, ''
    fly = re.search(r'\b(?:business|first|premium) class\b', x)
    if fly: said.append(f'I noted {fly[0]}, but I find no dated prices for it, so the flights here are economy. Expect to pay much more.')
    if fly and not (dates or people or budget or to or style or elder is not None or near):
        return dict(text=said[-1] + (' ' + state['q'] if waiting else ''), question=waiting, bill=state['bill'], changed=[], calls=0)
    each = bool(budget and re.search(r'\b(?:per person|per head|each|a head|a person|pp)\b', x))
    if waiting in ('people', 'aim', 'dates', 'wish') and budget is None and people is None and re.fullmatch(r'\W*(?:for )?\d[\d,]{3,}\W*', x): budget = read_budget(x.replace('for ', ''), 'budget')
    if budget is not None: t['each'], t['budget'] = (budget if each else None), budget or None
    if t['each']: t['budget'] = t['each'] * t['people']  # a budget per person grows with the people
    ask_again = ' ' + state['q'] if waiting else ''
    by = 'road' if re.search(r"\bby (?:car|road|cab|taxi)\b|\b(?:we|i|to|can|will|want to|would) drive\b|\bdriving there\b|\bown car\b|\btake (?:a|the|our|my) (?:car|cab|taxi)\b", x) else 'plane' if re.search(r"\bby (?:plane|flight|air)\b|\b(?:rather|prefer to|want to|can we|let'?s) fly\b(?! to| from)|\btake (?:a|the) flight\b", x) else None
    if by and re.search(r"\b(?:not|no|don't|without)\b[^.]{0,12}\b(?:car|road|cab|taxi|drive|plane|flight|air|fly)\b", x): by = {'road': 'plane', 'plane': 'road'}[by]
    if frm or to: t['by'] = None
    rail = re.search(r"\b(?:by|take|with|use|go on|catch|via|on) (?:an? |the )?(?:ac |sleeper |night |overnight |[123]a )?(train|rail|bus)\b|^\W*(?:the |an? )?(?:ac |sleeper |[123]a )?(?P<w>train|bus)\W*$", x)
    if state['bill'] and (state['bill']['trip'].get('ground')) and not by and re.search(r"\b(?:fly|flights?|planes?|air)\b|\b(?:no|not|without|cancel|drop) (?:the |a )?(?:bus|train|rail)\b", x) and not (frm or to or dates or people): by = 'road' if B.by_road(t['from'], t['to']) else 'plane'; rail = None
    if rail and t['to'] and not by and not re.search(r"\b(?:not|no|don't|without)\b[^.]{0,12}\b(?:trains?|bus|rail)\b", x):
        word = rail[1] or rail['w']; by = 'bus' if word == 'bus' else 'sleeper' if 'sleeper' in rail[0] else 'second' if '2a' in rail[0] else 'first' if '1a' in rail[0] else 'train'
        g = B.ground.fare(by, t['from'], t['to'], B.memo)
        if not g and not state['bill']: said.append(f"I found no {word.replace('rail', 'train')} fare from {t['from']} to {t['to']}, so this is another way."); by = None
        elif not g: return _ask(state, f"I found no {word.replace('rail', 'train')} fare from {t['from']} to {t['to']}.")
        if g: t['by'] = by; said.append(f"{g['name']}: {_rs(g['likely'])} a person one way" + (f", about {g['hours']} hours" if g['hours'] else '') + (', the lowest fare' if by == 'bus' else '') + '. The fare is without a date, and free seats are not checked.')
    elif by and t['to']:
        can = B.by_road(t['from'], t['to'], by)
        if by == 'road' and not can: return _ask(state, f"I cannot price {t['from']} to {t['to']} by road: it is too far, or the sea is between.")
        if by == 'plane' and can: return _ask(state, f"{t['from']} and {t['to']} use the same airport, so there is no flight between them.")
        t['by'] = by
    if not by and not rail and re.search(r'\b(?:trains?|bus|buses|own car|drive|driving)\b', x) and not (dates or people or budget or to):
        return dict(text='I price planes, trains and buses. Say "by train" or "by bus", or "make it cheaper" to compare them. Your own car is not checked.' + ask_again, question=waiting, bill=state['bill'], changed=[], calls=0)
    told = {k for k, v in dict(by=by, dates=dates, people=people, budget=budget, elder=elder, aim=aim or style, hotel=hotel, wish=wish and not (wish.get('value') and not (wish['out'] or wish['back'] or wish.get('direct') or wish.get('fine'))) or near or None).items() if v is not None}
    wrong_day = None if hotel or dates else bad_day(x, state['today'])
    if wrong_day:
        if not state['bill']: state['trip'], state['told'] = t, state['told'] | told | ({'from'} if frm else set())  # the place and the people stay said
        return dict(text=f'There is no {wrong_day}. ' + ('I kept the trip as it was.' + ask_again if state['bill'] else QUESTIONS['dates']), question=waiting if state['bill'] else 'dates', bill=state['bill'], changed=[], calls=0)
    skip = waiting and re.fullmatch(r"\W*(?:skip|no(?: wish\w*| thanks?| thank you)?|neither|none|no preference|nothing(?: special| else)?|(?:i )?(?:don't|do not) (?:know|mind|care)|(?:i am |i'm )?not sure|any(?:thing)?|whatever|yes|ok|okay|fine|keep it|what (?:do|would) you (?:suggest|recommend|think)|you (?:choose|decide)|up to you|your choice|default)\W*", x)
    if not (frm or to or told or skip or wish or style or aim or hotel or other or elder is not None or near is not None):
        name = bare(x) if state['bill'] and not given else None  # "Dubai" alone, in the middle of a trip
        got, words, more = find(name, x, sure=False) if name else (None, '', [])
        if got: return _say(state, text, choice, {'to': got})
        if words: state['open'] = ('to', text, more) if more else None; return _ask(state, words)
        unknown = re.search(r"(?:planning|to|visit)\s+([A-Za-z]+)", text) if not state['trip']['to'] else None
        if not state['trip']['to'] and (not unknown or unknown[1].lower() in COMMON): return dict(text=ask.no_place(x) or 'Where do you want to go? Name a city, for example Goa, Dubai or Hanoi.', question='to', bill=None, changed=[], calls=0)
        return dict(text=(f'I do not know "{unknown[1]}" yet. ' if unknown else 'I did not understand that. ') + (bare_.HINT[waiting] if waiting in bare_.HINT and not state['bill'] else HELP + ask_again), question=waiting, bill=state['bill'], changed=[], calls=0)
    if not t['to']:
        state['trip'], state['told'] = t, state['told'] | told
        return dict(text=ask.no_place(x) or 'Where do you want to go?', question='to', bill=None, changed=[], calls=0)
    if not state['bill'] and not frm and 'from' not in state['told'] and t['from'] == t['to']:  # "Delhi" as the destination: our own guess for the start is wrong
        state['trip'], state['told'], state['waiting'], state['q'] = t, state['told'] | told, 'from', 'Which city do you start from?'
        return dict(text=f"{t['to']}, good. {state['q']}", question='from', bill=None, changed=[], calls=0)
    wrong = _problem(t, state['today'])
    if wrong and not state['bill'] and people is not None and not 1 <= people <= 12:  # the place and the dates stay said
        t['people'] = state['trip']['people']; state['trip'], state['told'], state['waiting'], state['q'] = t, state['told'] | (told - {'people'}) | ({'from'} if frm else set()), 'people', 'How many of you shall I price?'
        return dict(text=f"{wrong} {state['q']}", question='people', bill=None, changed=[], calls=0)
    if wrong:
        return dict(text=wrong + ' I kept the trip as it was.' + ask_again, question=waiting, bill=state['bill'], changed=[], calls=0)
    old, before = state['bill'], len(S.CALLS)
    if waiting and (waiting in told or skip): state['told'].add(waiting)
    state['trip'], state['told'] = t, state['told'] | told | ({'from'} if frm else set())
    if state.get('first') and not old:  # the page asks these four before it searches, so one search is enough and no answer has to wait
        left = [k for k in ('from', 'dates', 'people', 'budget') if k not in state['told']]
        if left:
            state['waiting'], state['q'] = left[0], {**QUESTIONS, 'from': 'Which city do you start from?'}[left[0]]
            return dict(text=' '.join(said + [state['q']]), question=left[0], bill=None, changed=[], calls=0)
    again_ = state.pop('forced', False) and old and budget and not style  # the cheapest kind was our choice, because nothing fitted: with a new budget the kind is open again
    if again_: t['style'], state['asked'] = 'usual', []
    make = lambda style, **k: B.make(t['from'], t['to'], t['go'], t['back'], t['people'], t['budget'], state['choice'], style, t['elder'], t['near'], **{'wish': t['wish'], 'by': t['by'], 'hotel': t['hotel'], **k})
    if not old and not {'budget', 'dates'} <= state['told']: state['early'] = f"Cool, {t['to']}. {QUESTIONS['budget']}" if 'budget' not in state['told'] else None  # the page shows this while the search runs
    new = make(t['style'])
    state['early'] = None
    if state.get('first') and (not old or again_) and t['budget'] and t['style'] == 'usual' and not t['aim'] and not new['missing'] and new['total']['likely'] > t['budget']:  # not even the cheapest fits: then no question about the kind of trip
        b = make('saving', same_flights=True)
        if not b['missing'] and b['total']['likely'] > t['budget']: new, t['style'], state['asked'], state['forced'] = b, 'saving', [*QUESTIONS, 'hotel'], True
    if t['style'] in ('comfort', 'saving') and not t['near'] and 'room' in new['missing']:  # a small place: no room of this class, so the usual room and not a hole in the bill
        b = make('usual', hotel=None, same_flights=True)
        if 'room' not in b['missing']:
            low, high = map(int, B.band(t['style'], None, t['to']))
            said.append(f"I found no room from {round(low, -2):,} to {high:,} a night in {places.STAY.get(t['to'], t['to'])}, so this is the best value trip.")
            new, t['style'], t['aim'] = b, 'usual', None; style = None
    if keep:
        t['hotel'] = next((h for h in new['hotels']['all'] if h['name'] == keep['name']), None)
        if t['hotel']:
            new = make(t['style'], same_flights=True)
            said.append(f"You keep {keep['name']}" + ('.' if str(t['go']) <= t['hotel']['day'] < str(t['back']) else f"; its price is from {D.date.fromisoformat(t['hotel']['day']):%-d %B}."))
        else: said.append(f"I found no price for {keep['name']} near these nights, so the room is the one from before again.")
    if t['aim'] == 'both' and t['budget'] and not t['hotel'] and not new['missing']:  # the most comfort that still fits
        for t['style'] in ('comfort', 'usual', 'saving'):
            new = make(t['style'], same_flights=True)
            if new['budget']['fits']: break
    if t['aim'] == 'both' and t['budget'] and t['hotel'] and not hotel and (budget is not None or aim) and not new['missing'] and not new['budget']['fits']:
        for style_ in ('comfort', 'usual', 'saving'):  # the hotel taken earlier is too dear now, so try without it
            b = make(style_, hotel=None, same_flights=True)
            if b['budget']['fits'] and not b['missing']:
                said.append(f"{t['hotel']['name']} does not fit, so I dropped it. The room is the one from before again.")
                new, t['style'], t['hotel'] = b, style_, None; break
    if t['near'] and 'room' in new['missing']:
        said.append(f"I found no room prices near {t['near']}, so the room is priced in {places.STAY.get(t['to'], t['to'])}.")
        t['near'] = None; new = make(t['style'], same_flights=True)
    asked = [c for c in S.CALLS[before:] if c['why'] != 'switched off']
    calls, refused = len(asked), any(not c['ok'] for c in S.CALLS[before:])
    state['bill'] = new
    was = {l['id']: l['likely'] for l in old['lines']} if old else {}
    changed = [dict(id=l['id'], name=l['name'], before=was[l['id']], now=l['likely']) for l in new['lines'] if l['id'] in was and was[l['id']] != l['likely']]
    s, P = new['total'], []
    add = lambda rank, text: P.append((rank, text))  # rank 1 always stays, higher ranks go first when the reply gets long
    without = f" without these, because I found no price: {_names(new, new['missing'])}" if new['missing'] else ''
    gap = f"I found no price yet for {_names(new, new['missing'])}" if new['missing'] else 'I found no price yet'
    when = f"{t['go']:%-d %B} to {t['back']:%-d %B %Y}"
    crowd = f"{t['people']} {'person' if t['people'] == 1 else 'people'}"
    if old:  # repeat what was understood, so that a wrong reading is seen at once
        heard = [w for k, w in (('from', f"from {t['from']}"), ('to', f"to {t['to']}"), ('go', when), ('back', when), ('people', crowd)) if str(t[k]) != str(old['trip'][k])]
        if waiting: heard += [w for v, w in ((dates, when), (people, crowd), (budget, f"{_rs(t['budget'])} for the whole trip" if t['budget'] else 'no budget')) if v is not None]
        if heard: add(1, ('Got it: ' if waiting else 'Now ') + ', '.join(dict.fromkeys(heard)) + '.')
        if budget is False and not waiting: add(1, 'No budget any more.')
        if hotel: add(1, f"{hotel['name']} it is.")
        if t['aim'] == 'both' and (aim or budget is not None or t['style'] != old['trip']['style']):
            add(1, f"The most comfort that fits is {_said(t['style'], t['to'])[4:].split(', the ')[0].rstrip('.').replace(': ', ', ')}." if t['budget'] and new['budget']['fits'] else 'Even a saving trip does not fit that budget.' if t['budget'] and not new['missing'] else 'Comfort within a budget, good.')
        elif t['style'] != old['trip']['style'] or style and waiting: add(1, _said(t['style'], t['to']) if not waiting else f"{CALLED[t['style']].capitalize()} it is." if waiting == 'aim' and t['style'] in CALLED else _said(t['style'], t['to']).split(', the ')[0].rstrip('.') + '.')
        flip = {k: [l['name'] for l in new['lines'] if l['group'] == 'your choice' and l['included'] == k != next((o['included'] for o in old['lines'] if o['id'] == l['id']), k)] for k in (True, False)}
        for k, w in ((True, 'Added'), (False, 'Taken out')):
            if flip[k] and t['style'] != old['trip']['style']: add(4, f"{w}: {', '.join(flip[k])}.")
        if t['elder'] != old['trip']['elder']: add(1, ('With an elder I count a car all the way.' if new['trip']['road'] else 'With an elder I count taxis, a car and chosen seats.') if t['elder'] else 'No elder travels along.')
        if t['near'] != old['trip']['near']: add(1, f"The room is now {'near' if t['near'] else 'in'} {t['near'] or places.STAY.get(t['to'], t['to'])}" + (f", up to {int(B.band(t['style'], t['near'], t['to'])[1]):,} a night." if t['near'] else '.'))
        if new['trip']['rooms'] != old['trip']['rooms']: add(2, f"That needs {new['trip']['rooms']} room{'s' if new['trip']['rooms'] > 1 else ''}.")
    if re.search(rf'\b{KID}\b', x): add(1, 'Children are priced as adults here.')
    if t['each'] and (each or people is not None): add(1, f"{_rs(t['each'])} a person is {_rs(t['budget'])} for all.")
    if not old:
        if {'dates', 'people', 'budget'} <= told: state['asked'] = [*QUESTIONS, 'hotel']  # everything was said, so nothing is asked
        else: add(1, f"Cool, let's plan {t['to']}.")
        guess = [w for k, w in (('dates', 'the dates'), ('people', 'the number of people')) if k not in state['told']]  # who and what the number is for comes before the number
        add(1, (f"{'A first guess' if guess else 'The price'} for {crowd} from {t['from']}, {when}: about {_rs(s['likely'])} for {new['covers']}{without}{'' if guess else ', from pages with these prices'}." if s['likely'] else f"{t['go']:%-d %B} to {t['back']:%-d %B %Y}: {gap}.") + ' ' + _plan(new) + ('' if guess else (' A checked bag can cost extra.' if 'bag' in new['unpriced'] and 'visa' not in new['unpriced'] else '')))
        if t['aim'] == 'both' and t['budget'] and t['style'] != 'comfort' and new['budget']['fits']: add(1, 'A comfort trip does not fit that budget, so this is the best that fits.')
        other_ = (['your city'] if 'from' not in state['told'] else []) + [g.replace('number of ', '') for g in guess]
        if other_: add(1, f"I guessed {_and(other_)}, so tell me what is different.")
    else:
        d = s['likely'] - old['total']['likely']
        sure = {l['id']: _sure(l) for l in old['lines']}
        weak = [l['id'] for l in new['lines'] if _sure(l) < sure.get(l['id'], 0) and l['likely'] is not None]
        again = state['unsure'] and calls and not refused
        if len(S.CALLS) > before: state['unsure'] = refused and bool(weak or new['missing'] or state['unsure'])  # a remembered bill stays as sure as it was
        same = set(new['missing']) == set(old['missing']) and not (weak and refused) and not again  # a missing source is not a cheaper trip
        if again: add(1, 'All services answered again.')
        moved = new['plan']['likely'] != old['plan']['likely']
        if changed or d or not waiting: add(1, (gap if not s['likely'] else f"{'New total' if changed or d else 'The total stays'}: about {_rs(s['likely'])}{without}") + (f", {_rs(abs(d))} {'more' if d > 0 else 'less'}" if d and same and s['likely'] else '') + '.' + (' ' + _plan(new) if moved else ''))
        elif moved: add(1, _plan(new))
        if refused and new['missing'] and not weak: add(1, 'Some services did not answer.')
        if weak and (refused or not hotel): add(1 if refused else 2, ('Fewer services answered, so this is less sure: ' if refused else 'Less sure than before: ') + _names(new, weak) + '.')
        if hotel and next(l for l in new['lines'] if l['id'] == 'room')['nearby']: add(1, f"That price is from {D.date.fromisoformat(hotel['day']):%-d %B}, so your nights can cost more.")
        if changed and not waiting: add(3, f'{len(changed)} of {len(new["lines"])} lines changed, with {calls} new searches.' if calls else f'{len(changed)} of {len(new["lines"])} lines changed' + ('.' if refused else ', and nothing had to be searched again.'))
    if new['budget'] and (changed or budget or not waiting or not old):
        f, left = new['budget']['fits'], new['budget']['left']
        add(1, 'I cannot say if it fits your budget, because a price is missing.' if f is None else f"It {'would fit' if state['unsure'] else 'fits'} your budget, with {_rs(left)} left, our estimate included{', if these prices hold' if state['unsure'] else ''}." if f else f"That is {_rs(s['likely'] - t['budget'])} over your budget of {_rs(t['budget'])}, before food and rides. Say \"find a way\", and I look for one." if s['likely'] > t['budget'] else f"With our estimate, it is {_rs(-left)} over your budget.")
    if old and old['trip'].get('road') and new['trip'].get('ground') and (d := cheaper.saving(old, new)): add(1, f"The car was only our estimate and not in the total. With all estimates the trip is {_rs(abs(d))} {'less' if d > 0 else 'more'} than by car.")
    for w in said: add(1, w)
    if (t['from'], t['to']) != (old and old['trip']['from'], old and old['trip']['to']):
        if new['trip']['road']: add(1, f"{t['to']} is about {new['trip']['road']} km by road from {t['from']}, so I plan a car and no flight." + ('' if t['by'] or set(places.codes(places.gateway(t['from']))) & set(places.codes(places.gateway(t['to']))) else ' Say "by plane" if you want to fly.'))
        for p in (t['from'], t['to']):
            if p in places.LAND and p in places.GATE and not new['trip']['road']: add(1, f"The flights go to {places.GATE[p]}, the nearest big airport, {round(world.km(places.WHERE[p], places.SPOT[places.codes(places.GATE[p])[0]]))} km from {p}." if p == t['to'] else f"The flights start in {places.GATE[p]}, the nearest big airport to {p}.")
            r = next((v for k, v in list(B.MEMO.items()) if k[0] == 'place' and k[1] == p.lower() and v['kind'] == 'place'), None)
            if r and r.get('others'): add(2, f"I took {r['label']}, not {r['others'][0]}.")
        open_ = (['the ferry'] if 'ferry' in new['unpriced'] else []) + (['bags'] if 'bag' in new['unpriced'] and 'visa' in new['unpriced'] else []) + (['travel insurance'] if 'insurance' in new['unpriced'] else []) + (['a visa if you need one'] if 'visa' in new['unpriced'] else [])
        if open_: add(1, f'Not in this number: {_and(open_)}.')
        if new['coin']: add(3, f"You pay in {new['coin'][0]} there: 1 is about {new['coin'][1]:.3g} rupees.")
    f, was_fit = new['fit'], old and old['fit']
    asked_for = t['wish'] and _wish_words(t['wish'])
    if wish and not new['trip']['road'] and not new['trip']['ground']:
        if wish.get('clear'): add(1, 'Any flight is fine again.')
        elif asked_for and (wish['out'] or wish['back']): add(1, f'I look for {asked_for}.')
        if wish.get('fine'): add(1, f"{wish['fine']} is fine again.")
        if wish.get('direct'): add(1, 'All flights in the timetable are without a stop.' if f else 'I found no timetable for this route, so I cannot say which flights have no stop.')
        if wish.get('value') and waiting != 'aim': add(1, 'I weigh the price against the times, so an early or late flight must be clearly cheaper to win.' if f else 'No page gives a price for each single flight here, so I show the cheapest fare of the day next to what is usual.')
    if f and f['unmet'] and asked_for and (wish or not was_fit or f['unmet'] != was_fit['unmet'] or dates):
        for k in f['unmet']: add(1, f"No flight {'there' if k == 'out' else 'back'} fits that on {t['go' if k == 'out' else 'back']:%-d %B}. The closest one is {f[k]['airline']} at {f[k]['leaves']}.")
    if f and ('dates' in state['told'] or wish) and (not state.get('named') or not was_fit or [f[k]['flight'] for k in ('out', 'back')] != [was_fit[k]['flight'] for k in ('out', 'back')]):
        state['named'] = True
        why = {k: [w.removeprefix('but ') for w in f[k]['why'] if k == 'out' or w not in f['out']['why']] for k in ('out', 'back')}  # each reason stands with its own flight
        leg = lambda k: f"{f[k]['leaves']}" + (' there' if k == 'out' else ' back') + (f" ({', '.join(why[k][:2])})" if why[k] else '')
        add(2, f"For {f['who']} I would take the {leg('out')} and the {leg('back')}.")
        for l in new['lines']:  # a cheaper fare of the same day, from a page that does not say which flight it is for
            o, c = (l.get('offers') or [None])[0], l.get('chosen')
            if o and c and o['rs'] <= c['rs'] - 200 and 'verified' in (o.get('quote') or ''):  # this seller names its flights: one without a stop is weighed above already
                if 'nonstop' not in o['quote']: add(2, f"With a change of planes the cheapest that day is {_rs(o['rs'])} a person for the way {'there' if l['id'] == 'flight_out' else 'back'}, {_rs(c['rs'] - o['rs'])} less.")
            elif o and c and o['rs'] <= c['rs'] - 200: add(2, f"{o['seller']} has {_rs(o['rs'])} a person that day for the way {'there' if l['id'] == 'flight_out' else 'back'}, {_rs(c['rs'] - o['rs'])} less, but does not say for which flight. Check it before you book.")
        if m := f['sooner']: add(2, f"Or leave at {m['leaves']} and land at {m['lands']}, {m['hours']} hours earlier, for {_rs(abs(m['extra']))} a person {'more' if m['extra'] >= 0 else 'less'}: say \"morning flight there\"." if m['leaves'] < '12:00' else f"Or leave at {m['leaves']} and land {m['hours']} hours earlier, for {_rs(abs(m['extra']))} a person {'more' if m['extra'] >= 0 else 'less'}: say \"fly there before {int(m['leaves'][:2]) + 1}:00\".")
    if f and asked_for and (wish or dates) and [f[k]['flight'] for k in ('out', 'back')] != state.get('warned') and (free := [k for k in ('out', 'back') if not f[k].get('rs')]): add(1, f"No page gives the price of {'these flights' if len(free) == 2 else 'the flight ' + ('there' if free[0] == 'out' else 'back')}, so the bill has the cheapest fare of the day. It can cost more."); state['warned'] = [f[k]['flight'] for k in ('out', 'back')]
    if not f and not new['trip']['road'] and not new['trip']['ground'] and (style in ('comfort', 'business') or elder or wish and (wish.get('out') or wish.get('back'))):
        add(2, 'I found no timetable for this route, so I cannot say which flight suits you.')
    idea = suggest(new, make) if new['budget'] and t['aim'] != 'both' and (budget or style or people is not None or dates) and not state['unsure'] and not refused else None
    if idea: add(3, idea)
    open_ = [k for k in QUESTIONS if k not in state['told'] and k not in state['asked'] and not (k == 'elder' and state['who'] != 'family') and not (k == 'wish' and new['trip']['road'])]
    state['waiting'], state['pair'] = (open_[0] if open_ else None), []
    rows = choices.choices(make, t['budget']) if open_[:1] == ['aim'] and not new['missing'] and not fewer else None  # nothing is searched for these
    if open_: state['q'] = _kinds(rows, t, new['covers']) if rows else QUESTIONS[open_[0]]
    if fewer: state['waiting'], state['q'] = 'people', 'How many are you now?'
    elif not open_ and 'hotel' not in state['asked'] and not t['hotel'] and not refused and not new['missing']:
        state['asked'].append('hotel')
        q = ask_hotel(state, new, make, old)
        new, calls = state['bill'], len([c for c in S.CALLS[before:] if c['why'] != 'switched off'])
        if new['total']['likely'] != s['likely']: add(1, f"I read more hotel pages. The room is now {next(l for l in new['lines'] if l['id'] == 'room')['name'].rsplit(',', 1)[0]}, and the total is about {_rs(new['total']['likely'])}.")
        if q: state['waiting'], state['q'] = 'hotel', q
        elif waiting: add(1, 'I found no single hotel of this class with a price near your nights, so I keep the room as it is.')
    if state['waiting'] and state['waiting'] != 'hotel': state['asked'].append(state['waiting'])
    if not P: add(1, 'Fine, I keep the room that is in the bill.' if waiting == 'hotel' else 'Fine.')
    most = 3 if state['waiting'] == 'hotel' else 4 if state['waiting'] else 5
    for rank in (4, 3, 2):  # a short reply: at most four things and a question, three before two hotels, five without a question
        while len(P) > most and any(p[0] == rank for p in P): P.remove([p for p in P if p[0] == rank][-1])
    text = ' '.join([w for _, w in P] + ([state['q']] if state['waiting'] else []))
    return dict(text=text, question=state['waiting'], bill=new, changed=changed, calls=calls, pair=[h['name'] for h in state['pair']], choices=rows)


if __name__ == '__main__':
    from .__main__ import show
    st = start(); print('Where do you want to go? (empty line to stop)')
    while (line := input('> ').strip()):
        a = say(st, line)
        if a['bill'] and a['changed'] or (a['bill'] and a['calls']): show(a['bill'])
        print('\n' + a['text'])
