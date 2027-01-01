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
sent = []
def fake(q): sent.append(q); return dict(answer=ANSWER, citations=[dict(url='https://www.example.org/a'), dict(url='https://exa.ai/x'), dict(url='http://plain.example/')])
guide.S.answer = fake
trip = {'to': 'Jaipur', 'from': 'Agra', 'go': D1(2027, 1, 14), 'back': D1(2027, 1, 15), 'people': 1, 'budget': 98765}
ANSWER = 'Go to Masala Chowk [1] near Albert Hall. Hawa Mahal is close to it ([a](https://b.example)). It closes at 5 pm.'
r = guide.web(dict(trip=trip), 'what about food?')
ok('the web answer names its pages and has no marks', r and r[0].startswith('Go to Masala Chowk near') and '[' not in r[0] and r[1] == [dict(name='example.org', url='https://www.example.org/a')] and [p['name'] for p in r[2]] == ['Hawa Mahal'])
ok('the budget is not sent', '98' not in sent[0] and 'Jaipur' in sent[0])
ANSWER = 'OTHER.'; ok('no answer about something else', guide.web(dict(trip=trip), 'who won the match') is None)
for q in ('is it cold there?', 'what about food', 'is taxi safe at night', 'any festival then?', 'which market is good for shopping'): ok(('about the place', q), guide.about(q))
for q in ('make it cheaper', 'another hotel', 'we are a party of 5', 'open the bill', 'by bus', 'is the hotel safe?', 'my budget is 20k', 'when is the flight'): ok(('about the bill', q), not guide.about(q))
def spot(name, lat, lon, opens, closes, **k):
    return dict(dict(displayName=dict(text=name), location=dict(latitude=lat, longitude=lon), rating=4.5, userRatingCount=5000, businessStatus='OPERATIONAL', googleMapsUri='https://maps.google.com/?cid=1',
                     regularOpeningHours=dict(periods=[dict(open=dict(day=d, hour=opens, minute=0), close=dict(day=d, hour=int(closes), minute=int(closes % 1 * 60))) for d in range(7) if d not in k.get('shut', ())])), **{a: b for a, b in k.items() if a != 'shut'})
MAP = [spot('Hawa Mahal', 26.924, 75.8267, 9, 18.5), spot('The City Palace', 26.9258, 75.8237, 9, 19.5), spot('Albert Hall', 26.9118, 75.8195, 9, 17), spot('Shut Thursday', 26.925, 75.825, 9, 20, shut=(4,)),
       spot('Morning Only', 26.925, 75.825, 6, 12), spot('Far Fort', 27.3, 75.1, 9, 23), spot('Closed For Good', 26.925, 75.825, 9, 20, businessStatus='CLOSED_PERMANENTLY'), spot('Poor Place', 26.925, 75.825, 9, 20, rating=3.1)]
calls = []
def run(tool, args, seconds): calls.append(args['textQuery']); return dict(places=MAP)
st = dict(trip=trip); r = guide.maps(st, 'i am free after 2pm on 14 can i enjoy the city?', run)
ok('open when the person is free, the first to close comes first', r and [p['name'] for p in r[1]] == ['Albert Hall', 'Hawa Mahal', 'The City Palace'] and 'open until 5 pm' in r[0] and 'open until 6:30 pm' in r[0] and [p['name'] for p in r[2]][:1] == ['Hawa Mahal'])
ok('near the college', guide.maps(st, 'my college is near sitapura, what can i see', run) and calls[-1] == 'tourist attractions near Sitapura, Jaipur, India')
ok('near my hotel', guide.about('my hotel is near calangute, what can i see there') and not guide.about('a hotel near calangute') and guide.maps(st, 'my hotel is near calangute, what can i see there', run) and 'near Calangute' in calls[-1])
ok('others are others on the map too', guide.maps(st, 'other places to see', run) is None)
MAP += [spot('Fork', 37.79, -122.4, 9, 21), spot('Wayfare Tavern', 37.79, -122.4, 9, 22)]
ok('no place from another country', not any(p['name'] in ('Fork', 'Wayfare Tavern') for p in guide.maps(dict(trip=trip), 'places to see', run)[1]) and guide.maps(dict(trip=trip), 'places to see', lambda *a: dict(places=MAP[-2:])) is None)
ok('food is for the web', guide.maps(dict(trip=trip), 'what about food?', run) is None)
ok('no map, no answer', guide.maps(dict(trip=trip), 'places to see', lambda *a: None) is None and guide.maps(dict(trip=trip), 'is it cold?', run) is None)
ok('hours', [guide._hour(q) for q in ('2pm', '12 am', '2:30 pm', 'noon')] == [14, 0, 14.5, 12] and guide._clock(24.5) == '12:30 am')
print('guide tests:', 'all passed' if not bad else f'{len(bad)} wrong'); sys.exit(bool(bad))
