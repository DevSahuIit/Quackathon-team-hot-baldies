"""Everyday words and everyday questions. words() turns "bhai Delhi se Goa, hum 2 log" into what talk.py reads. answer() replies from the bill, and nothing is searched.

A number in a message is not always the budget: "MakeMyTrip shows 4,000" and "max 5000 a night" are read here first."""
import re
from .fares import CITY, _M

_NUMBER = {'ek': 1, 'do': 2, 'teen': 3, 'char': 4, 'chaar': 4, 'paanch': 5, 'panch': 5}
HINDI = r"\b(?:hum|jana|jaana|jayenge|chahiye|karo|kar do|bhai|yaar|hai|hain|chalo|ghumne|log|logon|sasta|sasti|hazaar|hazar|hajar|saath|nahi)\b"
MONEY = r"\bmoney (?:is|was) (?:no|not an?|never an?) (?:issue|problem|object|concern)\b|\bmoney (?:does not|doesn't|don't) matter\b|\b(?:money|price) no (?:bar|issue|problem)\b"
SHOWN = r"\b(?:shows?|showed|showing|saw|seen|found|says?|said|lists?|listed|offers?|offering|getting)\b(?!\s+(?:me|us)\b)"
NIGHTLY = r"(?:per|a|each|every|/)\s*night\b|\bnightly\b"


def words(x):
    """x is in small letters."""
    x = re.sub(r"^\W*(?:(?:hi|hello|hey|hii|namaste|bro|bhai|bhaiya|yaar|dude|guys|buddy|sir|madam|please|pls|plz)\b\W*)+(?=\w)", '', x)
    x = re.sub(r'\b(\d+)\s*(?:pax|heads?|travellers|log|logon)\b', lambda m: f'{m[1]} people' if m[1] != '1' else 'just me', x)
    if re.search(HINDI, x):
        x = re.sub(rf"\b({'|'.join(_NUMBER)}) (?=people|log|logon|din|raat)", lambda m: f'{_NUMBER[m[1]]} ', x)
        x = re.sub(r'\b(\d+) (?:log|logon)\b', r'\1 people', re.sub(r'\b(\d+) raat\b', r'\1 nights', x))
        x = re.sub(r'\b(\d[\d,]*) ?(?:hazaar|hazar|hajar)\b', r'\1 thousand', x)
        x = re.sub(r'\b(?:mumm?[ay]|mummy|maa)\b', 'mother', re.sub(r'\b(?:papa|pitaji)\b', 'father', x))
        x = re.sub(r'\bmother (?:and |aur )?father\b', 'my parents', x)
        x = re.sub(r'\b((?:my )?[a-z]+) ke saath\b', r'with \1', x)
        x = re.sub(r'\b(mother|father|wife|husband|friend) nahi (?:aa|ja|aay|jaay)\w*(?: rah\w+)?', r'my \1 is not coming', x)
        x = re.sub(rf'\b({_M}) se (?=\d)', r'\1 to ', x)
        x = re.sub(r'\b([a-z]+) se(?=\s*(?:\d|,|$))', r'from \1', x)
        x = re.sub(r'\b([a-z]+) se ([a-z]+)\b', r'\1 to \2', x, count=1)
        x = re.sub(r'\b(\d{1,2}) se (\d{1,2})\b', r'\1 to \2', x)
        x = re.sub(r'\b(?:thoda |aur )*sast[ai]\b(?: karo| kar do| chahiye)?', 'cheapest', x)
        x = re.sub(r'\b(?:bhai|yaar|hum|jana|jaana|jayenge|chahiye|hain?|chalo|ghumne)\b', ' ', x)
    x = re.sub(rf"\bstarting (?=(?:{'|'.join(c.pattern for c in CITY.values())}))", 'starting from ', x)
    x = re.sub(r'\b(?:one|two|three|\d) of (?:us|them) (?=(?:is|are|has|have|can|cannot|needs?|wants?)\b)', 'somebody ', x)  # "one of us is 68" is not one traveller
    if not re.search(r'\b(?:budget|cost|price|rupees)\b|₹', x):  # "my wife and i are 72 and 70"
        x = re.sub(r"\b(are|is|am|aged?|i'm|we're) [6-9]\d(?: and [6-9]\d)?(?: years?(?: old)?)?(?=\W*$|[.,;]| and\b)", r'\1 senior citizens', x)
    # "15 jan morning, back 18 jan evening": two days, so not one day and a wish
    x = re.sub(rf"\b(\d{{1,2}}(?:st|nd|rd|th)? (?:{_M}))\b[^.\d]{{0,25}}?\b(?:back|return(?:ing)?|coming home|home)(?: (?:on|by|the))*\s+(\d{{1,2}}(?:st|nd|rd|th)? (?:{_M}))\b(?: (?:morning|afternoon|evening|night))?", r'\1 to \2', x)
    return re.sub(r"\b(?:do not|don't|dont|no|not|without) (?:want to |have to )?(?:chang(?:e|es|ing)|switch(?:ing)?) (?:of )?(?:the )?(?:planes?|flights?)\b", 'direct flights only', x)


