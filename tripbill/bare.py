"""Short answers to our own question, in the way people type them: "blr", "tomorrow", "us two", "2L", "cheap".
Each one is written out as a message that talk.py reads anyway. Used only while that question is open."""
import datetime as D, difflib, re

CITIES = {'dilli': 'delhi', 'ndls': 'delhi', 'del': 'delhi', 'blr': 'bengaluru', 'blore': 'bengaluru', 'bom': 'mumbai', 'hyd': 'hyderabad', 'maa': 'chennai', 'madras': 'chennai', 'ccu': 'kolkata', 'cal': 'kolkata', 'pnq': 'pune', 'poona': 'pune', 'amd': 'ahmedabad', 'chd': 'chandigarh'}
MONTHS = 'january february march april may june july august september october november december'.split()
_M = '|'.join(f'{m}|{m[:3]}' for m in MONTHS)
DAYS = {r'pongal|(?:makar )?sankranti|lohri': (1, 14), r"new year'?s?(?: eve)?": (12, 31), 'republic day': (1, 26), r"valentine'?s?(?: day)?": (2, 14), 'independence day': (8, 15), 'gandhi jayanti': (10, 2), r'christmas|xmas': (12, 25)}
COINS = {'dollar': 'USD', 'usd': 'USD', '$': 'USD', 'euro': 'EUR', 'eur': 'EUR', '€': 'EUR', 'pound': 'GBP', 'gbp': 'GBP', '£': 'GBP', 'dirham': 'AED', 'aed': 'AED'}
HINT = {'to': 'Name a city, for example Goa or Tokyo.', 'from': 'Name the city or the nearest big one, for example Pune.', 'dates': 'Give two days, for example 8 to 12 January.', 'people': 'Give a number, for example 3.', 'budget': 'Give an amount, for example 40000, or say "not sure".'}


def written(d): return f'{d.day} {MONTHS[d.month - 1]} {d.year}'


def around(day):
    """The free days with a holiday in them: Friday to Sunday, or with the days up to the holiday when it is early or late in the week."""
    w = day.weekday()  # Monday is 0
    a, b = {0: (-2, 0), 1: (-3, 0), 2: (0, 4), 3: (0, 3), 4: (0, 2), 5: (-1, 1), 6: (-2, 0)}[w]
    return day + D.timedelta(a), day + D.timedelta(b)


def weekend(x, today):
    """"the weekend of 22nd": Friday to Sunday around that day, never simply the next weekend."""
    def days(m):
        d, k = int(m[1]), next((i for i, n in enumerate(MONTHS, 1) if m[2] and n.startswith(m[2])), 0)
        for i in range(400):
            day = today + D.timedelta(i)
            if day.day == d and k in (0, day.month):
                fri = day + D.timedelta({5: -1, 6: -2}.get(day.weekday(), 4 - day.weekday()))
                return f'{written(max(fri, today))} to {written(fri + D.timedelta(2))}'
        return m[0]
    x = re.sub(rf'\b(?:any ?(?:day|time) )?after (?:the )?(\d\d?)(?:st|nd|rd|th)? (?:of )?({_M})\b', lambda m: f'from {int(m[1]) + 1} {m[2]}' if int(m[1]) < 28 else m[0], x)
    return re.sub(rf"\b(?:the |that |a )?weekend (?:of|on|around|near|from)(?: the)? (\d\d?)(?:st|nd|rd|th)?(?: (?:of )?({_M}))?\b(?! ?(?:to|-|till))", days, x)


FEASTS = {'makar sankranti': (1, 14), 'pongal': (1, 14), 'lohri': (1, 14), 'republic day': (1, 26), 'new year': (12, 31), 'christmas': (12, 25), 'independence day': (8, 15), 'gandhi jayanti': (10, 2), 'valentine': (2, 14)}


