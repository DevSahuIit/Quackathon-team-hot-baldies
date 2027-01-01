"""Calls to services through Produck. Standard library only. The key never leaves this file."""
import datetime, hashlib, http.client, json, os, re, socket, threading, time, unicodedata, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = 'https://agentic.tryproduck.com/api/v1/'
KEY_FILE = Path('~/.config/agent-secrets/produck_key').expanduser()
CALLS = []  # one entry per call: service, seconds, ok. The page shows it live, the gate counts it.
SAVED = Path(__file__).parent.parent / 'saved'  # stays on this computer, not in the repo
# TRIPBILL=save keeps every good answer. TRIPBILL=saved reads only those and calls nobody. TRIPBILL=mix reads what is kept and asks for the rest. Anything else is live.
_lock, _kept = threading.Lock(), set()


HOST = BASE.split('/')[2]
_addresses = {}  # host: its addresses, the one that worked last comes first


LAST, KEEP_DAYS = Path.home() / '.cache' / 'tripbill' / 'last', 14  # the last good answers of the price services on this computer
REMEMBER = [False]  # the page turns it on. A test never does
DATED = {}  # address of a page: the day its prices are from, 'YYYY-MM-DD'. A page that gives no day is not in here


def remember(name, entry):
    """Keep a good answer, for a day when the service does not answer. A disk that cannot be written is no reason to stop."""
    if not REMEMBER[0]: return
    try: LAST.mkdir(parents=True, exist_ok=True); part = LAST / f'{name}.{os.getpid()}-{threading.get_ident()}'; part.write_text(json.dumps({**entry, 'at': time.strftime('%Y-%m-%d %H:%M')}, ensure_ascii=False)); part.replace(LAST / name)
    except OSError: pass


def last(name):
    """(answer, day) of the newest good answer to exactly this question, at most 14 days old, or (None, None)."""
    best = (None, None)
    for folder in (LAST, SAVED) if REMEMBER[0] else ():
        try: o = json.loads((folder / name).read_text()); day = o['at'][:10]; old = days_old(day)
        except (OSError, ValueError, KeyError, TypeError): continue
        if old is not None and 0 <= old <= KEEP_DAYS and (not best[1] or day > best[1]): best = o['answer'], day
    return best


def days_old(day):
    """Days since this day, or None when there is no day. The services write the day in world time, so tomorrow counts as today."""
    try: return max(0, (datetime.date.today() - datetime.date.fromisoformat(day[:10])).days)
    except (TypeError, ValueError): return None


def fresh(url):
    """How new the prices of this page are, in words. '' when nothing says it."""
    n = days_old(DATED.get(url)); d = n is not None and datetime.date.fromisoformat(DATED[url])
    return '' if n is None else 'price of today' if n == 0 else 'price from yesterday' if n == 1 else f'price from {n} days ago' if n <= KEEP_DAYS else f'page of {d.day} {d:%B}'


def _connect(where, timeout=20, source=None):
    """Produck has two addresses, and one of them can hang while the other answers in 0.1 seconds. So wait 3 seconds, then take the other.
    The address lookup itself can hang for 10 seconds, so it is done once and kept while it works."""
    host, port = where
    known, error = _addresses.get(host), OSError('no address')
    if not known:
        known = _addresses[host] = list(dict.fromkeys(x[4][0] for x in socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM)))
    for ip in [*known, *known]:
        try:
            line = socket.create_connection((ip, port), 3)
        except OSError as e:
            error = e; continue
        line.settimeout(timeout)
        _addresses[host] = [ip, *(x for x in known if x != ip)]
        return line
    _addresses.pop(host, None)
    raise error


class _Connection(http.client.HTTPSConnection):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._create_connection = _connect


class _Handler(urllib.request.HTTPSHandler):
    def https_open(self, request):
        return self.do_open(_Connection, request, context=self._context)


urllib.request.install_opener(urllib.request.build_opener(_Handler))


def warm():
    """Find an address that works before the first question, so that nobody waits for it."""
    for _ in range(3):
        try: _connect((HOST, 443)).close(); break
        except OSError: pass
    else: return False
    from . import find
    find.look('road', .1); find.look('rate', .1); find.look('place', .1); find.look('rate', 15); find.look('place', 15); find.look('road', 15)  # which services are there: asked before the first question, because it takes 3 to 4 seconds
    return True


