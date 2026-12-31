"""Any place in the world: which one is meant, its country and currency, and the airports people use for it.

look(name) never picks silently. It returns one of:
  {'kind': 'place', ...}                 one place is clearly meant; 'others' names the ones left out
  {'kind': 'which', 'options': [...]}    several places have this name: ask
  {'kind': 'country', ...}               a country is not a destination we can price: ask for a city
  {'kind': 'region', ...}                a state or province: ask for a city
  {'kind': 'unknown'}                    no place has this name
  {'kind': 'failed'}                     the lookup did not answer, which is not the same as unknown"""
import difflib, functools, gzip, json, math, re, unicodedata
from pathlib import Path
from . import services as S

_data = json.loads((Path(__file__).parent / 'world.json').read_text(encoding='utf-8'))
LAND = _data['countries']  # code: name, currency, capital, price level (United States = 1) and its year
PORTS = [dict(zip(('code', 'name', 'city', 'country', 'lat', 'lon', 'size', 'words'), a)) for a in _data['airports']]
PORT = {a['code']: a for a in PORTS}
# Short names, islands, and famous places that the size of the town does not show. Old names come from GeoNames: name -> (shown as, looked up as, country, region)
ALSO = {'coorg': ('Coorg', 'madikeri', 'IN'), 'manali': ('Manali', 'manali', 'IN', 'Himachal Pradesh'), 'washington': ('Washington', 'washington', 'US', 'District of Columbia'), 'washington dc': ('Washington', 'washington', 'US', 'District of Columbia'), 'barcelona': ('Barcelona', 'barcelona', 'ES'), 'macau': ('Macau', 'macau', 'MO'),
        'tawang': ('Tawang', 'tawang', 'IN'), 'halong': ('Ha Long', 'ha long', 'VN'), 'ha long': ('Ha Long', 'ha long', 'VN'), 'queenstown': ('Queenstown', 'queenstown', 'NZ'), 'mauritius': ('Mauritius', 'port louis', 'MU'), **{k: ('Port Blair',) for k in ('andaman', 'andamans', 'andaman islands', 'andaman and nicobar')}}
SMALL = 20000  # fewer people than this: ask before pricing. Nowhere is a town in Oklahoma, and Bed one in Gujarat
CLEAR = 10  # a name belongs to the biggest place when that has ten times the people of the next one


