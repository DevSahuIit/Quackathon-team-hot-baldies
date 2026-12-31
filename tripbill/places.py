"""Airports we know: city -> codes, other names, position of the first airport, and what the airport is called.

The list below is checked by hand, for India. learn() adds any other place in the world to the same tables, from world.py."""
import re
from . import world

AIR = {
    'Delhi': ('DEL DXN HDO', 'new delhi|new_delhi|new-delhi|delhi'), 'Goa': ('GOI GOX', 'goa'), 'Mumbai': ('BOM NMI', 'navi mumbai|mumbai'),
    'Jaipur': ('JAI', 'jaipur'), 'Srinagar': ('SXR', 'srinagar'), 'Chennai': ('MAA', 'chennai'), 'Kochi': ('COK', 'kochi|cochin'),
    'Kolkata': ('CCU', 'kolkata'), 'Bagdogra': ('IXB', 'bagdogra|siliguri'), 'Bengaluru': ('BLR', 'bengaluru|bangalore'),
    'Varanasi': ('VNS', 'varanasi'), 'Hyderabad': ('HYD', 'hyderabad'), 'Udaipur': ('UDR', 'udaipur'), 'Pune': ('PNQ', 'pune'),
    'Amritsar': ('ATQ', 'amritsar'), 'Ahmedabad': ('AMD', 'ahmedabad'), 'Leh': ('IXL', 'leh'), 'Guwahati': ('GAU', 'guwahati'),
    'Port Blair': ('IXZ', 'port[ _-]blair|sri[ _-]vijaya[ _-]puram'), 'Jammu': ('IXJ', 'jammu'), 'Lucknow': ('LKO', 'lucknow'),
    'Chandigarh': ('IXC', 'chandigarh'), 'Dehradun': ('DED', 'dehradun'), 'Jodhpur': ('JDH', 'jodhpur'), 'Indore': ('IDR', 'indore'),
    'Thiruvananthapuram': ('TRV', 'thiruvananthapuram|trivandrum'), 'Bhubaneswar': ('BBI', 'bhubaneswar'), 'Patna': ('PAT', 'patna'),
    'Nagpur': ('NAG', 'nagpur'), 'Coimbatore': ('CJB', 'coimbatore'), 'Visakhapatnam': ('VTZ', 'visakhapatnam|vizag'),
}
# where the airport is, for the ride to the room
SPOT = {'DEL': (28.556, 77.100), 'DXN': (28.176, 77.610), 'HDO': (28.708, 77.358), 'NMI': (18.990, 73.070), 'GOI': (15.380, 73.831), 'GOX': (15.744, 73.866), 'BOM': (19.090, 72.866), 'JAI': (26.824, 75.812),
        'SXR': (33.987, 74.774), 'MAA': (12.990, 80.169), 'COK': (10.152, 76.402), 'CCU': (22.655, 88.447), 'IXB': (26.681, 88.329),
        'BLR': (13.199, 77.706), 'VNS': (25.452, 82.859), 'HYD': (17.231, 78.430), 'UDR': (24.618, 73.896), 'PNQ': (18.582, 73.920),
        'ATQ': (31.710, 74.797), 'AMD': (23.077, 72.635), 'IXL': (34.136, 77.547), 'GAU': (26.106, 91.586), 'IXZ': (11.641, 92.730),
        'IXJ': (32.689, 74.837), 'LKO': (26.761, 80.889), 'IXC': (30.674, 76.789), 'DED': (30.190, 78.180), 'JDH': (26.251, 73.049),
        'IDR': (22.722, 75.801), 'TRV': (8.482, 76.920), 'BBI': (20.244, 85.818), 'PAT': (25.591, 85.088), 'NAG': (21.092, 79.047),
        'CJB': (11.030, 77.043), 'VTZ': (17.721, 83.224)}