def near_day(s, today):
    """The last try for the dates: one day or one holiday somewhere in the words, also with typing mistakes: "14 near weeknds", "this makar sakranti for weeknd".
    The free days around it, or None. The page shows the days it took, and one press changes them."""
    words = re.findall(r'[a-z]+', s)
    runs = [''.join(words[i:i + n]) for n in (1, 2) for i in range(len(words) - n + 1)]
    score, day = max(((difflib.SequenceMatcher(None, r, f.replace(' ', '')).ratio(), v) for r in runs if len(r) > 4 for f, v in FEASTS.items()), default=(0, None))
    found = re.findall(r'(?<![\d:.])(\d\d?)(?:st|nd|rd|th)?\b(?! ?(?:nights?|days?|weeks?|months?|people|am|pm|k\b|:|\.\d))', s)
    if score < .78: day = None
    if not day and len(found) == 1 and 1 <= int(found[0]) <= 31:
        month = next((i for w in words for i, m in enumerate(MONTHS, 1) if w == m[:3] or len(w) > 3 and difflib.SequenceMatcher(None, w, m).ratio() > .8), 0)
        for i in range(1, 400):
            d = today + D.timedelta(i)
            if d.day == int(found[0]) and month in (0, d.month): return tuple(max(v, today) for v in around(d))
    if not day: return None
    d = next(D.date(y, *day) for y in (today.year, today.year + 1) if D.date(y, *day) > today)
    return tuple(max(v, today) for v in around(d))


