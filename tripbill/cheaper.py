"""Can the trip be cheaper? Other days, train or bus, another room, a night less, and these together. Asked again, it looks further, without an end.

Every option is a whole new bill, never a sum of savings. The first rounds search only for the train and the bus: other days are priced from the
calendars and hotel lists on the pages we already have. When these are used up, each round searches one more month."""
import datetime as D

from . import bill as B, ground, places

REACH = (2, 4, 7, 10)  # days earlier or later, one step wider each time the person asks again
LEAST = 300  # rupees for the whole trip: less is not worth a question


def whole(b): return b['total']['likely'] + b['plan']['likely']


def saving(old, new):
    """In the total, the big number of the bill. A car is only our estimate and not in it, so against a car the estimates count too."""
    return whole(old) - whole(new) if old['trip'].get('road') and new['trip'].get('ground') else old['total']['likely'] - new['total']['likely']


def flights(b): return sum(l['likely'] or 0 for l in b['lines'] if l['id'].startswith('flight_')) if not {'flight_out', 'flight_back'} & set(b['missing']) else 0


def day(d): return f'{D.date.fromisoformat(str(d)):%-d %B}'


def key(k): return tuple(sorted((x, str(v)) for x, v in k.items()))


def room(b): return next(l for l in b['lines'] if l['id'] == 'room')


def named(b):
    """The hotel in the bill, with its price and page. None when the room is a middle price of many."""
    name = room(b)['name'].rsplit(',', 1)[0]
    return next((h for h in b['hotels']['all'] if h['name'] == name and h['url'] == room(b)['source']), None)


def notes(new, old, now, moved):
    """What the person gives up or must know: all of it for the page, and the short form for the reply."""
    out, g, r = [], new['trip'].get('ground'), room(new)
    brief = []
    if g and moved['by']:
        brief.append(f"about {g['hours']} hours each way" if g['hours'] else 'the page does not say how long it takes')
        out.append(brief[0] + ', fare without a date')
        if old['trip'].get('road'): x = 'compared with our own estimate for the car'; out.append(x); brief.append(x)
        if g['hours'] and g['hours'] >= 18: out.append('about a day of travel each way, so leave a day earlier or lose it from the stay'); brief[0] += ', a day of travel'
        elif g['hours'] and g['hours'] >= 8: out.append('overnight it takes one night of the stay, unless you leave the evening before')
    if r['name'].rsplit(',', 1)[0] != room(old)['name'].rsplit(',', 1)[0]:
        h = next((h for h in new['hotels']['all'] if r['name'].startswith(h['name'] + ', ')), None)
        x = 'the middle price of cheap rooms, no hotel named' if not h else r['name'].rsplit(',', 1)[0] + (f", rated {h['rating']:g}" if h and h['rating'] else '')
        out.append(x); brief.append(x)
    if r['nearby'] and r['nearby'][:2] == '20' and r['nearby'] != room(old)['nearby']: x = f"room price of {day(r['nearby'])}"; out.append(x); brief.append(x)
    return '; '.join(out), '; '.join(brief)


def label(k, t):
    w = []
    if 'go' in k:
        n, was = (k['back'] - k['go']).days, (t['back'] - t['go']).days
        w.append(f"{day(k['go'])} to {day(k['back'])}" + (f", {n} night{'s' if n > 1 else ''} and not {was}" if n != was else ''))
    if 'by' in k: w.append({'train': 'AC train', 'sleeper': 'sleeper train without AC', 'bus': 'bus'}[k['by']])
    if 'style' in k: w.append('a cheaper room')
    return ' + '.join(w)