def plain(s):
    s = unicodedata.normalize('NFKD', s.replace('ı', 'i').replace('ø', 'o').replace('ł', 'l')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


@functools.lru_cache(1)
def cities():
    """(name -> cities, other name -> cities, region -> (country, name, its capital)). GeoNames, prepared by tools/make_cities.py."""
    main, other, region = {}, {}, {}
    for name, land, part, lat, lon, people, kind, names in json.loads(gzip.decompress((Path(__file__).parent / 'cities.json.gz').read_bytes())):
        c = dict(name=name, country_code=land, admin1=part, latitude=lat, longitude=lon, population=people, feature_code=kind)
        main.setdefault(plain(name), []).append(c)
        for n in names: other.setdefault(n, []).append(c)
        if part: region.setdefault(plain(part), {}).setdefault(land, [part, 0, c]); r = region[plain(part)][land]; r[1] += people; r[2] = max(r[2], c, key=lambda x: (x['feature_code'] in ('PPLA', 'PPLC'), x['population']))
    best = {k: max(((land, *v) for land, v in r.items()), key=lambda v: (v[0] == 'IN', v[2])) for k, r in region.items()}
    for short, full in (('kashmir', 'jammu and kashmir'), ('himachal', 'himachal pradesh'), ('andhra', 'andhra pradesh'), ('arunachal', 'arunachal pradesh')): best.setdefault(short, best[full])
    return main, other, best


def spot(name, country):
    """Where the biggest city with this name is, from our own list: for when the map service does not answer."""
    c = max((c for c in cities()[0].get(plain(name), []) if c['country_code'] == country), key=lambda c: c['population'], default=None)
    return (c['latitude'], c['longitude']) if c else None


def towns(name, country, least=40000):
    """The positions of the towns with this name in the country, from our own list. least: a small town far away often only shares its name with a district
    of the place we mean. Dwarka in Gujarat has 38,873 people and is also a part of Delhi, Kurseong near Darjeeling has 46,427."""
    main, other, _ = cities()
    return [(c['latitude'], c['longitude']) for c in main.get(plain(name), []) + other.get(plain(name), []) if c['country_code'] == country and c['population'] >= least]


def km(a, b):
    la, lo, lb, lp = map(math.radians, (*a, *b))
    h = math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lp - lo) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def ports(name, spot, country):
    """(codes, is it the place's own airport). Own: the airport carries the name of the place, with other big ones within 40 km.
    Else the nearest big airport in the same country up to 250 km, with its neighbours, else the nearest smaller one."""
    near = sorted((dict(a, km=km(spot, (a['lat'], a['lon']))) for a in PORTS if a['country'] == country), key=lambda a: a['km'])
    named = re.compile(rf'\b{re.escape(plain(name))}\b')
    called = [a for a in near if a['km'] <= 100 and a['size'] in 'LM' and named.search(plain(f"{a['name']} {a['city']} {a['words']}"))]
    called = called or [a for a in near if a['km'] <= 15 and a['size'] in 'LM']  # Ayodhya: its airport has another name
    if called:
        own = called + [a for a in near if a['km'] <= 40 and a['size'] == 'L' and a not in called]
        return [a['code'] for a in sorted(own, key=lambda a: (a['size'] != 'L', a['km']))], True
    if not near:  # Monaco has none, the next one is in France
        near = sorted((dict(a, km=km(spot, (a['lat'], a['lon']))) for a in PORTS), key=lambda a: a['km'])[:40]
        near = [a for a in near if a['km'] <= 60]  # never far across a border: Kyiv has no flights now, and an airport in Belarus is no answer
    big = [a for a in near if a['size'] == 'L' and a['km'] <= 250]
    if big:
        first = big[0]
        return [a['code'] for a in big if km((first['lat'], first['lon']), (a['lat'], a['lon'])) <= 60], False
    small = [a for a in near if a['size'] in 'MS' and a['km'] <= 250]
    return [a['code'] for a in small[:1]], False


def _place(x, name):
    spot, land = (x['latitude'], x['longitude']), x['country_code']
    codes, own = ports(x['name'], spot, land)
    if not own and plain(name) != plain(x['name']):  # Washington D.C. has the airports of Washington
        more, mine = ports(name, spot, land)
        if mine: codes, own = more, True
    return dict(kind='place', people=x.get('population') or 0, name=x['name'], asked=name, region=x.get('admin1'), code=land, country=LAND[land][0], currency=LAND[land][1], spot=spot, airports=codes, own=own,
                far=round(km(spot, (PORT[codes[0]]['lat'], PORT[codes[0]]['lon']))) if codes else None)


def label(x):
    return ', '.join(dict.fromkeys(p for p in (x['name'], x.get('admin1'), LAND[x['country_code']][0]) if p))


WELL_KNOWN = {'mysore', 'pondicherry', 'allahabad', 'baroda', 'calicut', 'tanjore', 'trichy', 'gurgaon', 'mangalore', 'belgaum', 'hubli', 'benares', 'banaras', 'poona', 'simla', 'ooty',
              'bombay', 'madras', 'calcutta', 'bangalore', 'cochin', 'trivandrum', 'alleppey', 'saigon', 'rangoon', 'kiev', 'peking'}  # old names that everybody still uses: no question needed
KIND = re.compile(r' (?:islands?|national park)$')  # Lombok is found as Lombok Island


def called(x, name):
    """Is this the place's name? Also without the word for what it is."""
    own = plain(x['name'])
    return own == plain(name) or KIND.sub('', own) == KIND.sub('', plain(name))


