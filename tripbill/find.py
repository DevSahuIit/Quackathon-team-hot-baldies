"""Find a service for a need while the app runs: ask Produck, look at each candidate, try it on the traveller's own question, let code check the answer, keep the one that passed.

No service is named here. A need says what we have, what we want back and how code can tell a wrong answer:
    best('road', ((28.65, 77.23), (27.50, 77.67)))   # {'km': 160, 'ferry': 0, 'hours': 2.5, 'service': 'GraphHopper'} or None
LOG holds what happened to every candidate, also why one was refused. The page can show it."""
import json, math, os, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import services as S

LOG = []            # dict(need, service, state: 'refused' | 'failed' | 'chosen' | 'fallback', why, seconds)
FOUND = {}          # need: (when, routes that our key can call, in the order they are tried)
SECONDS = 7         # for one question, all candidates together, counted when the list of services is there
KEEP = 3600         # after this the services are looked up again
WAIT = 4            # for the list of services, when it is not there yet
PAUSE = 60          # after a search without an answer, the next one waits this long
LISTS = Path.home() / '.cache' / 'tripbill' / 'services.json'  # the last list for each need, for when Produck's search is slow or down
OLD = 7 * 86400      # an older list is not used
_lock, _busy, _down = threading.Lock(), {}, {}


def _ask(goal, provider=None, timeout=6):
    """Produck's own search: services for a goal, or the routes of one service. None when it does not answer."""
    body = json.dumps({'query': goal, **({'provider': provider} if provider else {})}).encode()
    head = {'Authorization': f'Bearer {S.key()}', 'Content-Type': 'application/json', 'User-Agent': 'tripbill/0.1'}
    try:
        with urllib.request.urlopen(urllib.request.Request(S.BASE + 'search', body, head), timeout=timeout) as r: return json.loads(r.read())
    except (OSError, ValueError): return None


def _log(need, service, state, why, seconds=0):
    with _lock:
        LOG[:] = [x for x in LOG if (x['need'], x['service']) != (NEEDS[need]['say'], service)] + [dict(need=NEEDS[need]['say'], service=service, state=state, why=why, seconds=round(seconds, 1))]


def _takes(route):
    """The names a route must get, with their type."""
    return {x['name']: x.get('type') for x in (route.get('card') or {}).get('requiredParams') or []}


def _earlier(need, new=None):
    """Keep a list, or give back (when, the last one). Only the names are kept: every answer is still asked for and checked now."""
    with _lock:
        try: old = json.loads(LISTS.read_text())
        except (OSError, ValueError): old = {}
        try:
            if new:
                LISTS.parent.mkdir(parents=True, exist_ok=True); part = LISTS.with_suffix(f'.{os.getpid()}')
                part.write_text(json.dumps({**old, need: [time.time(), new]})); part.replace(LISTS); return None
            when, routes = old[need]
            if 0 <= time.time() - when < OLD and all(isinstance(r['id'], str) and isinstance(r['name'], str) and isinstance(r['takes'], dict) for r in routes): return when, routes
        except (OSError, KeyError, TypeError, ValueError): return None


def _day(when): return time.strftime('%d %B', time.localtime(when)).lstrip('0')


def used(trip=None, asked=False):
    """The part of LOG that belongs to this trip: a road or a famous place only when the trip has one. asked: we are asking about such a place now."""
    trip = trip or {}
    drop = {NEEDS['road']['say']} - ({NEEDS['road']['say']} if trip.get('way_by') else set()) | {NEEDS['place']['say']} - ({NEEDS['place']['say']} if trip.get('place_by') or asked else set())
    return [x for x in LOG if x['need'] not in drop]


def look(need, wait=WAIT):
    """The routes that could answer, best first. Asked once and kept, because the search takes some seconds."""
    old = FOUND.get(need)
    if old and time.time() - old[0] < KEEP: return old[1]
    with _lock:  # one search at a time: whoever comes meanwhile waits for the same one, but not for long
        job = _busy.get(need)
        if not job or not job.is_alive():
            if time.time() - _down.get(need, 0) < PAUSE: job = None
            else: job = _busy[need] = threading.Thread(target=_safe, args=(need,), daemon=True); job.start()
    if job: job.join(wait)
    return FOUND[need][1] if need in FOUND else (_earlier(need) or (0, []))[1]


def _instead(need):
    old = _earlier(need)
    return f', so we use its list from {_day(old[0])}' if old else ''


def _safe(need):
    try: _look(need)
    except (AttributeError, KeyError, TypeError, RuntimeError):  # a reply in a shape we do not know, or the program ends during the search
        _down[need] = time.time(); _log(need, "Produck's search", 'failed', 'the reply could not be read' + _instead(need))