def write(question, x, today, rate):
    """(the message, None), or (None, (what we ask back, the month)) when an answer leaves a choice open."""
    s = re.sub(r'\s+', ' ', x).strip(' .,!?')
    if question in ('from', 'to'):
        return re.sub(rf"\b(?:{'|'.join(CITIES)})\b", lambda m: CITIES[m[0]], x), None
    if question == 'dates': s = re.sub(rf"^(?:(?:i |we )?(?:really |still )?(?:don't|dont|do not) know(?: yet)?|not sure(?: yet)?|no idea|depends)\W+(?:but )?(?:maybe |perhaps |probably )?(?=.*\b(?:{_M})\b)", '', s)  # "dont know, maybe january"
    if question != 'to' and re.fullmatch(UNSURE, s): return 'not sure', None
    if question == 'people':
        if re.fullmatch(r'(?:just |only )?(?:(?:them|those|these|the) (?:two|2|both)|both(?: of (?:them|us))?)', s): return '2 people', None
        if re.fullmatch(r'(?:(?:me|myself|i|mom|mum|mummy|dad|papa|mother|father|wife|husband|brother|bhai|sister|didi|son|daughter|friend|grandma|grandpa|my|and)[ ,&+]*)+', s) and re.search(r'\b(?:me|myself|i)\b', s): return f"{len(re.findall(r'[a-z]+', re.sub(r'\b(?:my|and)\b', '', s)))} people", None  # "me mom dad"
        return ('2 people' if re.fullmatch(r"(?:just |only )?(?:us|we|the|both|both of|the two of|two of) ?(?:two|2|us|both)(?: of us)?", s) else x), None
    if question == 'budget':
        if re.fullmatch(r"(?:as )?(?:very |really )?(?:cheap|low|little|small|less)(?:est)?(?: as (?:possible|you can|it gets))?|(?:the )?(?:cheapest|lowest|minimum|bare minimum)(?: possible| price)?|tight|(?:not|nothing) (?:too |so |very )?much|(?:very )?little|(?:we |i )?(?:don't|dont|do not) have (?:too |so )?much(?: money)?|low budget", s): return 'no budget, cheapest', None
        if re.fullmatch(r'\d{1,3}', s) and int(s) >= 3: return None, (f'Do you mean {int(s)},000 rupees? Please give the whole amount.', None)
        s = re.sub(r'(?<=\d) ?(?:l|lac|lacs|lkh)\b', ' lakh', s)
        s = re.sub(r'\b(usd|eur|gbp|aed) ?([\d,.]+k?)', r'\2 \1', s.lower())  # "USD 500"
        m = re.fullmatch(r"(?:about |around |under |max |up to )?([$€£])? ?([\d,.]+) ?(k)? ?(dollars?|usd|euros?|eur|pounds?|gbp|dirhams?|aed)?", s)
        if m and (m[1] or m[4]):
            r = rate(COINS[m[1] or m[4].rstrip('s')])
            if not r: return None, ('I could not look up the exchange rate right now. Please give the budget in rupees.', None)
            return f"{round(float(m[2].replace(',', '')) * (1000 if m[3] else 1) * r)}", None
        one = re.findall(r'\d[\d,]*(?:\.\d+)? ?(?:k|lakh)?\b', s)
        if len(one) == 1 and one[0] != s and re.search(r'[a-z]{2}', s) and not re.search(r'per|each|person|head|every|₹|rs|inr|lakh', s) and (one[0].endswith('k') or float(re.sub(r'[^\d.]', '', one[0]) or 0) >= 1000): return 'budget ' + one[0], None  # "dad says 60000"
        return s, None
    if question != 'dates': return x, None
    late = re.match(r'(next|this|coming) month,? ', s); s = s[late.end():] if late else s
    if m := re.fullmatch(r'(?:from )?(\d\d?) ?(?:-|to|till|until|–|se) ?(\d\d?)', s):  # "4-8": the next such days
        a, b = int(m[1]), int(m[2])
        if 1 <= a < b <= 28: k = today.month % 12 + 1 if a <= today.day or late and late[1] == 'next' else today.month; return f'{a} to {b} {MONTHS[k - 1]}', None
    if re.fullmatch(r"(?:i am |i'm |we are )?(?:flexible|open|any ?time|whenever)(?: with (?:the )?dates)?", s): return 'not sure', None
    for name, (m, d) in DAYS.items():
        if re.fullmatch(rf"(?:on |for |over |around |the )*(?:{name})(?: (?:long )?weekend| holidays?| break| time)?", s):
            day = next(D.date(y, m, d) for y in (today.year, today.year + 1) if D.date(y, m, d) > today)
            a, b = around(day); return f'{written(max(a, today))} to {written(b)}', None
    s = re.sub(r'\bday after tomorrow\b', written(today + D.timedelta(2)), s); s = re.sub(r'\btomorrow\b', written(today + D.timedelta(1)), s); s = re.sub(r'\btoday\b', written(today), s)
    if m := re.fullmatch(r"(?:(\d\d?|a|one|two|three) )?(day|night|week)s? (?:from|starting(?: on)?) (.+)", s):
        n = {'a': 1, None: 1, 'one': 1, 'two': 2, 'three': 3}.get(m[1]) or int(m[1])
        return f"{m[3]} for {n * 7 if m[2] == 'week' else max(1, n - 1) if m[2] == 'day' else n} nights", None
    names = '|'.join(f'{m}|{m[:3]}' for m in MONTHS)
    if m := re.fullmatch(rf"(?:(?:(?:the )?(?:first|second|third|last|1st|2nd|3rd) (?:week|half)(?: of| in)?|(?:the )?(?:start|beginning|middle|mid|end|early|late)(?: of| in)?|some ?time|any ?time|\w+ (?:days?|nights?)|a week|a weekend|weekend|(?:any|some|one|a|the) weekend) )?(?:in |during )?(?:the month of )?({names})", s):
        k = next(i for i, n in enumerate(MONTHS, 1) if n.startswith(m[1]))
        return None, (f'Which days in {MONTHS[k - 1].title()}?', k)
    return s, None  # talk.py calls near_day() when it cannot read this either


