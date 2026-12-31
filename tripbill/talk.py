"""The conversation, read by plain code. "I'm planning Goa" gives a rough bill at once, then at most 3 questions, then "what if".

    state = start()
    answer = say(state, "I'm planning Goa")   # dict: text, question, bill, changed, calls
Try it: python3 -m tripbill.talk"""
import datetime as D
import re
from . import bill as B, places, services as S
from .fares import CITY, M, _M

MONTH = rf'({_M})'
QUESTIONS = [('dates', 'Which dates? For example "8 to 12 January".'), ('people', 'How many people?'), ('budget', 'Do you have a budget for the whole trip? You can say "no".')]
WORDS = dict(one=1, two=2, three=3, four=4, five=5, six=6, a=1, an=1)
NUM = r'(\d+|' + '|'.join(WORDS) + ')'
HELP = 'You can tell me a place, the city you start from, dates, how many people, or a budget. For example: "What if we are 3?"'


def start(today=None):
    today = today or D.date.today()
    friday = today + D.timedelta((4 - today.weekday()) % 7 + 7)
    return dict(trip={'from': 'Delhi', 'to': None, 'go': friday, 'back': friday + D.timedelta(4), 'people': 2, 'budget': None, 'each': None}, told=set(), asked=[], waiting=None, choice={}, unsure=False, bill=None, today=today)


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
    names = {n: r for n, r in CITY.items()} | {n: re.compile(rf'\b{n}\b', re.I) for n in places.GATE}
    hits = sorted((m.start(), n) for n, r in names.items() for m in r.finditer(x))
    frm = to = None
    for pos, n in hits:
        if re.search(r'\b(?:from|leaving|starting in|start in|live in)\s+$', x[:pos]) or (re.match(r'\w+(?: \w+)?\s+to\s+', x[pos:]) and any(p > pos for p, _ in hits)):
            frm = frm or n
        else:
            to = to or n
    return frm, to


def read_dates(x, trip, today):
    """(go, back) or None."""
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
    day, year = r'(\d{1,2})(?:st|nd|rd|th)?', r'(?:,?\s+(20\d\d))?'
    til = r'\s*(?:to|-|–|until|till|and)\s*'
    stay = re.search(rf'\b{NUM}\s+nights?\b', x)
    two = re.search(rf'\b{day}\s+{MONTH}{year}{til}{day}\s+{MONTH}{year}', x)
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
        return trip['go'] + k, trip['back'] + k
    if stay:
        return trip['go'], trip['go'] + D.timedelta(_n(stay[1]))
    return None


KID = r'(?:child|children|kids?|baby|babies|toddlers?|infants?|sons?|daughters?)'
ONE_MORE = r'(?:wife|husband|partner|girlfriend|boyfriend|friend|brother|sister|mother|father|mom|mum|dad|cousin|colleague)'


def read_people(x, waiting, now=2):
    """How many people travel, the speaker included. None when nothing is said."""
    if re.search(r'\b(?:just me|only me|alone|solo|by myself)\b', x):
        return 1
    m = re.search(rf'\b(?:family|group|party|team|gang)\s+of\s+{NUM}\b', x)
    if m:
        return _n(m[1])
    m = re.search(rf"\b{NUM}\s+(?:person|people|friends?|of us|{KID})\s+(?:drops?|dropped|backs?|cancels?|can't|cannot|won't|is not|isn't|are not|aren't|less|fewer)\b|\b{NUM}\s+(?:less|fewer)\s+(?:person|people)", x)
    if m:
        return now - _n(m[1] or m[2])
    m = re.search(rf'\b{NUM}\s+(?:more|extra|other)\s+(?:person|people|friends?|{KID})|\b{NUM}\s+(?:person|people|friends?)\s+(?:more|joins?|extra)', x)
    if m:
        return now + _n(m[1] or m[2])
    kids = sum(_n(k) for k in re.findall(rf'\b{NUM}\s+{KID}\b', x))
    m = re.search(rf'\b(?:with|and|plus)\s+(?:my\s+)?{NUM}\s+(?:\w+\s+)?(?:friends?|cousins?|colleagues?)\b', x)
    if m:
        return 1 + _n(m[1]) + kids
    m = re.search(rf'\b{NUM}\s+(?:people|persons?|adults?|friends|travell?ers|of us)\b', x) or re.search(rf"\b(?:we are|we're|if we were|for us|total)\s+{NUM}\b(?!\s*(?:night|day|week|{KID}))", x)
    if m and m[1] not in ('a', 'an'):
        return _n(m[1]) + (kids if 'adult' in m[0] else 0)
    if re.search(r'\bcouple\b(?! of)', x):
        return 2 + kids
    if re.search(rf'\b(?:me|i|with|and),? (?:and )?(?:my|a) {ONE_MORE}\b', x):
        return 2 + kids
    if kids and re.search(r'\b(?:me|i|my|with)\b', x):
        return 1 + kids
    m = re.fullmatch(rf'\W*{NUM}\W*', x)
    return _n(m[1]) if m and waiting == 'people' and _n(m[1]) < 1000 else None


