"""What the budget buys: the same trip as best value, cheapest, comfort and luxury, each with its real price.

Nothing is searched for this: the pages of the first bill serve the first three. Luxury needs one more search, so it has no price until somebody chooses it."""
from . import bill as B, places

NAMES = {'usual': 'best value', 'saving': 'cheapest', 'comfort': 'comfort', 'luxury': 'luxury'}


def luxury_known(trip):
    """Were the luxury hotels for this place and month already asked for?"""
    return B.luxury_key(trip['near'] or places.STAY.get(trip['to'], trip['to']), trip['go']) in B.MEMO


def guessed(b):
    """The room is only our estimate (no dated price), so it is not in the total: never set such a total beside one with a room."""
    return any(l['id'] == 'room' and l.get('label') == 'assumed' for l in b['lines'])


def choices(make, budget=None):
    """make(style) gives a bill. One row for each kind: style, name, total, plan, fits, over, room, rating, km, same_as, why.
    fits: None without a budget or when a price is missing. The estimates count for it too. same_as: the style of an earlier row that is the same trip."""
    rows, bills = [], {}
    for style, name in NAMES.items():
        row = dict(style=style, name=name, total=None, plan=None, fits=None, over=None, room=None, rating=None, km=None, same_as=None, why='')
        rows.append(row)
        if style == 'luxury' and not luxury_known(bills['usual']['trip']): row['why'] = 'needs one more search'; continue
        b = bills[style] = make(style)
        line = next(l for l in b['lines'] if l['id'] == 'room')
        if b['missing']: row['why'] = 'a price is missing'; continue
        if guessed(b): row['why'] = 'no dated room price found'; continue
        h = next((h for h in b['hotels']['all'] if line['name'].startswith(h['name'] + ', ') and h['url'] == line['source']), None)
        row.update(total=b['total']['likely'], plan=b['plan']['likely'], room=line['name'].rsplit(',', 1)[0], rating=h and h['rating'], km=h and h['away'] and h['away']['km'])
        if budget: row['over'] = max(0, row['total'] + row['plan'] - budget); row['fits'] = not row['over']
        first = rows[0]
        flights = lambda b: [(l['likely'], (l.get('chosen') or {}).get('flight')) for l in b['lines'] if l['id'].startswith('flight')]
        row['same_as'] = next((r['style'] for r in rows[:-1] if r['total'] == row['total'] and r['room'] == row['room'] and flights(bills[r['style']]) == flights(b)), None)
        if row is first or row['same_as'] or first['total'] is None: continue
        d, why = row['total'] - first['total'], []
        if row['room'] != first['room']: why.append(row['room'] + (f", rated {row['rating']:g}" if row['rating'] else '') + (f", {row['km']:g} km from {b['hotels']['sight']}" if row['km'] is not None else ''))
        if flights(b) != flights(bills['usual']): why.append('other flights')
        row['why'] = f"₹{abs(d):,} {'more' if d > 0 else 'less'} than best value" + (': ' + ' and '.join(why) if why else '')
    return rows