def amount(x):
    return re.search(r'(?:₹|\brs\.?|\binr)?\s*(\d[\d,]{2,})(?!\s*(?:people|nights?|days?))', x)


def seen(x):
    """A price that the person has seen somewhere, or that belongs to one flight. It is no budget for the trip."""
    return bool(amount(x) and not re.search(r'\b(?:budget|max(?:imum)?|at most|limit|spend|afford|not (?:cross|exceed))\b', x) and (re.search(SHOWN, x) or re.search(r'\bfor (?:the |one |a )?(?:flights?|tickets?|fare|hotel|room)\b(?! and| \+| plus)', x)))


def nightly(x):
    """A limit for one night in the hotel."""
    return bool(amount(x) and re.search(NIGHTLY, x))


def no_place(x):
    """What to say while no place is known."""
    where = 'Where do you want to go?'
    if re.search(r'\b(?:beach|beaches|sea|warm|sunny|sun)\b', x): return 'Goa and Kochi are warm in winter and by the sea. ' + where
    if re.search(r'\b(?:snow|mountains?|hills?|cold)\b', x): return 'Srinagar and Manali are in the mountains, with a chance of snow in winter. ' + where
    if re.search(r"\b(?:you (?:tell|choose|decide|suggest|pick)|suggest|recommend|surprise me|(?:don't|do not|dont) know|no idea|not sure|anywhere)\b", x):
        return 'I price a place, I do not choose it for you. Name one that you like, for example Goa, Jaipur or Srinagar. After the first price you can ask "is Jaipur cheaper?".'