NAME = {'GOI': 'Goa Dabolim (GOI, south)', 'GOX': 'Goa Mopa (GOX, north)', 'DEL': 'Delhi (DEL)', 'DXN': 'Noida (DXN)', 'BOM': 'Mumbai (BOM)', 'NMI': 'Navi Mumbai (NMI)'}
GATE = {'Munnar': 'Kochi', 'Gangtok': 'Bagdogra', 'Darjeeling': 'Bagdogra', 'Gulmarg': 'Srinagar', 'Pahalgam': 'Srinagar', 'Rishikesh': 'Dehradun', 'Mussoorie': 'Dehradun'}
HILLS = {'Darjeeling': (27.033, 88.267), 'Gulmarg': (34.054, 74.382), 'Pahalgam': (34.016, 75.319)}  # too small for the city list
STAY = {'Goa': 'Calangute'}  # the area we price the room and the ride for, when a place is a whole state

FIXED = frozenset({*AIR, *GATE})  # the names a message may use anywhere. Learned names count only where a place is expected: Nice is also a word
LAND, WHERE, NAMES = {}, {}, {}  # learned places: country code, position, all names a hotel page can use
BY = {}  # famous places: the service that gave the position
VERSION = [0]  # goes up when a place is learned, so that the readers in fares.py know the new name


def country(place):
    return LAND.get(place, 'IN')


def level(place):
    """How dear a country is next to India, from the World Bank, and the year. None when it is not known."""
    here, india = world.LAND[country(place)], world.LAND['IN']
    return (here[3] / india[3], here[4]) if here[3] else None


def _words(*names):
    return '|'.join(re.escape(w).replace(r'\ ', '[ _-]') for w in sorted({w for n in names for w in (n.lower(), world.plain(n))} - {''}, key=len, reverse=True))


def _add(city, codes_, words, land, spot):
    AIR[city], LAND[city], WHERE[city] = (' '.join(codes_), words), land, spot
    for c in codes_:
        a = world.PORT[c]
        SPOT.setdefault(c, (a['lat'], a['lon'])); NAME.setdefault(c, f"{a['name'].replace(' International', '').replace(' Airport', '')} ({c})")


def learn(p):
    """Put a place from world.look() into the tables. Returns its name here, or None when no airport with scheduled flights is near."""
    if not p['airports']: return None
    if p['name'] in FIXED and p['code'] == 'IN' and p['name'] in AIR and world.km(p['spot'], SPOT[codes(p['name'])[0]]) < 80: return p['name']  # an old name of a city we know
    name = p['asked'].title() if world.plain(p['asked']) == p['asked'].lower() else p['name']
    if p.get('shared') or name in FIXED or name in WHERE and world.km(WHERE[name], p['spot']) > 60: name += f", {p['region'] if p['code'] == 'US' and p['region'] else p['country']}"  # Birmingham, Alabama
    if p.get('by'): BY[name] = p['by']
    if name in WHERE: return name
    words, NAMES[name] = _words(p['asked'], p['name'], *p.get('names', [])), tuple(dict.fromkeys([name.split(',')[0], world.plain(p['name']), world.plain(p['asked']), *p.get('names', [])]))
    if p['own']: _add(name, p['airports'], words, p['code'], p['spot'])
    else:  # no airport of its own: the city of the nearest big one
        city = next((n for n, v in AIR.items() if p['airports'][0] in v[0].split()), None)
        if not city:
            a = world.PORT[p['airports'][0]]
            city = re.split(r'[(,/]', a['city'] or a['name'])[0].strip()
            if city in AIR: city += f' ({a["code"]})'
            spot = (a['lat'], a['lon'])
            more, own = world.ports(city, spot, a['country'])
            _add(city, more if own else p['airports'], _words(city), p['code'], spot)
        GATE[name], LAND[name], WHERE[name] = city, p['code'], p['spot']
    VERSION[0] += 1
    return name


def where(place):
    """(latitude, longitude) of a place in the tables, or None."""
    if place in WHERE or place in HILLS: return WHERE.get(place) or HILLS[place]
    town = max((c for c in world.cities()[0].get(world.plain(place), []) if c['country_code'] == country(place)), key=lambda c: c['population'], default=None)
    return (town['latitude'], town['longitude']) if town else SPOT[codes(place)[0]] if place in AIR else None


def codes(city):
    return AIR[city][0].split()


def gateway(place):
    city = GATE.get(place, place)
    return city if city in AIR else None
