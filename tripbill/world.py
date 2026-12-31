"""Any place in the world: which one is meant, its country and currency, and the airports people use for it.

look(name) never picks silently. It returns one of:
  {'kind': 'place', ...}                 one place is clearly meant; 'others' names the ones left out
  {'kind': 'which', 'options': [...]}    several places have this name: ask
  {'kind': 'country', ...}               a country is not a destination we can price: ask for a city
  {'kind': 'unknown'}                    no place has this name
  {'kind': 'failed'}                     the lookup did not answer, which is not the same as unknown"""
import json, math, re, unicodedata
from pathlib import Path
from . import services as S

_data = json.loads((Path(__file__).parent / 'world.json').read_text(encoding='utf-8'))
LAND = _data['countries']  # code: name, currency, capital, price level (United States = 1) and its year
PORTS = [dict(zip(('code', 'name', 'city', 'country', 'lat', 'lon', 'size', 'words'), a)) for a in _data['airports']]
PORT = {a['code']: a for a in PORTS}
CLEAR = 10  # a name belongs to the biggest place when that has ten times the people of the next one


def plain(s):
    s = unicodedata.normalize('NFKD', s.replace('ı', 'i').replace('ø', 'o').replace('ł', 'l')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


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
    if called:
        own = called + [a for a in near if a['km'] <= 40 and a['size'] == 'L' and a not in called]
        return [a['code'] for a in sorted(own, key=lambda a: (a['size'] != 'L', a['km']))], True
    big = [a for a in near if a['size'] == 'L' and a['km'] <= 250]
    if big:
        first = big[0]
        return [a['code'] for a in big if km((first['lat'], first['lon']), (a['lat'], a['lon'])) <= 60], False
    small = [a for a in near if a['size'] in 'MS' and a['km'] <= 250]
    return [a['code'] for a in small[:1]], False


def _place(x, name):
    spot, land = (x['latitude'], x['longitude']), x['country_code']
    codes, own = ports(x['name'], spot, land)
    return dict(kind='place', people=x.get('population') or 0, name=x['name'], asked=name, region=x.get('admin1'), code=land, country=LAND[land][0], currency=LAND[land][1], spot=spot, airports=codes, own=own,
                far=round(km(spot, (PORT[codes[0]]['lat'], PORT[codes[0]]['lon']))) if codes else None)


def label(x):
    return ', '.join(dict.fromkeys(p for p in (x['name'], x.get('admin1'), LAND[x['country_code']][0]) if p))


def look(name, country=None):
    """country: a two-letter code or a name, when the person gave one ("London, Canada")."""
    if country and country.upper() not in LAND:
        country = next((c for c, v in LAND.items() if plain(v[0]) == plain(country)), None)
    r = S.call('open-meteo-geocoding:get:/v1/search', {'query': {'name': name, 'count': '20', **({'countryCode': country.upper()} if country else {})}})
    if not isinstance(r, dict):
        return dict(kind='failed')
    hits = [x for x in r.get('results') or [] if x.get('country_code') in LAND and ((x.get('feature_code') or '')[:3] in ('PPL', 'PCL', 'ISL'))]
    same = [x for x in hits if plain(x['name']) == plain(name)]
    if not same:  # "Ooty" is found as Udhagamandalam: the first answer, but only for a real town, and the name is shown
        same = [x for x in hits[:1] if (x.get('population') or 0) >= 5000 and not plain(x['name']).startswith(plain(name))]
    nation = next((x for x in same if x['feature_code'][:3] == 'PCL'), None)
    if nation and nation['country_code'] != 'SG':
        c = nation['country_code']
        return dict(kind='country', code=c, country=LAND[c][0], currency=LAND[c][1], capital=LAND[c][2])
    same.sort(key=lambda x: -(x.get('population') or 0))
    apart = []  # an island and its town, or a city and its centre, are one place
    for x in same:
        if not any(y['country_code'] == x['country_code'] and km((x['latitude'], x['longitude']), (y['latitude'], y['longitude'])) < 60 for y in apart):
            apart.append(x)
    if not apart:
        return dict(kind='unknown')
    size = [x.get('population') or 0 for x in apart]
    if len(apart) > 1 and size[0] < CLEAR * max(size[1], 1000):
        real = [x for x, n in zip(apart, size) if n * CLEAR >= size[0]][:4]
        return dict(kind='which', options=[dict(label=label(x), shared=True, **{k: v for k, v in _place(x, name).items() if k != 'kind'}) for x in real])
    return dict(_place(apart[0], name), label=label(apart[0]), others=[label(x) for x in apart[1:3] if x.get('population')])
