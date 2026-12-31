"""python3 tests/test_prices.py : the cheapest seller, a price that is too good, and the usual price of the season. Made-up pages."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import fares as F
bad, n = [], [0]
def ok(name, got, want=True):
    n[0] += 1
    if got != want: bad.append(name); print('FAIL', name, '| wanted', want, '| got', got)
W = D.date.today() + D.timedelta(30)
def page(seller, price, days=range(-20, 21)): return (f'https://www.{seller}.com/flights/delhi-goa', 'Delhi to Goa flights ' + ' '.join(f'{W + D.timedelta(k):%-d %b} ₹{price(k):,}' for k in days))
flat = lambda v, here=None: lambda k: here if k == 0 and here else v
c = F.choose([page('ixigo', flat(8000, 9000)), page('makemytrip', flat(8200, 8300)), page('cleartrip', flat(8500, 9900))], 'Delhi', 'Goa', W, 90)
ok('the cheapest seller counts', (c['likely'], c['low'], c['high'], c['offers'][0]['seller'], 'makemytrip' in c['url'], '8,300' in c['quote']), (8300, 8300, 9900, 'makemytrip.com', True, True))
ok('one row for each seller, cheapest first', [(o['seller'], o['rs']) for o in c['offers']], [('makemytrip.com', 8300), ('ixigo.com', 9000), ('cleartrip.com', 9900)])
s = c['season']; ok('the usual price is the middle of the daily lows', (s['usual'], s['here'], s['days']), (8000, 8300, 41)); ok('a cheaper day close by', (s['near']['rs'], 0 < abs((D.date.fromisoformat(s['near']['day']) - W).days) <= 3), (8000, True))
c = F.choose([page('ixigo', flat(8000, 1999)), page('makemytrip', flat(8200, 8300))], 'Delhi', 'Goa', W, 90)
ok('one seller far below all others and every usual day is not believed', (c['likely'], c['doubt']['rs'], c['doubt']['seller']), (8300, 1999, 'ixigo.com'))
c = F.choose([page('ixigo', flat(8000, 5000)), page('makemytrip', flat(5100, 8300))], 'Delhi', 'Goa', W, 90)
ok('a low price that is usual on this route is believed', (c['likely'], c['doubt']), (5000, None))
c = F.choose([page('ixigo', flat(8000), range(-4, 5))], 'Delhi', 'Goa', W, 90); ok('too few days: nothing is called usual', (c['likely'], c['season']), (8000, None))
c = F.choose([page('ixigo', flat(8000), range(2, 30))], 'Delhi', 'Goa', W, 90); ok('no fare for the day: the nearest day, and it says so', (c['exact'], c['day'], c['season']['here']), (False, str(W + D.timedelta(2)), None))
ok('days far away do not count as this season', F.season([page('ixigo', flat(8000), range(25, 60))], 'Delhi', 'Goa', W), None)
print(f'price tests: {n[0] - len(bad)} of {n[0]} passed'); sys.exit(bool(bad))