def mode():
    return os.environ.get('TRIPBILL', 'live')


def no_credits():
    """True when Produck says the account is empty. Held credits come back, an empty account does not."""
    return any(c['status'] == 402 and 'held by pending' not in (c['why'] or '') for c in CALLS)


_few = threading.Semaphore(8)  # Produck holds credits for every open call, so very many at once can run into "out of credits". 8 at once gave no such answer in our live tests; call() waits and tries again if it happens


def key():
    k = os.environ.get('PRODUCK_API_KEY') or (KEY_FILE.read_text().strip() if KEY_FILE.exists() else '')
    if not k:
        raise SystemExit('Set PRODUCK_API_KEY (create one in the Produck dashboard).')
    return k


def call(route, args, timeout=12):
    """Return the answer of the service, or None. Held credits and busy services: wait and try again, but start no new try after 1.3 times the timeout.
    A search normally takes 2 to 6 seconds. On a bad evening of the service, 20 seconds a try made a bill of 69 seconds."""
    body = json.dumps({'route_id': route, **args}).encode()
    file = SAVED / (hashlib.sha256(body).hexdigest()[:20] + '.json')
    if mode() == 'saved' or mode() == 'mix' and file.exists():
        out = json.loads(file.read_text())['answer'] if file.exists() else None
        with _lock:
            CALLS.append(dict(service=route.split(':')[0], seconds=0, ok=out is not None, status=0, why='saved answer' if out is not None else 'not saved'))
        return out
    head = {'Authorization': f'Bearer {key()}', 'Content-Type': 'application/json', 'User-Agent': 'tripbill/0.1'}
    t0, out, status, why = time.time(), None, 0, None
    for wait in (0, 2, 4, 6, 8):
        if time.time() - t0 + wait > 1.3 * timeout:
            break  # a service that hangs must not hold up the whole bill
        time.sleep(wait)
        try:
            with _few, urllib.request.urlopen(urllib.request.Request(BASE + 'call', body, head), timeout=timeout) as r:
                reply = json.loads(r.read())
            status, out = reply.get('status', 200), reply.get('body')
            why = 'reply cut at 50,000 characters, ask for less' if reply.get('body_truncated') else None
        except urllib.error.HTTPError as e:
            status, out, why = e.code, None, e.read(300).decode(errors='replace')
        except (OSError, ValueError):
            status, out = 0, None
        if status not in (0, 429, 502, 503, 504) and not (status == 402 and 'held by pending' in (why or '')):
            break
    good = status == 200 and isinstance(out, (dict, list))
    with _lock:
        CALLS.append(dict(service=route.split(':')[0], seconds=round(time.time() - t0, 1), ok=good, status=status, why=None if good else why))
    if good and mode() in ('save', 'mix') and file.name not in _kept:  # the first answer of a run stays, so the first trip can be shown again exactly
        _kept.add(file.name)
        SAVED.mkdir(exist_ok=True)
        file.write_text(json.dumps(dict(route=route, asked=args, at=time.strftime('%Y-%m-%d %H:%M'), answer=out), ensure_ascii=False))
    if good: remember(file.name, dict(route=route, asked=args, answer=out)); return out
    old, day = last(file.name)
    for x in old.get('results', []) if isinstance(old, dict) and day else (): x['publishedDate'] = x.get('publishedDate') or day
    return old  # better a price of some days ago, with its day, than none


def once(route, args, timeout):
    """One try, for a service that was found while the app runs: a slow or broken one must not hold up the bill. The answer, or None."""
    body = json.dumps({'route_id': route, **args}).encode()
    head = {'Authorization': f'Bearer {key()}', 'Content-Type': 'application/json', 'User-Agent': 'tripbill/0.1'}
    t0, status, out = time.time(), 0, None
    try:
        with _few, urllib.request.urlopen(urllib.request.Request(BASE + 'call', body, head), timeout=timeout) as r: reply = json.loads(r.read())
        status, out = reply.get('status', 200), None if reply.get('body_truncated') else reply.get('body')
    except urllib.error.HTTPError as e: status = e.code
    except (OSError, ValueError): pass
    good = status == 200 and isinstance(out, (dict, list))
    with _lock: CALLS.append(dict(service=route.split(':')[0], seconds=round(time.time() - t0, 1), ok=good, status=status, why=None if good else 'no usable answer'))
    return out if good else None


