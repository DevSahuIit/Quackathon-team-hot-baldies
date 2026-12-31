"""python3 tests/test_bare.py : short answers to our questions, offline, before any search."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import services as S, talk as T, bare
S.rate, bad, n = lambda c: 90.0, [], 0
NOW = D.date(2026, 12, 31)


def after(*lines):
    st = T.start(NOW); st['first'] = True
    for x in lines: r = T.say(st, x)
    return st['trip'], r


def ok(name, x):
    global n; n += 1
    if not x: bad.append(name); print('FAIL', name)


for x, city in (('blr', 'Bengaluru'), ('dilli', 'Delhi'), ('bombay', 'Mumbai'), ('i live in pune', 'Pune'), ('BLR', 'Bengaluru')):
    t, r = after('Goa', x); ok(('from', x), t['from'] == city and r['question'] == 'dates')
t, r = after('Goa', 'anywhere'); ok('no city: a short hint', r['question'] == 'from' and len(r['text']) < 110)
for x, a, b in (('tomorrow', (2027, 1, 1), None), ('tomorrow for 3 nights', (2027, 1, 1), (2027, 1, 4)), ('a week from 10 jan', (2027, 1, 10), (2027, 1, 17)), ('5 days from 10 jan', (2027, 1, 10), (2027, 1, 14)),
                ('republic day weekend', (2027, 1, 23), (2027, 1, 26)), ('4-8 jan', (2027, 1, 4), (2027, 1, 8)), ('jan 4th till 8th', (2027, 1, 4), (2027, 1, 8)), ('flexible', None, None)):
    t, r = after('Goa', 'Delhi', x); ok(('dates', x), r['question'] == 'people' and (not a or t['go'] == D.date(*a)) and (not b or t['back'] == D.date(*b)))
t, r = after('Goa', 'Delhi', 'in february'); ok('a month: which days?', r['question'] == 'dates' and r['month'] == 2 and 'February' in r['text'])
t, r = after('Goa', 'Delhi', 'in february', '5 to 8 february'); ok('and then the days', r['question'] == 'people' and t['go'] == D.date(2027, 2, 5))
for x, k in (('us two', 2), ('both of us', 2), ('me and 3 friends', 4), ('solo', 1), ('5 of us', 5), ('parents and me', 3)):
    t, r = after('Goa', 'Delhi', '4 to 8 jan', x); ok(('people', x), r['question'] == 'budget' and t['people'] == k)
for x, want in (('2l', '2 lakh'), ('2 lac', '2 lakh'), ('500 dollars', '45000'), ('$1.5k', '135000'), ('40000', '40000'), ('cheap', 'no budget, cheapest'), ('as low as possible', 'no budget, cheapest')): ok(('budget', x), bare.write('budget', x, NOW, S.rate)[0] == want)
ok('every holiday gives days with the holiday in them', all((lambda s: s[0] <= d <= s[1])(bare.around(d)) for d in (NOW + D.timedelta(i) for i in range(14))))
print(f'bare tests: {n - len(bad)} of {n} passed'); sys.exit(bool(bad))