def look(make, t, now, today, seen=(), step=0, missed=None, keep=(), must=None):
    """Options that cost less than the bill now, the largest saving first: label, say, total, saves, note, apply.
    make(style, **k) gives a bill. seen: options that were shown before. step: how often the person asked. missed: gets the ways to travel that no page has a fare for."""
    seen, reach = set(seen), REACH[min(step, len(REACH) - 1)]
    style, bills = t['style'], {}
    stays = t['hotel'] or named(now)  # other days or another way there keep the hotel, so that each saving is its own
    base = whole(now)

    def price(**k):
        if key(k) not in bills:
            try: b = make(k.get('style', style), known=True, **{x: v for x, v in {'hotel': None if 'style' in k else stays, **k}.items() if x != 'style'})
            except ValueError:
                b = None
                if missed is not None and set(k) == {'by'} and k['by'] != 'sleeper': missed.append(k['by'])
            whole_ = b and not b['missing'] and room(b)['label'] == 'calculated' and ('style' in k or room(b)['name'].rsplit(',', 1)[0] == room(now)['name'].rsplit(',', 1)[0])
            bills[key(k)] = b if whole_ else None  # a hole in the bill is no saving, and another hotel must be named as one
        return bills[key(k)]

    def best(tries):
        ok = [(whole(b), k) for k in tries if (b := price(**k)) and base - whole(b) >= LEAST and saving(now, b) > 0]
        return min(ok, key=lambda x: x[0])[1] if ok else None
    if now['missing']: return []
    nights, ways = (t['back'] - t['go']).days, []
    move = lambda a, b: dict(go=t['go'] + D.timedelta(a), back=t['back'] + D.timedelta(b))
    span = range(-reach, reach + 1)
    days = [move(i, i) for i in span if i and t['go'] + D.timedelta(i) > today]
    if not now['trip'].get('road'): ways.append(best([k for k in days if key(k) not in seen]))  # by road every day costs the same
    ride = [dict(by=x) for x in ('train', 'sleeper', 'bus') if t['by'] != x and places.country(t['from']) == places.country(t['to']) == 'IN' and not t['elder']]
    if t['by'] in ('sleeper', 'bus'): ride = [k for k in ride if k['by'] != 'train']
    for k in ride: ways.append(best([k]))
    if style != 'saving' and not t['near']: ways.append(best([dict(style='saving')]))
    if nights > (2 if ((now['trip'].get('ground') or {}).get('hours') or 0) >= 12 else 1): ways.append(best([move(1, 0), move(0, -1)]))
    fixed = lambda w: 'gentle' in keep and w.get('by') in ('sleeper', 'bus') or must and 'go' in w and not w['go'] < must <= w['back'] - D.timedelta(t['back'] > must) or 'go' in w and 'dates' in keep or 'by' in w and 'way' in keep or 'style' in w and 'room' in keep or 'go' in w and 'nights' in keep and (w['back'] - w['go']).days != nights
    ways = [w for w in ways if w and not fixed(w)]  # keep: what must stay for the person
    pick = lambda name: min((w for w in ways if name in w), key=lambda w: whole(price(**w)), default={})
    same = lambda w: 'go' not in w or (w['back'] - w['go']).days == nights
    calm = min((w for w in ways if 'by' in w and w['by'] != 'sleeper'), key=lambda w: whole(price(**w)), default={})
    parts = [min((w for w in ways if 'go' in w and same(w)), key=lambda w: whole(price(**w)), default={}), calm, pick('style')]
    together = {k: v for part in parts for k, v in part.items()}
    for part in parts:  # every part must save something of its own: a bus costs the same on all days
        rest = {k: v for k, v in together.items() if k not in part}
        if part and rest and (b := price(**rest)) and (not (a := price(**together)) or whole(b) - whole(a) < LEAST): together = rest
    fresh = [w for w in ways if key(w) not in seen]
    fresh.sort(key=lambda w: whole(price(**w)))
    if len(together) > ('go' in together) + 1 and key(together) not in seen and price(**together) and whole(price(**together)) < min(whole(price(**w)) for w in ways): fresh = [together] + fresh
    kind = lambda w: 'together' if len(w) > ('go' in w) + 1 else 'ride' if 'by' in w else 'room' if 'style' in w else 'days' if same(w) else 'shorter'
    first = {}  # one of each kind in a round, so that no kind pushes the others out. A sleeper without AC comes last
    for w in sorted(fresh, key=lambda w: (w.get('by') == 'sleeper', whole(price(**w)))): first.setdefault(kind(w), w)
    out = []
    for k in sorted(first.values(), key=lambda w: whole(price(**w)))[:5]:
        b = price(**k); note, brief = notes(b, now, t, {x: x in k for x in ('go', 'by', 'style')})
        out.append(dict(label=label(k, t), say='Take ' + label(k, t).split(', ')[0].replace(' + ', ' and '), total=b['total']['likely'], saves=saving(now, b), note=note, brief=brief, apply=k, hotel=named(b)))
    return out


