"""Short answers to our own question, in the way people type them: "blr", "tomorrow", "us two", "2L", "cheap".
Each one is written out as a message that talk.py reads anyway. Used only while that question is open."""
import datetime as D, re

CITIES = {'dilli': 'delhi', 'ndls': 'delhi', 'del': 'delhi', 'blr': 'bengaluru', 'blore': 'bengaluru', 'bom': 'mumbai', 'hyd': 'hyderabad', 'maa': 'chennai', 'madras': 'chennai', 'ccu': 'kolkata', 'cal': 'kolkata', 'pnq': 'pune', 'poona': 'pune', 'amd': 'ahmedabad', 'chd': 'chandigarh'}
MONTHS = 'january february march april may june july august september october november december'.split()
DAYS = {r"new year'?s?(?: eve)?": (12, 31), 'republic day': (1, 26), r"valentine'?s?(?: day)?": (2, 14), 'independence day': (8, 15), 'gandhi jayanti': (10, 2), r'christmas|xmas': (12, 25)}
COINS = {'dollar': 'USD', 'usd': 'USD', '$': 'USD', 'euro': 'EUR', 'eur': 'EUR', '€': 'EUR', 'pound': 'GBP', 'gbp': 'GBP', '£': 'GBP', 'dirham': 'AED', 'aed': 'AED'}
HINT = {'to': 'Name a city, for example Goa or Tokyo.', 'from': 'Name the city or the nearest big one, for example Pune.', 'dates': 'Give two days, for example 8 to 12 January.', 'people': 'Give a number, for example 3.', 'budget': 'Give an amount, for example 40000, or say "not sure".'}


def written(d): return f'{d.day} {MONTHS[d.month - 1]} {d.year}'


def around(day):
    """The free days with a holiday in them: Friday to Sunday, or with the days up to the holiday when it is early or late in the week."""
    w = day.weekday()  # Monday is 0
    a, b = {0: (-2, 0), 1: (-3, 0), 2: (0, 4), 3: (0, 3), 4: (0, 2), 5: (-1, 1), 6: (-2, 0)}[w]
    return day + D.timedelta(a), day + D.timedelta(b)


def write(question, x, today, rate):
    """(the message, None), or (None, (what we ask back, the month)) when an answer leaves a choice open."""
    s = re.sub(r'\s+', ' ', x).strip(' .,!?')
    if question in ('from', 'to'):
        return re.sub(rf"\b(?:{'|'.join(CITIES)})\b", lambda m: CITIES[m[0]], x), None
    if question == 'people':
        return ('2 people' if re.fullmatch(r"(?:just |only )?(?:us|we|the|both|both of|the two of|two of) ?(?:two|2|us|both)(?: of us)?", s) else x), None
    if question == 'budget':
        if re.fullmatch(r"(?:as )?(?:very |really )?(?:cheap|low|little|small|less)(?:est)?(?: as (?:possible|you can|it gets))?|(?:the )?(?:cheapest|lowest|minimum|bare minimum)(?: possible| price)?|tight", s): return 'no budget, cheapest', None
        s = re.sub(r'(?<=\d) ?(?:l|lac|lacs|lkh)\b', ' lakh', s)
        m = re.fullmatch(r"(?:about |around |under |max |up to )?([$€£])? ?([\d,.]+) ?(k)? ?(dollars?|usd|euros?|eur|pounds?|gbp|dirhams?|aed)?", s)
        if m and (m[1] or m[4]):
            r = rate(COINS[m[1] or m[4].rstrip('s')])
            return (f"{round(float(m[2].replace(',', '')) * (1000 if m[3] else 1) * r)}" if r else x), None
        return s, None
    if question != 'dates': return x, None
    if re.fullmatch(r"(?:i am |i'm |we are )?(?:flexible|open|any ?time|whenever)(?: with (?:the )?dates)?", s): return 'not sure', None
    for name, (m, d) in DAYS.items():
        if re.fullmatch(rf"(?:on |for |over |around |the )*(?:{name})(?: (?:long )?weekend| holidays?| break)?", s):
            day = next(D.date(y, m, d) for y in (today.year, today.year + 1) if D.date(y, m, d) > today)
            a, b = around(day); return f'{written(max(a, today))} to {written(b)}', None
    s = re.sub(r'\bday after tomorrow\b', written(today + D.timedelta(2)), s); s = re.sub(r'\btomorrow\b', written(today + D.timedelta(1)), s); s = re.sub(r'\btoday\b', written(today), s)
    if m := re.fullmatch(r"(?:(\d\d?|a|one|two|three) )?(day|night|week)s? (?:from|starting(?: on)?) (.+)", s):
        n = {'a': 1, None: 1, 'one': 1, 'two': 2, 'three': 3}.get(m[1]) or int(m[1])
        return f"{m[3]} for {n * 7 if m[2] == 'week' else max(1, n - 1) if m[2] == 'day' else n} nights", None
    names = '|'.join(f'{m}|{m[:3]}' for m in MONTHS)
    if m := re.fullmatch(rf"(?:(?:some ?time|any ?time|\w+ (?:days?|nights?)|a week|a weekend|weekend) )?(?:in |during )?(?:the month of )?({names})", s):
        k = next(i for i, n in enumerate(MONTHS, 1) if n.startswith(m[1]))
        return None, (f'Which days in {MONTHS[k - 1].title()}?', k)
    return s, None
