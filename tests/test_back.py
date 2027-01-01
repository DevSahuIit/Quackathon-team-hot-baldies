"""python3 tests/test_back.py : the day of the way back when it stands apart from the day of the way there."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import talk as T
t, today, bad = {'go': D.date(2027, 1, 8), 'back': D.date(2027, 1, 12)}, D.date(2027, 1, 1), 0
for x, want in {'on 20 january, from chennai, back on 21st': '20 1 21 1', '20 january back on 21 january': '20 1 21 1', '20 jan return 23rd': '20 1 23 1', 'leaving 20 january and returning on the 22nd': '20 1 22 1', '20 january to 21st': '20 1 21 1',
                '20 january and back the next day': '20 1 21 1', 'from 28 january, back on 2nd': '28 1 2 2', '30 december, back on 2 january': '30 12 2 1', 'january 20, return january 24 for 2 people': '20 1 24 1', '20 january, home by 25 jan': '20 1 25 1',
                '20 january for 2 nights': '20 1 22 1', '20 january': '20 1 24 1', '20 january, 2 people, back to delhi after': '20 1 24 1', '20 january, return flight for 3 people': '20 1 24 1', '20 january, back by 9 pm': '20 1 24 1', 'back on 15 january': '8 1 15 1',
                '20 january 2 people 30000': '20 1 24 1', '20 to 23 january': '20 1 23 1', '20 to 23 january, 200000': '20 1 23 1', '20 to 23 january 20000': '20 1 23 1', '20 to 23 january 2028': '20 1 23 1', '20 january to 2 february': '20 1 2 2'}.items():
    r = T.read_dates(x, t, today); got = r and ' '.join(f'{d.day} {d.month}' for d in r)
    if got != want: bad += 1; print('FAIL', x, '->', got, 'not', want)
print(bad, 'wrong'); sys.exit(bool(bad))
