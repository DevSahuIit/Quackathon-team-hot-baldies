"""What a traveller wants to choose after the price: how to travel, with every class we found, and what is near the hotel.

Both come after the bill, so nobody waits for them, and neither changes it. A way to travel is taken by sending its words, like anything else."""
import datetime as D
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from . import apps, bill as B, cheaper, ground, guide, places, services as S, sights, talk

WAYS = (('plane', None, 'by plane'), ('sleeper', 'Sleeper, no AC', 'by sleeper train'), ('train', 'AC 3 tier', 'by AC train'), ('second', 'AC 2 tier', 'by 2A train'), ('first', 'AC first class', 'by 1A train'), ('bus', 'Bus', 'by bus'), ('road', 'Car with driver', 'by car'))
ICON = {'plane': 'plane', 'bus': 'bus', 'road': 'car'}


def _flight(f):
    """One flight as a person reads it: who, when, from where to where."""
    return dict(airline=f['airline'], flight=f['flight'], leaves=f['leaves'], lands=f['lands'], frm=f['frm'], to=f['to'])


def ways(state, lock):
    """[{kind, icon, name, rs, hours, total, guess, now, say, page, quote, flights}]: rs is for everybody, there and back; total is the whole bill with it."""
    b, t = state.get('bill'), dict(state['trip'])
    if not b: return []
    inland = places.country(t['from']) == places.country(t['to']) == 'IN'
    if inland:  # the searches, outside the lock: they are remembered, and the next message does not have to wait for them
        with ThreadPoolExecutor(3) as pool:
            jobs = [pool.submit(ground.fare, k, t['from'], t['to'], B.memo) for k in ('train', 'bus')] + [pool.submit(B.by_road, t['from'], t['to'], 'road')]
            for j in jobs: j.exception()
    now = 'road' if b['trip']['road'] else (b['trip']['ground'] or {}).get('kind') or 'plane'
    make, out = talk._maker(state, t), []
    for kind, name, say in WAYS:
        if kind != 'plane' and not inland or kind != now and (kind in ('sleeper', 'bus') and t['elder'] or kind == 'plane' and b['trip']['road'] and not t['by'] and B.by_road(t['from'], t['to'])): continue
        try:
            with lock: new = b if kind == now else make(t['style'], by=kind, known=True, hotel=t['hotel'] or cheaper.named(b))
        except ValueError: continue  # nobody gives a fare, or there is no such way
        if kind == 'road' and not new['trip']['road']: continue
        mine = [l for l in new['lines'] if l['id'].startswith(('flight_', 'ride_out_', 'ride_back_', 'road_'))]
        known = mine and all(l['likely'] is not None for l in mine)
        if not known and kind != now: continue
        g = new['trip']['ground'] or {}; l = mine[0]; fit = new.get('fit')
        out.append(dict(kind=kind, icon=ICON.get(kind, 'train'), name=name if not g.get('via') else g['name'], via=g.get('via'), rs=2 * round((300 + new['trip']['road'] * B.KM_CAR[0]) * -(-t['people'] // 4)) if kind == 'road' else sum(x['likely'] for x in mine) if known else None, hours=g.get('hours'), total=new['total']['likely'] if not new['missing'] else None, guess=l['label'] == 'assumed', now=kind == now, say=say,
                        page=l['source'] if str(l['source']).startswith('http') else None, quote=l['quote'], km=new['trip']['road'] or None, flights=[_flight(fit[k]) for k in ('out', 'back')] if kind == 'plane' and fit else []))
    return out


NEAR = {'sights': ('tourist attractions', 80), 'food': ('restaurants for local food', 12), 'cafes': ('cafes', 12), 'shops': ('markets and shops for local things', 25)}


def _search(text, n):
    return [p for p in (apps.run(guide.MAPS, dict(textQuery=text, maxResultCount=n, fieldMask=guide.FIELDS), 6) or {}).get('places') or [] if 'latitude' in (p.get('location') or {}) and (p.get('displayName') or {}).get('text')]


def near(state, kind, own='', most=6, hotel=True):
    """own: words of the person instead of one of our kinds. {from, places, map}: places of one kind near the hotel, with rating, hours on the first day, distance and a link for the route. map: the same search on the map, which always works."""
    b = state.get('bill')
    if not b or kind not in NEAR and not own: return dict(places=[])
    to, (words, reach), h = b['trip']['to'], NEAR.get(kind) or (own, 60), hotel and cheaper.named(b)
    city, land = guide.middle(to), ', India' if places.country(to) == 'IN' else ''
    spot = lambda p: (p['location']['latitude'], p['location']['longitude'])
    base, name = city, to
    if h and city:  # where the hotel is: asked once
        found = B.memo(('hotel spot', to, h['name']), lambda: next(([*spot(p)] for p in _search(f"{h['name']}, {to}{land}", 1) if B.road_km(city, spot(p)) <= 80), None))
        if found: base, name = tuple(found), h['name']
    place = f"{name}, {to}{land}" if name != to else f'{to}{land}'
    link = lambda path, **q: f'https://www.google.com/maps/{path}/?' + urllib.parse.urlencode(dict(api=1, **q))
    out = dict(start=name, places=[], map=link('search', query=f'{words} near {place}'))
    if not base: return out  # without a middle we could not tell a place in another country
    day = D.date.fromisoformat(b['trip']['go'])
    for p in B.memo(('near', own or kind, place), lambda: _search(f'{words} near {place}', 20)) or []:
        km, hours, n = B.road_km(base, spot(p)), guide._open(p, day), p['displayName']['text']
        if km > reach or p.get('businessStatus', 'OPERATIONAL') != 'OPERATIONAL' or p.get('rating', 0) < 3.9 or p.get('userRatingCount', 0) < 40 or h and n == h['name']: continue
        out['places'].append(dict(name=re.sub(r'[^\w\s.,&\'’()/:+!-]', '', n).strip() or n, at=spot(p), rating=p['rating'], votes=p['userRatingCount'], km=km, hours='' if not hours else 'always open' if hours[1] - hours[0] >= 24 else f'{guide._clock(hours[0])} to {guide._clock(hours[1])}',
                                  url=p['googleMapsUri'] if str(p.get('googleMapsUri', '')).startswith('https://maps.google.com/') else None, route=link('dir', origin=place, destination=f"{n}, {to}", travelmode='walking' if km <= 1 else 'driving')))
    if own and h and not out['places'] and name != to: return near(state, kind, own, most, False)  # nothing round the hotel: round the middle of the town
    out['places'] = (out['places'] if own else sorted(out['places'], key=lambda p: .25 * min(p['km'], 20) - p['rating']))[:most]  # a well rated place near by first: four kilometres weigh as much as one star
    return out


def ours(to):
    """The places of our own cards, when the map cannot be asked. They have a position, but no rating and no hours."""
    return [dict(name=c['name'], what=c['what'][:1].upper() + c['what'][1:], at=(float(c['lat']), float(c['lon'])), rating=None, km=None, hours='', url=None,
                 route='https://www.google.com/maps/dir/?' + urllib.parse.urlencode(dict(api=1, destination=f"{c['name']}, {to}"))) for c in (sights.CARDS.get(to) or {}).get('see', []) if c['lat']]