def _look(need):
    n, listed, usable = NEEDS[need], {}, []
    with ThreadPoolExecutor(6) as pool:
        for reply in pool.map(_ask, n['goals']):
            for p in (reply or {}).get('providers', []): listed.setdefault(p['id'], p.get('name') or p['id'])
        # The same words do not always bring the same routes, so every service is asked with all our goals
        pairs = [(goal, p) for p in listed for goal in n['goals']]
        replies = dict(zip(pairs, pool.map(lambda x: _ask(*x), pairs)))
    for p, name in listed.items():
        mine = [replies[goal, p] for goal in n['goals']]; reply = next((r for r in mine if r), None)
        routes = list({r['routeId']: r for x in mine for r in (x or {}).get('candidates', [])}.values())
        ready = [r for r in routes if r.get('auth_policy') in ('public', 'instant')]
        fit = [r for r in ready if n['fit'](r)]
        if fit: usable += [dict(id=r['routeId'], name=name, takes=_takes(r)) for r in fit[:2]]
        else: _log(need, name, 'refused', 'did not answer' if reply is None else 'needs an account of its own' if routes and not ready else 'cannot take this question')
    if usable: FOUND[need] = (time.time(), usable); _earlier(need, usable)
    else: _down[need] = time.time()  # not kept as an answer: after the pause we ask again
    if not listed: _log(need, "Produck's search", 'failed', 'did not answer or listed nothing' + _instead(need))
    else:
        with _lock: LOG[:] = [x for x in LOG if (x['need'], x['service']) != (n['say'], "Produck's search")]


def _try(n, r, value, left):
    """One candidate: its checked answer, or why not, and the seconds."""
    t1 = time.time(); body = S.once(r['id'], n['args'](value, r['takes']), left)
    answer = n['read'](body) if body is not None else None
    return answer, 'no answer' if body is None else 'the answer has no ' + n['wants'] if answer is None else n['check'](answer, value), time.time() - t1


def agreed(need, value):
    """For a number that no rule can check: ask two services at once and believe them when they are at most 1% apart. Returns the answer of the first,
    or None when nobody answered, when they are further apart, or when the list of services is not there yet: every flight waits for this number, so it must be quick."""
    n, one = NEEDS[need], {}
    for r in look(need, 0): one.setdefault(r['name'], r)  # two services, not two routes of one
    pair = list(one.values())[:2]
    if not pair: return None
    with ThreadPoolExecutor(2) as pool: got = list(pool.map(lambda r: (r['name'], *_try(n, r, value, 3)), pair))
    for name, _, why, took in got:
        if why: _log(need, name, 'failed', f'{value}: {why}', took)
    good = [x for x in got if not x[2]]
    if not good: return None
    (name, a, _, took), said = good[0], n['proof'](good[0][1], value)
    if len(good) == 1: _log(need, name, 'chosen', said + ', only one answered', took)
    else:
        other, b, _, slow = good[1]; same = abs(a['rate'] / b['rate'] - 1) <= .01
        _log(need, name, 'chosen' if same else 'failed', f"{said}, {other} {'agrees' if same else 'says something else, so neither is used'}: {b['rate']:.4g}", took)
        _log(need, other, 'chosen' if same else 'failed', f"{n['proof'](b, value)}, {name} {'agrees' if same else 'says something else, so neither is used'}: {a['rate']:.4g}", slow)
        if not same: return None
    return dict(a, service=name)


def best(need, value, name=''):
    """The first checked answer, with the name of its service, or None. The winner is asked first next time; when it goes wrong, the others get their turn.
    name: what this question is about, for the log."""
    n, about, routes = NEEDS[need], name + ': ' if name else '', list(look(need))
    t0 = time.time()
    for r in routes:
        left = SECONDS - (time.time() - t0)
        if left < 1: break
        answer, why, took = _try(n, r, value, left)
        if why: _log(need, r['name'], 'failed', about + why, took); continue
        _log(need, r['name'], 'chosen', about + n['proof'](answer, value), took)
        with _lock:
            if need in FOUND: when, now = FOUND[need]; FOUND[need] = (when, [r, *(x for x in now if x['id'] != r['id'])])
        return dict(answer, service=r['name'])
    return None


# ---- the way by road between two positions
def _line(text):
    """The points of an encoded line (Google polyline, 5 decimals)."""
    out, at, i = [], [0, 0], 0
    while i < len(text):
        for k in (0, 1):
            shift = value = 0
            while True:
                c = ord(text[i]) - 63; i += 1; value |= (c & 31) << shift; shift += 5
                if c < 32: break
            at[k] += ~(value >> 1) if value & 1 else value >> 1
        out.append((at[0] / 1e5, at[1] / 1e5))
    return out


def _km(a, b):
    la, lo, lb, lp = map(math.radians, (*a, *b))
    return 12742 * math.asin(math.sqrt(math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lp - lo) / 2) ** 2))