def closest(make, t, now, today, budget, keep=(), missed=None, must=None, gentle=False):
    """The plan that comes closest to the budget, and what the person gives up for it, step by step with what each step saves. None when nothing saves.
    keep: what must stay, from dates, nights, way, room. must: a day they have to be there, so they arrive a day before it at the latest.
    gentle: an older person or a family travels, so no bus and no train without AC. The plan with the least to give up wins among those that fit, else the one that costs the least."""
    nights, bills, stays = (t['back'] - t['go']).days, {}, t['hotel'] or named(now)

    def price(k):
        if key(k) not in bills:
            try: b = make(k.get('style', t['style']), known=True, **{'hotel': None if 'style' in k else stays, **{x: v for x, v in k.items() if x != 'style'}})
            except ValueError:
                b = None
                if missed is not None and k['by'] != 'sleeper' and k['by'] not in missed: missed.append(k['by'])
            bills[key(k)] = b if b and not b['missing'] and room(b)['label'] == 'calculated' else None
        return bills[key(k)]
    if now['missing']: return None
    rides = [None] + [x for x in (('train',) if gentle else ('train', 'sleeper', 'bus')) if 'way' not in keep and x != t['by'] and places.country(t['from']) == places.country(t['to']) == 'IN' and price(dict(by=x))]
    styles = [None] + (['saving'] if t['style'] != 'saving' and not t['near'] and 'room' not in keep else [])
    stay = sorted({nights, *(() if {'nights', 'dates'} & set(keep) else (max(1, nights - 1), max(1, nights // 2), 1))}, reverse=True)
    build = lambda by, style, n, move: {**({'by': by} if by else {}), **({'style': style} if style else {}), **({'go': t['go'] + D.timedelta(move), 'back': t['go'] + D.timedelta(move + n)} if n != nights or move else {})}
    there = lambda n, i: not must or t['go'] + D.timedelta(i) < must <= t['go'] + D.timedelta(i + n - (t['back'] > must))  # and nobody has to leave on that very day
    best = {}
    for n in stay:  # the best days for a flight, once for each length, unless the flights alone cost more than the budget and there is a train. By road every day costs the same
        full = n != nights and price(build(None, styles[-1], nights, best[nights]))
        moves = [] if 'dates' in keep or now['trip'].get('road') or full and len(rides) > 1 and flights(full) > budget else [i for i in range(-REACH[-1], REACH[-1] + 1) if t['go'] + D.timedelta(i) > today and there(n, i)]
        ok = [(whole(b), abs(i), i) for i in moves if (b := price(build(None, styles[-1], n, i)))]
        best[n] = min(ok)[2] if ok else (must - t['go']).days - 1 if must and not there(n, 0) else 0
    weigh = lambda by, style, n, move: {None: 0, 'train': 2, 'bus': 3, 'sleeper': 4}[by] + bool(style) + 2 * (nights - n) + bool(move)
    far = lambda b: (b['trip'].get('ground') or {}).get('hours') or 0  # nobody sits a day in a train for one night
    plans = [(weigh(*p), p, b) for p in {(by, style, n, i) for by in rides for style in styles for n in stay for i in ({0, best[n]} if not by or not there(n, 0) else {0})} if there(p[2], p[3]) and (b := price(build(*p))) and whole(b) <= whole(now) - LEAST and b['total']['likely'] < now['total']['likely'] and (p[2] >= min(nights, 2 if far(b) >= 12 else 1))]
    if not plans: return None
    level = lambda b: 0 if whole(b) <= budget else 1 if b['total']['likely'] <= budget else 2
    top = min(level(b) for *_, b in plans)
    # out of reach: the cheapest, but nothing is given up for less than LEAST rupees a point
    _, (by, style, n, move), b = min((p for p in plans if level(p[2]) == top), key=lambda p: (p[0], whole(p[2])) if top < 2 else (whole(p[2]) + LEAST * p[0], p[0]))
    gives, done, was = [], (None, None, nights, 0), now
    for part, step in (('way', (by, None, nights, 0)), ('room', (by, style, nights, 0)), ('nights', (by, style, n, 0)), ('dates', (by, style, n, move))):
        if step == done: continue
        new = b if step == (by, style, n, move) else price(build(*step))
        if new is None: continue
        go = t['go'] + D.timedelta(move)
        what = {'way': {'train': 'AC train', 'sleeper': 'Sleeper train, no AC', 'bus': 'Bus'}.get(by, '') + ' and no flight' * (not now['trip'].get('road')), 'room': 'A cheaper room', 'nights': f"{n} night{'s' * (n > 1)}, not {nights}", 'dates': f'{day(go)} to {day(go + D.timedelta(n))}, not {day(t["go"])} to {day(t["back"])}'}[part]
        cut, more = was['total']['likely'] - new['total']['likely'], ''
        if part == 'way': more = (f"about {far(new)} hours each way" + (', so leave a day earlier' if far(new) >= 18 else ', mostly at night' if far(new) >= 8 else '')) if far(new) else 'no page says how long it takes'
        if part == 'room': what, more = (what, room(new)['name'].rsplit(',', 1)[0]) if cut else ('Simple food and shared rides', '')
        gives.append(dict(part=part, what=what, more=more, saves=cut, guess=was['plan']['likely'] - new['plan']['likely'])); done, was = step, new
    other, whole_stay = None, [p for p in plans if p[1][2] == nights]
    if n < nights and whole_stay:  # fewer nights reach the budget, but a long way for a short stay may not be worth it: the full stay stands next to it
        _, p2, b2 = min(whole_stay, key=lambda p: (whole(p[2]), p[0])); k2 = build(*p2); note, brief = notes(b2, now, t, {x: x in k2 for x in ('go', 'by', 'style')})
        other = dict(label=label(k2, t), say=f'Stay all {nights} nights', total=b2['total']['likely'], saves=saving(now, b2), note=note, brief=brief, apply=k2, hotel=named(b2), over=max(0, b2['total']['likely'] - budget))
    k = build(by, style, n, move); note, brief = notes(b, now, t, {x: x in k for x in ('go', 'by', 'style')})
    return dict(label=label(k, t), say='Take this plan', total=b['total']['likely'], saves=saving(now, b), note=note, brief=brief, apply=k, hotel=named(b), gives=gives, level=top, plan=b['plan']['likely'], other=other)


def month(make, t, now, rounds):
    """One more month, with a real search: the same weekdays, 4 weeks later for each round."""
    k = {x: t[x] + D.timedelta(28 * rounds) for x in ('go', 'back')}
    try: b = make(t['style'], hotel=None, **k)
    except ValueError: return k, None
    return k, b
