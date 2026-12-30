"""Writes examples/bill_layout.json: the real format with MADE-UP prices, so the page can be built without calling services."""
import json, sys
from pathlib import Path
root = Path(__file__).parent.parent; sys.path[:0] = [str(root)]
from tripbill import bill, services as S
def pages(q):
    if 'hotel' in q:
        return [('https://www.expedia.co.in/Calangute-Hotels', ' '.join(f'The price is ₹{p:,} ₹{round(p * 1.05):,} total includes taxes & fees {d} Jan - {d + 1} Jan 2027' for d, p in ((8, 4000), (9, 4500), (10, 5000))))]
    a, b, v = ('goa', 'new-delhi', 8000) if q.lower().startswith('goa') else ('new-delhi', 'goa', 8500)
    return [(f'https://www.ixigo.com/{a}-{b}-flights', f'Fri, 08 Jan ₹{v:,} Tue, 12 Jan ₹{v:,}')]
S.exa = lambda q, n=5, chars=0, domains=None: pages(q)
S.tavily = lambda q, n=8, domains=None: pages(q)
S.rate = lambda c: 90.0
S.locate = lambda p: (15.5439, 73.7553)

if __name__ == '__main__':
    b = bill.make('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2, 80000)
    b = dict(warning='LAYOUT ONLY: the found prices here are made up. Never show them as real.', **b)
    (root / 'examples/bill_layout.json').write_text(json.dumps(b, ensure_ascii=False, indent=1))
