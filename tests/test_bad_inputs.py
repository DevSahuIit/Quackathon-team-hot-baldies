"""python3 tests/test_bad_inputs.py : the readers against 55 bad and good inputs, offline."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
import bad_inputs as B
from tripbill import fares as F, rooms as R
T = D.date(2026, 12, 31)
def fare(c):
    w = D.date.fromisoformat(c['day'])
    got = F.exa_table(c['url'], c['text'], c['a'], c['b'], w, B.USD_INR)[0] if 'exa.ai' in c['url'] else F.page_fares(c['url'], c['text'], c['a'], c['b'], w, T)
    v = [x['rs'] for x in got if x['day'] == w]
    return min(v) if v else None
def room(c):
    w = D.date.fromisoformat(c['day'])
    v = [x['rs'] for x in R.dated(c['url'], c['text'], T) if x['day'] == w]
    return v[0] if v else None
if __name__ == '__main__':
    p, n = B.run(fare, room)
    for s in B.SELLERS:
        g = F.summary(s['found']); good = (g['sellers'], g['range']) == (s['sellers'], s['range']); p += good; n += 1
        if not good: print('FAIL', s['name'], g)
    print(p, 'of', n); sys.exit(p != n)