def read_budget(x, waiting):
    """Rupees, False for "no budget", None when nothing is said."""
    if waiting == 'budget' and re.fullmatch(r'\W*(?:no|none|nope|not really|no budget|skip)\W*', x):
        return False
    m = re.search(r'(₹|\brs\.?|\binr|budget|under|below|within|at most|max(?:imum)?)\D{0,12}(\d[\d,]*(?:\.\d+)?)\s*(k\b|thousand|lakhs?|lacs?|l\b)?(?!\s*(?:people|night|day|person|adult))', x) \
        or (re.search(r'()(\d[\d,]*(?:\.\d+)?)\s*(k\b|thousand|lakhs?|lacs?|rupees|rs\b)', x)) or (waiting == 'budget' and re.fullmatch(r'()\W*(\d[\d,]*(?:\.\d+)?)()\W*', x))
    if not m:
        return None
    v = float(m[2].replace(',', '')) * {'k': 1000, 't': 1000, 'l': 100000}.get((m[3] or ' ')[0], 1)
    return round(v) if v >= 1000 else None


OPTIONAL = {'insurance': r'insurance', 'activities': r'activit\w+|tickets|sightseeing', 'seats': r'seats?'}
ALWAYS = {'food': r'food|meals?', 'bag': r'bags?|baggage|luggage', 'booking': r'booking fee', 'room': r'room|hotel', 'reserve': r'reserve', 'local': r'local travel|taxis?'}


def read_choice(x):
    """{'insurance': False} for "remove insurance", True for "add seats". A line that always counts gives its name instead."""
    m = re.search(r"\b(?:(remove|without|drop|skip|exclude|take out|leave out|no|not? need|don't need|don't want)|(add|include|with|count|put back))\b(.*)", x)
    if not m:
        return None
    hit = {k: not m[1] for k, w in OPTIONAL.items() if re.search(rf'\b(?:{w})\b', m[3])}
    return hit or (next((k for k, w in ALWAYS.items() if re.search(rf'\b(?:{w})\b', m[3])), None) if m[1] else None)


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
    if places.gateway(t['from']) == places.gateway(t['to']): return 'Start and destination use the same airport, and I only price flights so far.'


def _rs(v):
    """Indian grouping: 1,35,885."""
    s = str(v)
    return '₹' + (re.sub(r'(?<=\d)(?=(\d\d)+$)', ',', s[:-3]) + ',' + s[-3:] if len(s) > 3 else s)


