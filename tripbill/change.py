"""A journey with one change, for two places that no train or bus connects directly: Delhi to Goa by bus over Pune, Jaipur to Manali by train to Chandigarh and then by bus.

Each part has its own fare from a ticket page. Two hours are counted for the change. The times of the two parts are not matched, and the bill says so."""
from concurrent.futures import ThreadPoolExecutor

from . import places, world

HUBS = ('Delhi', 'Mumbai', 'Pune', 'Bengaluru', 'Chennai', 'Hyderabad', 'Kolkata', 'Ahmedabad', 'Jaipur', 'Lucknow', 'Chandigarh', 'Dehradun', 'Nagpur', 'Indore', 'Patna', 'Bhubaneswar', 'Coimbatore', 'Kochi', 'Guwahati', 'Jammu', 'Udaipur', 'Varanasi', 'Visakhapatnam')
WAIT = 2  # hours between the two parts


def hubs(a, b, n=3):
    """The cities where a change makes sense: hardly a detour, and rather near the far end, because the small place is usually there."""
    x, y = places.where(a), places.where(b)
    if not x or not y: return []
    straight, out = max(world.km(x, y), 1), []
    for h in HUBS:
        s = places.where(h)
        if h in (a, b) or not s: continue
        one, two = world.km(x, s), world.km(s, y)
        if min(one, two) < 40 or one + two > 1.45 * straight + 60: continue
        out.append(((one + two) / straight + .5 * min(one, two) / straight, h))
    return [h for _, h in sorted(out)[:n]]


def fare(kind, a, b, direct):
    """Like ground.fare, for the cheapest pair of parts, with via and parts. direct(kind, a, b) is the fare of one part. A bus journey is two buses. A train journey is a train and then a train or a bus, or a bus to the first station."""
    pairs = (('bus', 'bus'),) if kind == 'bus' else ((kind, kind), (kind, 'bus'), ('bus', kind))
    over = hubs(a, b); need = {(k, *leg) for h in over for one, two in pairs for k, leg in ((one, (a, h)), (two, (h, b)))}
    if not need: return None
    with ThreadPoolExecutor(6) as pool: got = dict(zip(need, pool.map(lambda q: direct(*q), need)))
    found = []
    for h in over:
        for one, two in pairs:
            p, q = got[one, a, h], got[two, h, b]
            if p and q: found.append((p['likely'] + q['likely'], h, p, q))
    if not found: return None
    rs, h, p, q = min(found, key=lambda f: f[0])
    word = lambda f: 'bus' if f['kind'] == 'bus' else 'train'
    name = f"Bus, change in {h}" if kind == 'bus' else f"{p['name']} to {h}, then {'bus' if word(q) == 'bus' else 'another train'}" if word(p) == 'train' else f"Bus to {h}, then {q['name'][0].lower() + q['name'][1:] if q['name'][:2] != 'AC' else q['name']}"
    offers = [dict(o, seller=f"{o['seller']}, {x} to {y}") for f, x, y in ((p, a, h), (q, h, b)) for o in f['offers'][:2]]
    return dict(kind=kind, name=name, likely=rs, low=p['low'] + q['low'], high=p['high'] + q['high'], sites=1, hours=p['hours'] + q['hours'] + WAIT if p['hours'] and q['hours'] else None, url=p['url'], via=h,
                quote=f"{a} to {h}: {p['quote']}. {h} to {b}: {q['quote']}", offers=offers, parts=[dict(by=word(f), frm=x, to=y, rs=f['likely'], hours=f['hours'], url=f['url']) for f, x, y in ((p, a, h), (q, h, b))])