def from_article(x):
    """A place from its encyclopedia article {name, what, lat, lon, service}, in the shape of an option. The country stands in the description, else it is that of the nearest city."""
    spot, what = (x['lat'], x['lon']), plain(x['what'])
    said = [c for c, v in LAND.items() if re.search(rf'\b{re.escape(plain(v[0]))}\b', what)]
    town = min((c for v in cities()[0].values() for c in v), key=lambda c: (c['latitude'] - spot[0]) ** 2 + ((c['longitude'] - spot[1]) * math.cos(math.radians(spot[0]))) ** 2)
    land = town['country_code'] if town['country_code'] in said or len(said) != 1 else said[0]
    if land not in LAND: return None
    p = _place(dict(name=x['name'], latitude=spot[0], longitude=spot[1], country_code=land, population=0), x['name'])
    return dict({k: v for k, v in p.items() if k != 'kind'}, label=x['name'] + (f" ({x['what']})" if x['what'] else f', {LAND[land][0]}'), by=x.get('service'))


def look(name, country=None, part=None):
    """country: a two-letter code or a name, when the person gave one ("London, Canada"). part: a region ("Paris, Texas")."""
    also, region = (ALSO.get(plain(name)) if not country else None), None
    if also and len(also) > 1:
        shown, search, country, region = (*also, None)[:4]
    else: shown, search = name, name
    if country and country.upper() not in LAND:
        country = next((c for c, v in LAND.items() if plain(v[0]) == plain(country)), None)
    r = S.call('open-meteo-geocoding:get:/v1/search', {'query': {'name': search, 'count': '20', **({'countryCode': country.upper()} if country else {})}}, 5)
    for x in (r.get('results') or [] if isinstance(r, dict) else []): x.setdefault('latitude', 0.0); x.setdefault('longitude', 0.0)  # the service leaves out a zero: places on the equator
    main, other, regions = cities()
    fits = lambda x: (not country or x['country_code'] == country.upper()) and (not part or plain(x.get('admin1') or '') == plain(part))
    if not isinstance(r, dict):
        r = {}  # the service did not answer: the cities we have here still do
        if not any(fits(x) for x in main.get(plain(search), []) + other.get(plain(search), [])): return dict(kind='failed')
    hits = [x for x in r.get('results') or [] if x.get('country_code') in LAND and ((x.get('feature_code') or '')[:3] in ('PPL', 'PCL', 'ISL'))]
    hits += [x for x in main.get(plain(search), []) if (not country or x['country_code'] == country.upper()) and not any(plain(y['name']) == plain(search) and km((x['latitude'], x['longitude']), (y['latitude'], y['longitude'])) < 30 for y in hits)]
    same = [x for x in hits if called(x, search)]
    if not same: same = [x for x in r.get('results') or [] if x.get('country_code') in LAND and x.get('feature_code') in ('PRK', 'MT', 'MTS') and called(x, search)][:3]  # Ranthambore is a park. No people live there, so it is always asked
    if part: same = [x for x in same if fits(x)]
    if also and hits: same = [x for x in hits if not region or x.get('admin1') == region][:1]
    old = max((x for x in other.get(plain(search), []) if fits(x)), key=lambda x: x['population'], default=None)
    words = lambda s: set(plain(s).split())
    if old and not also and plain(search) not in WELL_KNOWN and not (words(search) <= words(old['name']) or words(old['name']) <= words(search)) \
            and max([x.get('population') or 0 for x in same], default=0) * CLEAR <= old['population']:  # Amarnath is a shrine in Kashmir and also an old name of a suburb of Mumbai: ask, do not price
        real = [x for x in r.get('results') or [] if x.get('country_code') in LAND and (x.get('feature_code') or '')[:3] in ('PPL', 'ISL', 'PRK', 'MT') and called(x, search) and km((x['latitude'], x['longitude']), (old['latitude'], old['longitude'])) > 60]
        seen = [x for i, x in enumerate(real) if not any(km((x['latitude'], x['longitude']), (y['latitude'], y['longitude'])) < 60 for y in real[:i]) and x['country_code'] == old['country_code']][:2]
        return dict(kind='which', small=not seen, options=[dict(label=label(x), **{k: v for k, v in _place(x, x['name']).items() if k != 'kind'}) for x in (*seen, old)])
    if old and not also and old['population'] >= CLEAR * max([x.get('population') or 0 for x in same], default=0): same = [old]  # Benares is Varanasi. The name of a much smaller real place does not win
    most = max([x.get('population') or 0 for x in same], default=0)
    area = regions.get(plain(search))
    if area and not any(plain(v[0]) == plain(search) for v in LAND.values()) and not country and not also and most * CLEAR < area[2] and not any(x['country_code'] == area[0] and plain(x.get('admin1') or '') == plain(area[1]) and (x.get('population') or 0) >= 15000 for x in same): return dict(kind='region', name=area[1], code=area[0], country=LAND[area[0]][0], city=area[3]['name'])
    if not same and not part:  # "Ooty" is found as Udhagamandalam: the first answer, but only for a real town, and the name is shown
        same = [x for x in hits[:1] if (x.get('population') or 0) >= 5000 and not plain(x['name']).startswith(plain(name))]
    nation = next((x for x in same if x['feature_code'][:3] == 'PCL'), None)
    if not nation and most < 15000 and not country and not also: nation = next((dict(country_code=c) for c, v in LAND.items() if plain(v[0]) == plain(search)), None)
    if nation and any(x['country_code'] == nation['country_code'] and x['feature_code'][:3] == 'PPL' for x in same): same, nation = [x for x in same if x is not nation], None  # Singapore, Hong Kong, Monaco: the city is the country
    if nation:
        c = nation['country_code']
        return dict(kind='country', code=c, country=LAND[c][0], currency=LAND[c][1], capital=LAND[c][2])
    same.sort(key=lambda x: -(x.get('population') or 0))
    apart = []  # an island and its town, or a city and its centre, are one place
    for x in same:
        if not any(y['country_code'] == x['country_code'] and km((x['latitude'], x['longitude']), (y['latitude'], y['longitude'])) < 60 for y in apart):
            apart.append(x)
    if not apart:
        q = plain(search)
        close = [n for n in main if n[:1] == q[:1] and abs(len(n) - len(q)) <= 2] if len(q) >= 5 else []
        close = difflib.get_close_matches(q, close, 3, .84)
        near_ = [max((c for c in main[n] if not country or c['country_code'] == country.upper()), key=lambda c: (c['country_code'] == 'IN', c['population']), default=None) for n in close]
        near_ = [c for c in near_ if c]
        if near_: return dict(kind='which', spelled=True, options=[dict(label=label(c), **{k: v for k, v in _place(c, c['name']).items() if k != 'kind'}) for c in near_])
        return dict(kind='unknown')
    size = [x.get('population') or 0 for x in apart]
    first = apart[0].get('feature_code') == 'PPLC'  # a capital that is also the biggest: Colombo
    if len(apart) > 1 and not first and size[0] < CLEAR * max(size[1], 1000):
        real = [x for x, n in zip(apart, size) if n * CLEAR >= size[0]][:4]
        if len(real) == 1 and not any(x['country_code'] == 'IN' for x in apart): return dict(kind='which', small=True, options=[dict(label=label(real[0]), **{k: v for k, v in _place(real[0], shown).items() if k != 'kind'})])
        real += [x for x in apart if x['country_code'] == 'IN' and x not in real and size[0] < 20000][:1]; real.sort(key=lambda x: x['country_code'] != 'IN' and size[0] < 20000)
        if len(real) > 1: return dict(kind='which', options=[dict(label=label(x), shared=True, **{k: v for k, v in _place(x, shown).items() if k != 'kind'}) for x in real])
    if old and apart == [old]: shown = old['name']
    home = [x for x in apart[1:] if x['country_code'] == 'IN'] if not country and apart[0]['country_code'] != 'IN' and size[0] < 20000 else []  # Kanha is a village in Mexico, but our travellers are from India: show both
    if home: return dict(kind='which', options=[dict(label=label(x), shared=True, **{k: v for k, v in _place(x, shown).items() if k != 'kind'}) for x in (home[0], apart[0])])
    little = not also and not country and size[0] < SMALL
    if little: return dict(kind='which', small=True, options=[dict(label=label(apart[0]), **{k: v for k, v in _place(apart[0], shown).items() if k != 'kind'})])
    return dict(_place(apart[0], shown), label=label(apart[0]), others=[label(x) for x in apart[1:3] if x.get('population')])