def say(state, text, choice=None):
    """choice: what the person ticked on the page since the last message."""
    x = re.sub(r'\s+', ' ', text.lower().replace('’', "'")).strip()
    if choice:
        state['choice'].update({k: bool(v) for k, v in choice.items() if k in OPTIONAL})
    if state['bill']:
        B.add_up(state['bill'], state['choice'])
        back = dict(question=state['waiting'], bill=state['bill'], calls=0)
        again = ' ' + dict(QUESTIONS)[state['waiting']] if state['waiting'] else ''
        want = read_choice(x)
        if isinstance(want, str):
            return dict(back, text=f"{_names(state['bill'], [want])} is part of every trip here. You can take out activities, insurance and seats." + again, changed=[])
        if want:
            state['choice'].update(want); B.add_up(state['bill'], state['choice'])
            return dict(back, text=f"{_names(state['bill'], want)}: {'counted' if list(want.values())[0] else 'taken out'}. New total: about {_rs(state['bill']['total']['likely'])}." + again, changed=[dict(id='reserve')])
        if re.search(r'\b(?:expensive|costly|so much|so high|cheaper|biggest|most money)\b', x):
            top = sorted((l for l in state['bill']['lines'] if l['included'] and l['likely']), key=lambda l: -l['likely'])[:3]
            return dict(back, text='The largest lines are ' + ', '.join(f"{l['name']} {_rs(l['likely'])}" for l in top) + '. Try other dates or fewer nights, or take out activities.' + again, changed=[])
    t, waiting = dict(state['trip']), state['waiting']
    frm, to = read_places(x)
    if frm and frm != to: t['from'] = frm
    if to: t['to'] = to
    dates, people, budget = read_dates(x, t, state['today']), read_people(x, waiting, t['people']), read_budget(x, waiting)
    if dates: t['go'], t['back'] = dates
    if people is not None: t['people'] = people
    each = bool(budget and re.search(r'\b(?:per person|per head|each|a head|a person|pp)\b', x))
    if waiting == 'people' and budget is None and people is None and re.fullmatch(r'\W*\d[\d,]{3,}\W*', x): budget = read_budget(x, 'budget')
    if budget is not None: t['each'], t['budget'] = (budget if each else None), budget or None
    if t['each']: t['budget'] = t['each'] * t['people']  # a budget per person grows with the people
    ask_again = ' ' + dict(QUESTIONS)[waiting] if waiting else ''
    if re.search(r'\b(?:trains?|bus|buses|own car|drive|driving)\b', x) and not (dates or people or budget or to):
        return dict(text='Trains, buses and your own car are not checked. I only price flights so far.' + ask_again, question=waiting, bill=state['bill'], changed=[], calls=0)
    told = {k for k, v in dict(dates=dates, people=people, budget=budget).items() if v is not None}
    skip = waiting and re.fullmatch(r"\W*(?:skip|no|don't know|not sure|any|whatever|yes|ok|okay|fine)\W*", x)
    if not (frm or to or told or skip):
        unknown = re.search(r"(?:planning|to|visit)\s+([A-Za-z]+)", text) if not state['trip']['to'] else None
        return dict(text=(f'I do not know "{unknown[1]}" yet. ' if unknown else 'I did not understand that. ') + HELP + ask_again, question=waiting, bill=state['bill'], changed=[], calls=0)
    if not t['to']:
        state['trip'], state['told'] = t, state['told'] | told
        return dict(text='Where do you want to go?', question='to', bill=None, changed=[], calls=0)
    wrong = _problem(t, state['today'])
    if wrong:
        return dict(text=wrong + ' I kept the trip as it was.' + ask_again, question=waiting, bill=state['bill'], changed=[], calls=0)
    old, before = state['bill'], len(S.CALLS)
    if waiting and (waiting in told or skip): state['told'].add(waiting)
    state['trip'], state['told'] = t, state['told'] | told | ({'from'} if frm else set())
    new = B.make(t['from'], t['to'], t['go'], t['back'], t['people'], t['budget'], state['choice'])
    asked = [c for c in S.CALLS[before:] if c['why'] != 'switched off']
    calls, refused = len(asked), any(not c['ok'] for c in S.CALLS[before:])
    state['bill'] = new
    was = {l['id']: l['likely'] for l in old['lines']} if old else {}
    changed = [dict(id=l['id'], name=l['name'], before=was[l['id']], now=l['likely']) for l in new['lines'] if l['id'] in was and was[l['id']] != l['likely']]
    s, parts = new['total'], []
    without = f" without these, because I found no price: {_names(new, new['missing'])}" if new['missing'] else ''
    when = f"{t['go']:%-d %B} to {t['back']:%-d %B %Y}"
    if old:  # repeat what was understood, so that a wrong reading is seen at once
        heard = [w for k, w in (('from', f"from {t['from']}"), ('to', f"to {t['to']}"), ('go', when), ('back', when), ('people', f"{t['people']} {'person' if t['people'] == 1 else 'people'}")) if str(t[k]) != str(old['trip'][k])]
        if heard: parts.append('Now ' + ', '.join(dict.fromkeys(heard)) + '.')
        if new['trip']['rooms'] != old['trip']['rooms']: parts.append(f"That needs {new['trip']['rooms']} room{'s' if new['trip']['rooms'] > 1 else ''}.")
    if re.search(rf'\b{KID}\b', x): parts.append('Children are priced as adults here.')
    if t['each'] and (each or people is not None): parts.append(f"{_rs(t['each'])} a person is {_rs(t['budget'])} for all.")
    if not old:
        parts.append(f"{'Rough price' if len(state['told'] & {'dates', 'people'}) < 2 else 'Price'} for {t['to']}: about {_rs(s['likely'])}{without}, between {_rs(s['low'])} and {_rs(s['high'])}.")
        guess = [w for k, w in (('from', f"you start in {t['from']}"), ('dates', when), ('people', f"{t['people']} people")) if k not in state['told']]
        if guess: parts.append('I assumed: ' + ', '.join(guess) + '.')
    else:
        d = s['likely'] - old['total']['likely']
        sure = {l['id']: _sure(l) for l in old['lines']}
        weak = [l['id'] for l in new['lines'] if _sure(l) < sure[l['id']] and l['likely'] is not None]
        again = state['unsure'] and calls and not refused
        if len(S.CALLS) > before: state['unsure'] = refused and bool(weak or new['missing'] or state['unsure'])  # a remembered bill stays as sure as it was
        same = set(new['missing']) == set(old['missing']) and not (weak and refused) and not again  # a missing source is not a cheaper trip
        if again: parts.append('All services answered again.')
        parts.append(f"{'New total' if changed else 'The total stays'}: about {_rs(s['likely'])}{without}" + (f", {_rs(abs(d))} {'more' if d > 0 else 'less'}" if d and same else '') + '.')
        if refused and new['missing'] and not weak: parts.append('Some services did not answer.')
        if weak: parts.append(('Fewer services answered, so this is less sure: ' if refused else 'Less sure than before: ') + _names(new, weak) + '.')
        if changed: parts.append(f'{len(changed)} of {len(new["lines"])} lines changed, with {calls} new searches.' if calls else f'{len(changed)} of {len(new["lines"])} lines changed' + ('.' if refused else ', and nothing had to be searched again.'))
    if new['budget']:
        f, left = new['budget']['fits'], new['budget']['left']
        parts.append('I cannot say if it fits your budget, because a price is missing.' if f is None else f"It {'would fit' if state['unsure'] else 'fits'} your budget, with {_rs(left)} left{', if these prices hold' if state['unsure'] else ''}." if f else f"It is {_rs(-left)} over your budget.")
    nxt = next(((k, q) for k, q in QUESTIONS if k not in state['told'] and k not in state['asked']), None)
    state['waiting'] = nxt[0] if nxt else None
    if nxt:
        state['asked'].append(nxt[0]); parts.append(nxt[1])
    return dict(text=' '.join(parts), question=state['waiting'], bill=new, changed=changed, calls=calls)


if __name__ == '__main__':
    from .__main__ import show
    st = start(); print('Where do you want to go? (empty line to stop)')
    while (line := input('> ').strip()):
        a = say(st, line)
        if a['bill'] and a['changed'] or (a['bill'] and a['calls']): show(a['bill'])
        print('\n' + a['text'])
