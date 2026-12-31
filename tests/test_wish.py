"""python3 tests/test_wish.py : flight wishes in the chat, and the best value from price and times. Offline, made-up timetable."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent.parent)]
import test_world as W
from tripbill import fit, talk as T, bill as B
bad, n = [], [0]
def ok(name, got, want=True):
    n[0] += 1
    if got != want: bad.append(name); print('FAIL', name, '| wanted', want, '| got', got)
both = lambda **d: (d, d)
r = lambda s: (lambda w: w and (w.get('out'), w.get('back')))(T.read_wish(s)[0])
for s, want in {'no early morning flight': both(after=8), "i don't want to wake up early": both(after=8), 'a later flight': both(after=8), 'not too late': both(land_by=22, after=5), 'no red eye': both(land_by=22, after=5),
                'evening flight back': ({}, dict(after=17, before=22)), 'morning flight': (dict(after=5, before=12), {}), 'she hates early mornings': both(after=8), 'change it to morning': (dict(after=5, before=12), {}), 'flight back in the evening': ({}, dict(after=17, before=22)), 'morning flight there and evening flight back': (dict(after=5, before=12), dict(after=17, before=22)), 'evening is fine, but no early flight back': (dict(after=17, before=22), dict(after=8, before=22)), 'evening flights are better': both(after=17, before=22), 'leave after 10': both(after=10), 'leave after 10:30 am': both(after=10.5),
                'fly back after 6': ({}, dict(after=18)), 'land before 8 pm': both(land_by=20), 'only indigo': both(airline='IndiGo'), 'not with air india express': both(not_airline='Air India Express'), 'air india': both(airline='Air India')}.items(): ok(s, r(s), want)
for s in ('leave after 10 january', 'back before 5 days', 'goa for 4 people', 'a nice hotel near the beach', 'remove activities', 'we leave on 8 january', 'one night more', 'budget 80000', 'two nights later', 'saturday night in goa', 'cheaper'): ok('no wish: ' + s, T.read_wish(s), (None, s))
ok('direct', T.read_wish('direct flight only')[0].get('direct')); ok('best value is not a place', T.read_wish('best value trip to goa')[1].split(), ['trip', 'to', 'goa'])
m = T.merge_wish
a = m(None, T.read_wish('morning flight')[0]); ok('the last word wins', m(a, T.read_wish('evening flight')[0])['out'], dict(after=17, before=22))
a = m(a, T.read_wish('only indigo')[0]); ok('an airline is added to the times', a['out'], dict(after=5, before=12, airline='IndiGo'))
ok('no objection any more', m(m(None, T.read_wish('not indigo')[0]), T.read_wish('indigo is fine')[0]), None)
TR = dict(go=W.TODAY, back=W.TODAY + D.timedelta(4)); TH = D.date(2026, 12, 31)
for s_, w_ in (('next friday to monday', (8, 11)), ('friday to sunday', (1, 3)), ('this saturday to tuesday', (2, 5))): ok(s_, T.read_dates(s_, TR, TH), tuple(D.date(2027, 1, d) for d in w_))
for s_, w_ in (('go all out', 'luxury'), ('something fancy', 'luxury')): ok(s_, T.read_style(s_), w_)
ok('and stays when the time cannot hold any more', m(a, T.read_wish('leave after 8 pm')[0])['out'], dict(after=20, airline='IndiGo')); ok('any flight clears all', m(a, T.read_wish('any flight is fine')[0]), None)

F = lambda no, l, d, rs=None, air='IndiGo': dict(flight=no, airline=air, leaves=l, lands=d, takes='', frm='DEL', to='GOI', **({'rs': rs, 'quote': f'{no} ${rs}', 'url': 'https://exa.ai/x'} if rs else {}))
R = lambda no, l, d, rs=None: dict(F(no, l, d, rs), frm='GOI', to='DEL')
km = {'GOI': 40}; back = [R('B1', '09:00', '11:30'), R('B2', '18:00', '20:30')]
p = lambda out, style='usual', wish=None, elder=False: fit.pick(dict(out=out, back=back), style, elder, km, wish)
day = [F('A1', '09:00', '11:30', 9000), F('A2', '19:00', '21:30', 8900), F('A3', '03:00', '05:30', 8800)]
ok('100 rupees less do not win against a day', p(day)['out']['flight'], 'A1'); ok('the reason has the numbers', p(day)['out']['why'][0], '₹200 a person more than the cheapest flight, which lands at 05:30')
far = [F('A1', '09:00', '11:30', 15000), F('A2', '19:00', '21:30', 8900)]
x = p(far); ok('6,100 rupees do', x['out']['flight'], 'A2'); ok('and the other side of the trade is offered', (x['sooner']['flight'], x['sooner']['extra'], x['sooner']['hours']), ('A1', 6100, 10))
ok('no price for single flights: no value pick', p([F('A1', '09:00', '11:30')]), None); ok('a saving trip keeps the cheapest fare', p(day, 'saving'), None)
w = dict(out=dict(after=12), back={}); ok('a wish comes first', p(day, 'usual', w)['out']['flight'], 'A2'); ok('also on a saving trip', p(day, 'saving', w)['out']['flight'], 'A2')
x = p(day, 'usual', dict(out=dict(after=20), back={})); ok('nothing fits: the closest one, and it says so', (x['out']['flight'], x['unmet']), ('A2', ['out']))
ok('without a price the bill says it can cost more', 'can cost more' in p(day)['ask'][0])
print(f'wish tests: {n[0] - len(bad)} of {n[0]} passed'); sys.exit(bool(bad))
