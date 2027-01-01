"""Hotels with the price for exactly the nights of the trip, from Google Hotels through SerpApi on Produck.

Only for a place where the web pages name no hotel with a price near the dates: it takes some seconds, and our pages know more about each hotel. Google does not say if the tax is in its price, so the bill adds the tax: the real price can be lower, not higher for that reason."""
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from . import apps, services as S

TOOL, SECONDS = 'SERPAPI_HOTEL_SEARCH', 12
ASK = (dict(min_price=1500, max_price=7500, rating=8), dict(min_price=900, max_price=3000, rating=8, sort_by='3'), dict(min_price=7500, max_price=20000, rating=8))  # best value, cheapest, comfort; 8 is four stars of five from the guests


def search(stay, go, back, near_to, km):
    """near_to: (latitude, longitude) of the place. km(a, b): the road between two points. A list like hotels.read(), empty when there is no answer."""
    if not apps.ON[0]: return []
    t0, base = time.time(), dict(q=f'hotels in {stay}, India', check_in_date=str(go), check_out_date=str(back), adults=2, currency='INR', gl='in', hl='en')
    left = lambda: SECONDS - (time.time() - t0)
    with ThreadPoolExecutor(6) as pool:
        lists = [[(x['property_token'], x['name']) for x in ((j.result() or {}).get('properties') or []) if x.get('property_token') and x.get('name')] for j in [pool.submit(apps.run, TOOL, {**base, **k}, 7) for k in ASK]]
        names = list(dict.fromkeys(x for i in range(3) for l in lists for x in l[i:i + 1]))[:7]  # the first of each list, then the second
        found = [j.result() for j in [pool.submit(lambda k=k: apps.run(TOOL, {**base, 'property_token': k}, max(1, left())) if left() > 1 else None) for k, _ in names]]
    return [h for h in (read(r, stay, go, back, near_to, km) for r in found) if h]


def read(answer, stay, go, back, near_to=None, km=None):
    """One hotel, or None when its price, its rating or its place is not clear."""
    p = (answer or {}).get('property_details') or {}; name = str(p.get('name') or '').strip()
    night, total, n = (p.get('rate_per_night') or {}).get('extracted_lowest'), (p.get('total_rate') or {}).get('extracted_lowest'), (back - go).days
    at = p.get('gps_coordinates') or {}
    if not name or not isinstance(night, (int, float)) or not isinstance(total, (int, float)) or abs(total - night * n) > .03 * total + n or not p.get('overall_rating'): return None  # two numbers that do not agree are not a price
    if near_to and ('latitude' not in at or km(near_to, (at['latitude'], at['longitude'])) > 40): return None
    nights = f"{n} night{'s' * (n > 1)}"
    url = 'https://www.google.com/travel/search?' + urllib.parse.urlencode(dict(q=f'{name}, {stay}')); S.DATED[url] = answer.get('kept') or time.strftime('%Y-%m-%d')
    return dict(name=name, rs=round(total / n), day=str(go), url=url, quote=f"₹{round(total):,} for {nights}, {go:%-d %B} to {back:%-d %B}", tax=None, rating=round(2 * p['overall_rating'], 1), near={}, on='Google', here=True)