def answer(bill, x, rs, waiting=None):
    """The reply to a question about the bill, or None. rs writes rupees. waiting: our own open question, which "ok" does not answer."""
    t, total, plan = bill['trip'], bill['total'], bill['plan']
    line = lambda k: next((l for l in bill['lines'] if l['id'] == k and l['included'] and l['likely'] is not None), None)
    has = lambda r: re.search(r, x)
    room, ways, food = line('room'), [l for l in map(line, ('flight_out', 'flight_back')) if l], line('food')
    if not waiting and re.fullmatch(r'\W*(?:(?:ok|okay|thanks?|thank you|great|good|nice|perfect|cool)\W*)+', x): return 'Good. You can still change anything, for example "one more night".'
    if nightly(x):
        nights = (bill['nights'] if 'nights' in bill else None) or max(1, _days(t))
        now = f" The room now is about {rs(round(room['likely'] / nights / t['rooms']))} a night before tax." if room else ''
        return f'I cannot set a limit for one night.{now} "Cheapest" takes the cheapest class of rooms, and the room line lists the hotels I found.'
    if seen(x):
        mine = '; '.join(f"{l['name']} {rs(round(l['likely'] / t['people']))} a person" for l in ways)
        return (f'I count {mine}. ' if mine and not has(r'\b(?:hotel|room)\b') else '') + 'I cannot check a price that you saw yourself. Look at three things: the same day, one person or all, and tax and bags. If it holds, take it.'
    if has(r'\bcheap\w*\b') and has(r'\b(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|weekdays?|weekend|which (?:day|date|month)|when)\b'): return 'I price only the days that you name. Tell me other dates, and I say how much more or less they cost.'
    if has(r'\b(?:snow|weather|rain|temperature|hot|cold)\b') and has(r'\?|\b(?:will|is|kya|how)\b'): return 'I do not check the weather.'
    if has(r'\bhostels?\b|\bdorm'): return 'I do not check hostels. "Cheapest" is the lowest class of hotel rooms here.'
    if has(r'\b(?:pool|breakfast|wi-?fi|parking|gym|kitchen|lift|elevator|pets?|dogs?|balcony|sea view)\b'):
        return 'I cannot check what a hotel offers. Open the room line: each hotel there has its page, look there before you book.'
    if has(r'\bnear (?:the |an )?airport\b'): return 'I cannot look for a hotel by the airport. Name the area, for example "hotel near" and its name.'
    if has(r'\b(?:book (?:it|this|now|the|that)|can you book|pay now|invoice|receipt|ticket pdf)\b'):
        return 'I do not book and take no money, so there is no invoice. Every price on the bill has its page. Book there, and look at the price once more.'
    if has(r'\b(?:per|for each|for one) (?:person|head)\b|\beach of us\b') and not has(r'\d'):
        return f"For each of {t['people']}: about {rs(round(total['likely'] / t['people']))} for {bill['covers']}, and about {rs(round(plan['likely'] / t['people']))} for the rest, our own estimate." if total['likely'] and not bill['missing'] else None
    if has(r'\bworst case\b|\bat (?:the )?most\b|\bhow (?:high|bad) can\b') and total['likely'] and not bill['missing']:
        return f"With the high end of every line: {rs(total['high'])} for {bill['covers']}, and {rs(plan['high'])} for our own estimates, together {rs(total['high'] + plan['high'])}. A fare can still rise above that before you book."
    if has(r"\b(?:tomorrow|later|prices? (?:go(?:es)? up|rise|change|increase)|gets? (?:more )?expensive|go(?:es)? up)\b") and has(r'\b(?:prices?|fares?|flights?|expensive|cost)\b') and not has(r'\d'):
        return 'I do not know how the fares move after today. The bill shows what the pages said when they were read. Look again before you book, and book the flights first if they fit.'
    if has(r'\b(?:certain|guaranteed?|reliable|accurate|exact|real price|final price|correct)\b'):
        far = [l['name'] for l in bill['lines'] if l['included'] and l['likely'] is not None and l.get('nearby')]
        return 'No, not certain. The pages gave these prices when they were read, and they can change until you book.' + (f" From a nearby date and not from yours: {', '.join(far)}." if far else '')
    if has(r"\b(?:not included|what(?:'s| is) missing|excluded|not in (?:it|the price|the total))\b"):
        ours = [l['name'] for l in bill['lines'] if l['included'] and l['likely'] and l['label'] == 'assumed']
        gone = [l['name'] for l in bill['lines'] if l['id'] in (bill.get('unpriced') or []) + bill['missing']]
        return f"The total is only for {bill['covers']}." + (f" Beside it, as our own estimate: {', '.join(ours)}." if ours else '') + (f" No price known: {', '.join(gone)}." if gone else '') + ' ' + '. '.join(bill['not_checked']) + '.'
    if has(r'\b(?:food|meals?)\b') and has(r'\binclud\w+|\bin (?:it|the price|this)\b') and food:
        return f"Not in the total. It stands beside it as our own estimate, about {rs(food['likely'])} for all."


def _days(t):
    import datetime as D
    return (D.date.fromisoformat(str(t['back'])) - D.date.fromisoformat(str(t['go']))).days