# How people write and speak: numbers in words (the microphone gives these), Hindi, chat words. Everything becomes the plain English that talk.py reads.
ONES = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
TENS = {w: 10 * i for i, w in enumerate('twenty thirty forty fifty sixty seventy eighty ninety'.split(), 2)} | {'fourty': 40}
ORDER = {w: i for i, w in enumerate('first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth'.split(), 1)} | {'thirtieth': 30}
HINDI = dict(ek=1, do=2, teen=3, tin=3, char=4, chaar=4, panch=5, paanch=5, chhe=6, che=6, chah=6, saat=7, aath=8, aat=8, nau=9, das=10, gyarah=11, barah=12, baarah=12, terah=13, chaudah=14, pandrah=15, solah=16, satrah=17, atharah=18, unnis=19, bees=20, bis=20, ikkis=21, bais=22, teis=23, chaubis=24, pachis=25, pachees=25, chabbis=26, sattais=27, atthais=28, untis=29, tees=30, chalis=40, chaalis=40, pachas=50, pachaas=50, sattar=70, assi=80, nabbe=90)
MANY = {'hundred': 100, 'sau': 100, 'thousand': 1000, 'hazaar': 1000, 'hazar': 1000, 'hajar': 1000, 'lakh': 100000, 'lakhs': 100000, 'lac': 100000}
AFTER = rf"(?:{_M}|log|logon|people|persons?|friends?|dost|adults?|kids?|children|of (?:us|them|my)|nights?|days?|din|raat\w*|weeks?|rooms?|rupees|rs)\b"
WORD = rf"(?:{'|'.join(sorted([*ONES, *TENS, *ORDER, *HINDI], key=len, reverse=True))})"


def numbers(x):
    """Numbers in words become digits, only where a number makes sense: before a month, people, nights or thousand. "do you" and "the second one" stay."""
    def value(ws):
        v = 0
        for w in ws: v += TENS.get(w) or ORDER.get(w) or HINDI.get(w) or ONES.get(w) or 0
        return v

    def amount(m):
        total = part = 0
        for w in re.findall(r'[a-z]+|\d+(?:\.\d+)?', m[0]):
            if w == 'and': continue
            if w in MANY: part = (part or 1) * MANY[w]; total, part = (total + part, 0) if MANY[w] >= 1000 else (total, part)
            else: part += float(w) if w[0].isdigit() else value([w])
        return str(round(total + part))
    many = '|'.join(MANY)
    num = rf"(?:{WORD}(?:[ -]{WORD})?|\d+(?:\.\d+)?)"
    x = re.sub(rf"\b(?=[a-z])(?:{num} )(?:{many})(?: (?:and )?{num}(?: (?:{many}))?)*(?: (?:{many}))?\b|\b\d+(?:\.\d+)? (?:hazaar|hazar|hajar|sau)\b", amount, x)
    one = rf"({WORD})(?:[ -]({WORD}))?"
    x = re.sub(rf"\b{one}(?= (?:of )?(?:{AFTER}))", lambda m: str(value([w for w in m.groups() if w])), x)
    return re.sub(rf"\b{one}(?= (?:to|till|until|se|and) \d+ (?:of )?(?:{_M})\b)", lambda m: str(value([w for w in m.groups() if w])), x)