def _pages(reply, field):
    if reply is None:
        return None  # the search failed, which is not the same as finding nothing
    for x in reply.get('results', []):
        if re.match(r'20\d\d-\d\d-\d\d', x.get('publishedDate') or ''): DATED[x['url']] = x['publishedDate'][:10]
    return [(x['url'], re.sub(r'[ \t\r\n]+', ' ', x.get(field) or '')) for x in reply.get('results', [])]


def exa(query, n=5, chars=6000, domains=None):
    body = {'query': query, 'numResults': n, 'contents': {'text': {'maxCharacters': chars}}}
    if domains:
        body['includeDomains'] = domains
    return _pages(call('exa:post:/search', {'body': body}), 'text')


def asks():
    """May questions about the place go out? Yes when live; on saved prices only with TRIPBILL_ASK=live."""
    return mode() in ('live', 'mix') or os.environ.get('TRIPBILL_ASK') == 'live'


def answer(question):
    """A short answer with the pages behind it, or None. TRIPBILL_ASK=live asks also when the rest runs on saved answers."""
    args = {'body': {'query': question}}
    if not asks(): return call('exa:post:/answer', args, 9)
    for wait in (0, 1, 2):  # a 504 comes back at once and is gone a second later. Without credits we do not wait: the person gets our own list
        time.sleep(wait)
        if out := once('exa:post:/answer', args, 9): return out
        if CALLS[-1]['status'] == 402: break


def tavily(query, n=8, domains=None):
    body = {'query': query, 'max_results': n}
    if domains:
        body['include_domains'] = domains
    return _pages(call('tavily:post:/search', {'body': body}), 'content')


RATES = Path.home() / '.cache' / 'tripbill' / 'rates.json'  # the last good rate of each currency, with its day
RATE_FROM = {}  # currency: day of the rate, only when we had to use an old one


def _last_rate(cur, new=None):
    """Keep a good rate, or give back the last one with its day when it is at most 7 days old. A file that cannot be read or written is no reason to stop."""
    with _lock:
        try: old = json.loads(RATES.read_text())
        except (OSError, ValueError): old = {}
        try:
            if new:
                RATES.parent.mkdir(parents=True, exist_ok=True); part = RATES.with_suffix(f'.{os.getpid()}')
                part.write_text(json.dumps({**old, cur: [new, time.strftime('%Y-%m-%d')]})); part.replace(RATES); return None
            value, day = old[cur]
            if 0 <= time.time() - time.mktime(time.strptime(day, '%Y-%m-%d')) < 8 * 86400 and value > 0: return value, day
        except (OSError, KeyError, TypeError, ValueError): return None


def rate(cur):
    """Rupees for one unit of `cur`, or None. Two services found through Produck must agree. When they do not, or none is found in time:
    Frankfurter, our own choice, because without a rate we would lose every fare in dollars. About 3 seconds for each of the two steps at most."""
    from . import find
    route, args, file = 'frankfurter:get:/rate/{base}/{quote}', {'path_params': {'base': cur, 'quote': 'INR'}}, SAVED / f'rate-{cur}.json'
    if mode() == 'saved' or mode() == 'mix' and file.exists(): return json.loads(file.read_text()) if file.exists() else (call(route, args) or {}).get('rate')
    out = (find.agreed('rate', cur) or {}).get('rate')
    if not out:
        t0 = time.time(); r = once(route, args, 3); out = r.get('rate') if isinstance(r, dict) else None
        find._log('rate', 'Frankfurter', 'fallback' if out else 'failed', f'1 {cur} is {out:.4g} rupees; our own choice, not found through Produck' if out else f'{cur}: no answer', time.time() - t0)
    RATE_FROM.pop(cur, None)
    if out: _last_rate(cur, out)
    else:
        old = _last_rate(cur)
        if old:
            out, RATE_FROM[cur] = old
            find._log('rate', 'Our last good rate', 'fallback', f'1 {cur} was {out:.4g} rupees, from {old[1]}; nobody answered now')
    if out and mode() in ('save', 'mix'): SAVED.mkdir(exist_ok=True); file.write_text(json.dumps(out))
    return out


ROUTERS = ('https://router.project-osrm.org/route/v1/driving/', 'https://routing.openstreetmap.de/routed-car/route/v1/driving/')


