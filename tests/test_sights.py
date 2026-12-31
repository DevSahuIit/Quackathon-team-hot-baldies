"""python3 tests/test_sights.py : the cards with places and dishes, offline."""
import re, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import places, sights, talk
bad = []
def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)
known = {*places.AIR, *places.GATE}
for to in sights.CARDS:
    r = sights.look(to); ok(f'{to} is a place we can price', to in known); ok(f'{to} has cards', r['see'] and len(r['see']) <= 6 and len(r['eat']) <= 4)
    for c in r['see'] + r['eat']:
        ok(f"{to}, {c['name']}: free licence with a name", re.match(r'CC BY|CC0|Public domain|FAL|PDM|No restrictions', c['licence']) and c['author'].strip() and 'author' not in c['author'].lower())
        ok(f"{to}, {c['name']}: Wikimedia only", re.match(r'https://(?:thumb|upload)\.wikimedia\.org/', c['img']) and c['file'].startswith('https://commons.wikimedia.org/'))
        ok(f"{to}, {c['name']}: a text", c['name'] and c['what'])
        if c.get('near'): ok(f"{to}, {c['name']}: the button is understood", sights.where(talk.read_near(c['near'].lower()), to))
ok('unknown place: no cards, no error', sights.look('Nowhere') == {'see': [], 'eat': []} and sights.look('') == {'see': [], 'eat': []} and sights.where('Baga', 'Nowhere') is None)
ok('a beach is found with and without the word', sights.where('Vagator', 'Goa') == sights.where('Vagator Beach', 'Goa') != None)
ok('no hotel button at a cremation ghat', [c['near'] for c in sights.look('Varanasi')['see'] if 'Manikarnika' in c['name']] == [None])
print('card tests: ' + ('all passed' if not bad else f'{len(bad)} failed')); sys.exit(bool(bad))