_W = r'(?:mon|tues?|wed(?:nes)?|thur?s?|fri|sat(?:ur)?|sun)(?:day)?'
CHAT = [(r'\b(?:(?:i|we)(?: have|\'ve)? )?never (?:been to|seen|visited|gone to) (?={P})', 'want to go to '), (r'\b(?:my )?(?:roomie|roommate|flatmate)\b', 'my friend'), (r'\bnicer\b', 'better'),
        (r'\b(\d\d?)(?:people|ppl|pax|adults?)\b', r'\1 people'), (r'\bwith (?:my )?(\d\d?|two|three|four|five|six) (?:\w+ )?(?:colleagues|mates|buddies|cousins|girls|guys|boys|people)\b', r'with \1 friends'),
        (r'\s*(?:->|=>|→|➡️?)\s*', ' to '), (r'\b(\d\d?|two|three|four|five|six) (?:\w+ )?(?:devs?|girls|boys|guys|ladies|women|men|gents|students|buddies|mates|souls|heads)\b', r'\1 people'),
        (r'({P})(?:\s*(?:-|–|→|to|,)\s*|\s+)(?!\1)({P})(?:\s*(?:-|–|→|to|,|and back to)\s*|\s+)\1\b', r'from \1 to \2'),
        (rf'\b(\d\d?)(?:st|nd|rd|th)? (?:of )?({_M})\b,? (?:and )?(?:then )?(?:return\w*|back|com\w+ back|leav\w+)(?: on| by| home)? (?:the )?(\d\d?)(?:st|nd|rd|th)?(?! ?(?:st|nd|rd|th|people|nights?|days?|k|,|\d))', r'\1 to \3 \2'),
        (r'^\W*(?:(?:no|oh|hmm+|umm*|sorry|actually)\W+)*(?:wait|nah)\b[ ,.]*(?=\w)', ''), (r'\bppl\b', 'people'), (r'\b(?:pp|per head|per pax)\b', 'per person'),
        (r'\b(me|myself|i|self) ?[+&] ?', r'\1 and '), (r'\b(?:my )?(?:bestie|bff|best friend|buddy)\b', 'my friend'), (r'\bmy (?:woman|girl|lady|missus|mrs)\b', 'my wife'), (r'\bmy man\b', 'my husband'), (r'\bself and (?:my )?', 'me and my '), (r'\bi and my\b', 'me and my'),
        (r'\b(?:departing|departure|leaving|starting|start|coming|travell?ing) (?:from )?(?={P})', 'from '), (r'\b(?:cheapest|best|quickest|any|a) ways? to (?={P})', 'trip to '), (r'\bways? to (?={P})', 'trip to '),
        (r'\b(?:is |it is )?(?:possible )?(?:a )?(?:more|bit) cheap\b|\bless (?:expensive|costly|money)\b', 'cheaper'), (r'\bgo back to the (?:old|last|first|previous|other) (?:one|plan|trip|bill|hotel)\b', 'undo'),
        (r'^\W*(?:the )?(train|bus)(?:es)? (?:is|are) (?:not |un)(?:acceptable|ok|okay|possible|an option|good)\W*$', 'no train please'),
        (r'^\W*(?:the )?(?:hotel|room)s? (?:should|must|has to|have to) be (?:very )?(?:clean|good|nice|decent|safe)\b.*$', 'sort hotels by rating'),
        (rf'\b{_W},? (?:the )?(?=\d\d?(?:st|nd|rd|th)? (?:of )?(?:{_M})\b)', ''), (rf'\b(\d\d?(?:st|nd|rd|th)? (?:of )?(?:{_M}))\b,? (?:and )?(?:then )?(?:return\w*|back|com\w+ back|leav\w+|till|until)(?: on| by| home)? (?:the )?(?=\d\d?(?:st|nd|rd|th)? (?:of )?(?:{_M})\b)', r'\1 to '),
        (r'\b(?:is |are )?getting married\b|\bgets? married\b', 'has a wedding'), (r'\ba?admi\b|\baadmi\b|\bbande\b', 'people'), (r'\b(\d\d?) tarikh\b', r'\1'), (r'\b(?:me|myself) (?:plus|\+) (?:one|1)\b', '2 people'), (r'^\W*(?:then|ok then|so) (?:the |a )?(train|bus)\W*$', r'by \1'), (r'\bdl\b', 'delhi'),
        (r"\b(?:frnds?|frends|frnd|frndz|dost(?:on|o)?)\b", 'friends'), (r'\bmain aur mer[aei]\b|\b(?:hum|main|mai) aur mer[aei]\b', 'me and my'), (r'\baur\b', 'and'), (r'(?<=[a-z]) n (?=[a-z])', ' and '), (r'\b(?:my )?(?:gf|bf)\b', 'my partner'), (r'\bfrm\b', 'from'), (r'\bwit\b', 'with'), (r'\b(?:wana|wanna)\b', 'want to'), (r'\bjna\b', 'jan'), (r'\b(?:employees|colleagues|staff|members|travell?ers|passengers|guests|persons)\b', 'people'),
        (rf'\b(\d\d?)[-/. ]({_M})[-/. ](20\d\d)\b', r'\1 \2 \3'), (rf'(?<=\d) ({_M}) tak\b', r' \1'), (r'\b(?:just )?(?:after|post) new year\b', 'from 2 january'), (r'\b(?:just |only )?the (?:2|two) of (?:them|us)\b', '2 people'),
        (r"^.*\b(?:not? (?:to )?chang\w+|without (?:a )?chang\w+|no (?:layover|stop ?over|connecting)\w*) ?(?:planes?|flights?|of planes?)?\W*$", 'direct flights only'), (r'\bpax\b', 'people'), (r'\b(?:log|logon)\b', 'people'), (r'\bhubby\b', 'husband'), (r'(?<=\d )bros?\b', 'friends'), (r'\b(?:me|i) n\b', 'me and'), (r'(?<=\d) din\b', ' days'), (r'(?<=\d) raat\w*\b', ' nights'),
        (rf'(?<=\d) se (?=\d+ (?:{_M})\b)', ' to '), (rf'\b(\d+) (?:of )?({_M}) se (\d+)', r'\1 \2 to \3'), (r'\bseher|shehar\b', 'city'),
        (r"^\W*(?:bas |ok |haan |ye |yeh |chalo |bhai )*(?:theek|thik|teek) (?:hai|h)\W*$|^\W*(?:haan|han|ha|haa|ji|haan ji|accha|acha|chalega|sahi hai|done|perfect|great|sounds good|looks good)\W*$", 'yes'),
        (r"^\W*(?:nahi|nahin|nhi|na)\W*$", 'no'),
        (r"\b(train|bus|flight|plane) (?:se|sey|ka|ki|wala|wali|mein|me|dikhao)\b.*", r'by \1'), (r'\bpaisa|\bpaise\b', 'money'),
        (r"^\W*(?:(?:i|we) )?(?:really )?(?:don't|dont|do not|won't|wont|will not|can't|cant|cannot) (?:want|like|take|do|travel by|go by|sit in)(?: to (?:take|go by|travel by))? (?:a |the |any |in )?(?:trains?|bus|buses)\b.*", 'no train please'),
        (r"\b(?:hotel|room|stay|it)?\s*(?:should be |must be |to be )?(?:near|close to|next to|on|by) (?:the |a )?(?:beach|sea)(?: please| side)?\W*$", ' closer hotel')]