def _takes_points(route):
    return route.get('method') == 'GET' and _takes(route) == {'point': 'array'}


def _read_road(body):
    """None when the answer does not say which part is a ferry: a sea must never be priced as a road."""
    try:
        p = body['paths'][0]; pts = _line(p['points']); parts = p['details']['road_environment']
        if not pts or not parts or parts[-1][1] != len(pts) - 1: return None  # a part is missing
        sea = sum(_km(u, v) for a, b, kind in parts if kind == 'ferry' for u, v in zip(pts[a:b], pts[a + 1:b + 1]))
        return dict(km=max(1, round(p['distance'] / 1000 - sea)), ferry=round(sea), hours=round(p['time'] / 3.6e6, 1), ends=(pts[0], pts[-1]))
    except (AttributeError, KeyError, IndexError, TypeError, ValueError): return None


def _check_road(x, ab):
    air, way = _km(*ab), x['km'] + x['ferry']
    if way < .95 * air - 1: return f'{way} km by road is shorter than the straight line, {air:.0f} km'
    if air > 5 and way > 4 * air: return f'{way} km is more than four times the straight line, {air:.0f} km'
    if max(_km(x['ends'][0], ab[0]), _km(x['ends'][1], ab[1])) > 15: return 'no road within 15 km of one of the places'
    if x['hours'] <= 0 or not 5 <= way / x['hours'] <= 130: return f"{way} km in {x['hours']} hours cannot be right"


# ---- what one unit of a currency costs in rupees
PAIR, SYMBOL = {'base', 'quote'}, {'symbol'}  # the two shapes we can fill in: base=USD quote=INR, or symbol=USD/INR


def _fits_rate(route):
    return route.get('method') == 'GET' and set(_takes(route)) in (PAIR, SYMBOL) and 'rate' in route['routeId'].split('/', 1)[-1]


def _args_rate(cur, takes):
    return {'path_params': dict(base=cur, quote='INR')} if set(takes) == PAIR else {'query': dict(symbol=f'{cur}/INR')}


def _read_rate(body):
    try:
        at = body.get('timestamp') or time.mktime(time.strptime(body['date'], '%Y-%m-%d'))
        return dict(rate=float(body['rate']), days=(time.time() - float(at)) / 86400)
    except (AttributeError, KeyError, TypeError, ValueError): return None


def _check_rate(x, cur):
    if not 0 < x['rate'] < 1e6: return f"{x['rate']} rupees cannot be right"
    if x['days'] > 7: return f"the rate is {x['days']:.0f} days old"


# ---- where a famous place is, such as a temple, a lake or a park
def _fits_place(route):
    return route.get('method') == 'GET' and set(_takes(route)) == {'title'} and 'html' not in route['routeId']  # data, not a page


def read_place(body):
    """The main article with this name. None when it has no position (a person, a word) or when it only lists several meanings."""
    try:
        at = body['coordinates']
        return dict(name=body['title'], what=body.get('description') or '', lat=float(at['lat']), lon=float(at['lon'])) if body.get('type') == 'standard' else None
    except (KeyError, TypeError, ValueError): return None


def _check_place(x, name):
    if not (-90 <= x['lat'] <= 90 and -180 <= x['lon'] <= 180) or x['lat'] == x['lon'] == 0: return 'the position cannot be right'


NEEDS = {'place': dict(
    say='position of a famous place', goals=('encyclopedia article about a place', 'encyclopedia'), wants='position',
    fit=_fits_place, args=lambda name, takes: {'path_params': dict(title=name.strip().replace(' ', '_'))}, read=read_place, check=_check_place,
    proof=lambda x, name: x['name'] + (f" ({x['what']})" if x['what'] else '') + f", {x['lat']:.2f}, {x['lon']:.2f}"),
    'rate': dict(
    say='exchange rate between two currencies', goals=('exchange rate between two currencies', 'latest foreign exchange rate'), wants='rate with its date',
    fit=_fits_rate, args=_args_rate, read=_read_rate, check=_check_rate, proof=lambda x, cur: f"1 {cur} is {x['rate']:.4g} rupees"),
    'road': dict(
    say='road distance between two places', goals=('road distance between two places', 'directions by car', 'calculate a route'), wants='road distance that tells road from ferry', fit=_takes_points,
    args=lambda ab, takes: {'query': {'point': [f'{p[0]:.4f},{p[1]:.4f}' for p in ab], 'profile': 'car', 'instructions': 'false', 'details': ['road_environment']}},
    read=_read_road, check=_check_road,
    proof=lambda x, ab: f"{x['km']} km by road" + (f" and {x['ferry']} km by ferry" if x['ferry'] else '') + f", the straight line is {_km(*ab):.0f} km")}
