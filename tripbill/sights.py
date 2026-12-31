"""Places to see and dishes for each destination, with free pictures. tools/make_cards.py chose them from Wikivoyage, Wikidata and Wikimedia Commons, and an AI agent corrected them.

They are data in cards.json, so nothing is searched here. The browser loads the pictures itself, after the bill."""
import json
from pathlib import Path
from statistics import median
from . import bill, talk

FILE = Path(__file__).parent / 'cards.json'
CARDS = json.loads(FILE.read_text(encoding='utf-8')) if FILE.exists() else {}


def look(to):
    """{'see': [...], 'eat': [...]}. near: what to send when the person wants to stay there, or None when it is far from the rest or our own reader would not understand the name."""
    d = CARDS.get(to) or {'see': [], 'eat': []}
    spots = [(float(c['lat']), float(c['lon'])) for c in d['see'] if c['lat']]
    mid = tuple(map(median, zip(*spots)))
    def card(c):
        ask = f"A hotel near {c['name']}"
        name = talk.read_near(ask.lower()) if c['lat'] else None
        fee = c['price'] and c['price'].split('.')[0].split(';')[0].strip()  # the first part only, and only when the page was edited lately
        return dict({k: c[k] for k in ('name', 'img', 'file', 'author', 'licence', 'licence_url')}, what=c['what'][:1].upper() + c['what'][1:], near=ask if name and 'cremation' not in c['what'].lower() and where(name, to) and bill.road_km(mid, where(name, to)) <= 40 else None,
                    fee=f"{fee} (Wikivoyage, edited {c['price_seen'][:7]})" if fee and len(fee) < 45 and (c['price_seen'] or '') >= '2025' else None)
    return {k: [card(c) for c in d[k]] for k in ('see', 'eat')}


def _plain(s): return s.lower().removesuffix(' beach')


def where(name, to):
    """(latitude, longitude) of a place on the cards, or None."""
    for c in (CARDS.get(to) or {}).get('see', []):
        if c['lat'] and _plain(c['name']) == _plain(name): return float(c['lat']), float(c['lon'])