UNSURE = r"\W*(?:(?:i|we) )?(?:really |still )?(?:don't|dont|do not) know\b.*|.*\byou (?:only |just )?(?:tell|say|decide|suggest|choose)(?: me)?\W*|\W*(?:no idea|dunno|no clue|pata nahi|not decided|depends|whatever)\b.*"


WORDS = MONTHS + 'cheaper cheapest budget hotel hotels friend friends people flight flights train tomorrow weekend thousand couple family direct'.split()
OLD = {'blore': 'bengaluru', 'blr': 'bengaluru', 'banglore': 'bengaluru', 'dilli': 'delhi', 'poona': 'pune', 'madras': 'chennai', 'hyd': 'hyderabad', 'mumbay': 'mumbai', 'bombay': 'mumbai', 'bengalooru': 'bengaluru', 'bangaluru': 'bengaluru', 'bangalor': 'bengaluru', 'bengluru': 'bengaluru', 'kolkatta': 'kolkata', 'calcutta': 'kolkata', 'chenai': 'chennai', 'hydrabad': 'hyderabad', 'dehli': 'delhi', 'dilhi': 'delhi', 'ahmdabad': 'ahmedabad'}


AIRPORT = {'goi': 'goa', 'gox': 'goa', 'del': 'delhi', 'jai': 'jaipur', 'cok': 'kochi', 'dxb': 'dubai', 'sin': 'singapore', 'bkk': 'bangkok', 'han': 'hanoi'}


