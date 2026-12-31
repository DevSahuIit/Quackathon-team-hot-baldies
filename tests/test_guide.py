"""The free hours of a trip, and dates in everyday words: the sentences of a real traveller. Nothing is searched."""
import datetime as D, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from tripbill import bare, guide, sights

bad = []
def ok(name, good):
    if not good: bad.append(name); print('WRONG', name)
D1 = D.date
now = D1(2027, 1, 1)
for q, want in {'this makar sakranti for weeknd': (14, 17), 'makarsakrant around weeknd': (14, 17), '14 near weeknds': (14, 17), 'around 14': (14, 17), 'around the 22nd': (22, 24), '26 jan side': (23, 26)}.items():
    ok(q, bare.near_day(q, now) == (D1(2027, 1, want[0]), D1(2027, 1, want[1])))
for q in ('i dont care', '3 nights', 'after 2 pm', 'for 5 people', '8 or 12', 'soon', 'manali'): ok(('no day', q), bare.near_day(q, now) is None)

bill = dict(lines=[dict(id='food', likely=1000)])
def ask(*qs, to='Jaipur', find=lambda n, c: sights.where(n, c)):
    st = dict(trip=dict(to=to), bill=bill); return [guide.reply(st, q, find) for q in qs]
a, b, c, d = ask('can we look for travel point i can see ?, i have examm at the college on highway and train return can we enjoy any location in between tim', 'i am free after 2pm on 14 can i enjoy the city?',
                 'what do you recommmend wrt to our location then taxi(cuz nght its expensive)', 'my college is near amber fort')
ok('three places with pictures', all(r and len(r[1]) == 3 and all(p['img'] and p['author'] for p in r[1]) for r in (a, b, c, d)))
ok('the hour stays', 'after 2pm' in b[0] and 'after 2pm' in c[0]); ok('the night taxi', 'no night prices' in c[0]); ok('it asks where you are', 'Where will you be' in a[0] and 'Where will you be' not in d[0])
ok('from the college', d[1][0]['name'] == 'Amber Fort')
one, two = ask('places to visit', 'other places to see'); ok('others are others', not {p['name'] for p in one[1]} & {p['name'] for p in two[1]})
ok('food', '₹1,000' in ask('what about food?')[0][0] and 'own estimate' in ask('what about food?')[0][0])
ok('no list, no invention', ask('what can we see there', to='Kharagpur')[0][1] == [] and 'no list' in ask('what can we see there', to='Kharagpur')[0][0])
for q in ('make it cheaper', 'can we see cheaper options', 'free cancellation?', 'by train', 'see every price', 'one more night', 'i want to see the hotels', 'my dates are fixed', 'how much is food', 'exam on 6 january', 'we are 3 people'): ok(('not for the guide', q), ask(q)[0] is None)
for city in sights.CARDS:
    way, km = guide.spots(city); ok(('close together', city), way is None or len(way) >= 2 and km < 400)
print('guide tests:', 'all passed' if not bad else f'{len(bad)} wrong'); sys.exit(bool(bad))