def road(a, b, name=''):
    """The way by car between two positions, or None: km on the road, km on a ferry, hours, and the service that said so.
    name: what to call this way in the list of tried services, such as 'Delhi to Mathura'.
    First a service that find.py finds through Produck while the app runs. Only when that gives nothing: OSRM (OpenStreetMap), our own choice,
    free, without a key and the only service here that is not called through Produck. It gets two positions and nothing else."""
    from . import find
    path = f'{a[1]:.3f},{a[0]:.3f};{b[1]:.3f},{b[0]:.3f}?overview=false&steps=true'
    file = SAVED / ('road-' + hashlib.sha256(path.encode()).hexdigest()[:20] + '.json')
    if mode() == 'saved' or mode() == 'mix' and file.exists(): return json.loads(file.read_text()) if file.exists() else None
    out = find.best('road', (a, b), name)
    if out: out.pop('ends', None)
    t0, found = time.time(), out
    for host in ROUTERS if not found else ():
        try:
            with urllib.request.urlopen(urllib.request.Request(host + path, headers={'User-Agent': 'tripbill/0.1'}), timeout=5) as r: reply = json.loads(r.read())
            way = reply['routes'][0]
            if max(w['distance'] for w in reply['waypoints']) > 15000: break  # no road near one of the places
            sea = sum(s['distance'] for leg in way['legs'] for s in leg['steps'] if s['mode'] == 'ferry')
            out = dict(km=max(1, round((way['distance'] - sea) / 1000)), ferry=round(sea / 1000), hours=round(way['duration'] / 3600, 1), service='OpenStreetMap roads'); break
        except (OSError, ValueError, KeyError, IndexError): continue
    if not found: find._log('road', 'OpenStreetMap roads', 'fallback' if out else 'failed', f"{name + ': ' if name else ''}{out['km']} km by road{' and ' + str(out['ferry']) + ' km by ferry' if out['ferry'] else ''}; our own choice, not found through Produck" if out else (name + ': ' if name else '') + 'no answer', time.time() - t0)
    if not found:
        with _lock: CALLS.append(dict(service='osrm', seconds=round(time.time() - t0, 1), ok=out is not None, status=200 if out else 0, why=None if out else 'no answer'))
    if out and mode() in ('save', 'mix'): SAVED.mkdir(exist_ok=True); file.write_text(json.dumps(out))
    return out


def famous(name):
    """A famous place that is not a city: dict(name, what, lat, lon, service), or None. One name can mean something else, so always ask the person.
    First a service found through Produck. When that gives nothing, Wikipedia directly, our own choice: many questions in a short time are refused there."""
    from . import find
    title = urllib.parse.quote(name.strip().replace(' ', '_'), safe=''); file = SAVED / ('place-' + hashlib.sha256(title.lower().encode()).hexdigest()[:20] + '.json')
    if mode() == 'saved' or mode() == 'mix' and file.exists(): return json.loads(file.read_text()) if file.exists() else None
    out = find.best('place', name, name)
    if not out:
        t0, r = time.time(), None
        try:
            with urllib.request.urlopen(urllib.request.Request('https://en.wikipedia.org/api/rest_v1/page/summary/' + title, headers={'User-Agent': 'tripbill/0.1'}), timeout=3) as a: r = json.loads(a.read())
        except (OSError, ValueError): pass
        out = find.read_place(r)
        if out: out['service'] = 'Wikipedia'; find._log('place', 'Wikipedia', 'fallback', f"{name}: {out['name']}; asked directly, not through Produck", time.time() - t0)
    if out and mode() in ('save', 'mix'): SAVED.mkdir(exist_ok=True); file.write_text(json.dumps(out, ensure_ascii=False))
    return out


def locate(place, near=None, country='IN'):
    """(latitude, longitude) of a place in this country, or None. near: many places share a name, so take the one with exactly this name that is closest to here."""
    r = call('open-meteo-geocoding:get:/v1/search', {'query': {'name': place, 'count': '20' if near else '5', 'countryCode': country}}, 4)
    hits = [x for x in (r or {}).get('results', []) if x.get('country_code') == country] if isinstance(r, dict) else []
    if near:
        plain = lambda s: unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
        hits = sorted((x for x in hits if plain(x['name']) == plain(place)), key=lambda x: (x['latitude'] - near[0]) ** 2 + (x['longitude'] - near[1]) ** 2)
    return (hits[0]['latitude'], hits[0]['longitude']) if hits else None