def spell(x, places_):
    """A word with a letter missing or too many becomes the word it is close to. Never a place, and never a word that is right."""
    def one(m):
        w = m[0]
        if w in OLD: return OLD[w]
        if re.search(r'(.)\1\1', w):
            short = re.sub(r'(.)\1\1+', r'\1', w)  # "delhiii", "pleaseee"
            return OLD.get(short, short)
        if len(w) < 4 or w in WORDS or w in ('cheap', 'hostel', 'hostels', 'trains', 'hotels', 'families', 'couples', 'trained') or re.fullmatch(places_, w, re.I): return w
        near = difflib.get_close_matches(w, WORDS, 1, .87)
        return near[0] if near and near[0][0] == w[0] else w
    return re.sub(r'[a-z]+', one, x)


def plain(text, places_, first, home=True):
    """One message in plain words. places_: a pattern of the cities we know. first: no place is known yet. home: "we stay in Pune" says where they live; after the first price it can be the hotel."""
    x = re.sub(r'\s+', ' ', text.replace('’', "'")).strip()
    if m := re.search(r'\b([A-Z]{3}) ?(?:-|–|/|>|to) ?([A-Z]{3})\b', x):  # "BLR-GOI": from the first to the second
        a, b = (AIRPORT.get(c.lower()) or CITIES.get(c.lower()) for c in m.groups())
        if a and b: x = f'{x[:m.start()]}from {a} to {b} {x[m.end():]}'
    x = re.sub(rf'\b(\d\d?)({_M})\b', r'\1 \2', x, flags=re.I)  # "22JAN"
    x = re.sub(r'\b(\d\d?) ?(?:pax|adt)\b', r'\1 people', x, flags=re.I)
    x = re.sub(rf'(\d\d? (?:{_M})) (?=\d\d? (?:{_M})\b)', r'\1 to ', x, flags=re.I)  # "4 jan 8 jan"
    codes = [c for c in re.findall(r'\b[A-Z]{3}\b', x) if c.lower() in CITIES]  # "Goa. BLR. 22-25 Jan": a code in capitals is a city
    for c in codes:
        lone = first and not re.search(rf'\b(?:from|to)\W+{c}\b|\bto\b.*\b{c}\b', x, re.I) and re.search(places_, re.sub(rf'\b{c}\b', '', x), re.I)
        x = re.sub(rf'\b{c}\b', ('from ' if lone else '') + CITIES[c.lower()], x)
    low = x.lower(); out = numbers(spell(low, places_))
    for a, b in CHAT:
        if not (first and 'closer hotel' in b): out = re.sub(a.replace('{P}', f'(?:{places_})'), b, out)
    out = re.sub(rf"\b(?:i am|i'm|im|we are|we're|i live|we live{'|i stay|we stay' if home else ''})(?: all| both| currently| now| based| living| right now)* (?:in|at|near)\W+({places_})(?![a-z])", r'from \1', out)
    if m := re.search(rf'\b(?:{places_}) (?:nahi|nahin|nhi|no|not),? (?:from )?({places_})(?![a-z])', out): out = f'from {m[1]}' if home else out  # "chandigarh nahi delhi"
    out = re.sub(rf"\b(?:i am|i'm|im|we are) (?:now|currently|living|staying) ({places_})(?![a-z])", r'from \1', out)
    if first and not re.search(rf'\bfrom (?:{places_})', out):  # "retreat goa, 8 people, bengaluru, 22 jan": the place that stands alone, after others, is the start
        part = re.split(r'[,;.] ?', out); lone = [i for i, w in enumerate(part) if i > 1 and re.fullmatch(rf'\W*(?:{places_})\W*', w)]
        if len(lone) == 1 and re.search(rf'(?:{places_})', part[0]): part[lone[0]] = 'from ' + part[lone[0]].strip(); out = ', '.join(w.strip() for w in part if w.strip())
    out = re.sub(rf'({places_}) se (?=(?:{places_})(?![a-z]))', r'from \1 to ', out)  # "Delhi se Dubai"
    if m := re.search(rf'({places_}) se\b', out): out = f'from {m[1]}' if home else re.sub(rf'({places_}) se\b', r'from \1', out)  # "delhi se niklenge"
    return out if out != text.lower() else text
