"""python3 tests/test_wants.py : questions for the map and the words for a train class, with made-up answers, offline."""
import datetime as D, os, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
os.environ['TRIPBILL'] = 'saved'
from tripbill import apps, bill as B, services as S, talk as T, wants as W
bad = []


def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)


S.exa = lambda q, *a, **k: [('https://www.ixigo.com/x', 'Pune to Jaipur trains SL ₹545 3A ₹1,475 2A ₹2,150 1A ₹6,685 21h 10m')] if 'train ticket' in q else []
S.tavily = lambda *a, **k: []
go = D.date.today() + D.timedelta(40); back = go + D.timedelta(5)
new = lambda: dict(T.start(), told={'from', 'to', 'dates', 'people'}, bill=bill, trip={**T.start()['trip'], 'from': 'Pune', 'to': 'Jaipur', 'go': go, 'back': back, 'people': 2})
bill = B.make('Pune', 'Jaipur', go, back, 2)
for words, kind in (('ac 2 tier please', 'second'), ('2nd ac', 'second'), ('2A', 'second'), ('go by train first class', 'first'), ('first class train', 'first'), ('sleeper class', 'sleeper'), ('we want 3rd ac', 'train'), ('ac 3 tier', 'train'), ('by 1A train', 'first')):
    g = T.say(new(), words)['bill']['trip']['ground']; ok(words, g and g['kind'] == kind)
for words in ('business class', 'first', 'the second one', 'first class flight', '2 people', '3 nights', 'ac room', 'hotel with ac', '3 star hotel', '1'): ok('not a train: ' + words, W.train(words) is None)
r = T.say(new(), 'is there a train'); ok('the classes with prices', r.get('mode') == 'train' and 'AC 2 tier ₹8,600' in r['text'] and not r['bill']['trip']['ground'])
for words in ('canwe get furthur price reduction in travek', 'is there a way we can get furthur recution in price of travel', 'cheaper transport?'):
    r = T.say(new(), words); ok('cheaper travel: ' + words, r.get('mode') == 'train' and 'Sleeper, no AC ₹2,180' in r['text'])
for words in ('cheaper hotel', 'make it cheaper', 'travel on 9 january', 'we travel with kids', 'travel insurance'): ok('no cheaper travel: ' + words, not W.cheaper_travel(words, None))
ok('more, after a list', W.read(dict(new(), waiting='cheaper'), 'more?') == ('make it cheaper', None) and W.read(new(), 'more?') == (None, None) and W.cheaper_travel('on travel ?', 'cheaper'))
ok('without the map nothing changes', W.read(new(), 'shops near the hotel') == (None, None))

apps.ON[0] = True; asked = []
p = lambda n, lat=26.92, lon=75.80: dict(displayName=dict(text=n), location=dict(latitude=lat, longitude=lon), rating=4.5, userRatingCount=900, businessStatus='OPERATIONAL')
apps.run = lambda tool, args, seconds=9: (asked.append(args.get('textQuery', '')), dict(places=[p('Hawa Mahal')] if 'hawa' in args.get('textQuery', '') else [p('Paris Cafe', 48.8, 2.3)] if 'eiffel' in args.get('textQuery', '') else [p('Good One'), p('Good Two')]))[1]
for words, kind in (('shops near the hotel', 'shops'), ('we love street food where should we go', 'food'), ('cafe with wifi near my hotel', 'own'), ('best places to visit', 'sights'), ('good restaurants nearby?', 'food')):
    r = T.say(new(), words); ok(words, r.get('near') == kind and 'Good One' in r['text'] and not r['changed'])
for words, want in (('any nice tea garden to visit', 'tea garden'), ('where can i buy spices', 'spices'), ('is there a temple nearby', 'temple'), ('where to do scuba diving', 'scuba diving'), ('where can i eat ramen', 'ramen')):
    ok('own words: ' + words, W.own(words) == want); r = T.say(new(), words); ok('a list for it: ' + words, r.get('near') == 'own' and r['list']['places'] and want in asked[-1])
for words in ('is there a cheaper hotel nearby', 'any other dates', 'is there a train to go', 'which places to visit', 'is there a way to go cheaper', 'where do we stay'): ok('not own words: ' + words, W.own(words) is None)
for words, want in (('is there a hostel', 'hostel'), ('rent a bike there', 'bike rental'), ('spa near the hotel', 'spa'), ('kid friendly places', 'kid friendly'), ('toy train ride?', 'toy train')):
    r = T.say(new(), words); ok('the map for: ' + words, r.get('near') == 'own' and want in r['list']['words'])
r = T.say(new(), 'plan my days'); ok('a plan for the days', r.get('near') == 'own' and r['list']['places'][0]['day'] and any(q.get('eat') for q in r['list']['places']))
for words, kind in (('train instead', 'train'), ('by sleeper train', 'sleeper')): ok('the way is changed: ' + words, T.say(new(), words)['bill']['trip']['ground']['kind'] == kind)
for words in ('what about the train?', 'any bus?', 'is there a cab', 'bus or train which is better', 'what is the best way to go there', 'how do we get there'):
    r = T.say(new(), words); ok('a question about the way changes nothing: ' + words, not r['bill']['trip']['ground'] and not r['text'].startswith('I price planes'))
import time
from tripbill import apps as _apps, around as A
[B.MEMO.pop(k) for k in list(B.MEMO) if k[0] == 'near']
held, asks, answer = A._search, S.asks, S.answer
A._search = lambda text, n: []; S.asks = lambda: True; S.answer = lambda q, *a, **k: dict(answer='Live Free Hostel in Tapovan and the Joey hostel near the river are both well rated by travellers.', citations=[dict(url='https://example.com/a')])
r = T.say(new(), 'is there a hostel'); ok('no answer from the map: web pages', 'Live Free' in r['text'] and r['pages'])
r = T.say(new(), 'river rafting?'); ok('anything else is looked up too', 'Live Free' in r['text'] and r['bill'])
S.answer = lambda q, *a, **k: None; _apps.FAILED['google'] = (time.time(), True)
r = T.say(new(), 'is there a hostel'); ok('not reached is not the same as not there', 'cannot reach the map' in r['text'] and 'I find no' not in r['text']); ok('an empty account is not asked again at once', _apps.down('ignav'))
_apps.FAILED.clear(); r = T.say(new(), 'is there a hostel'); ok('looked and not there', 'I find no well rated hostel' in r['text'])
S.answer = lambda q, *a, **k: None; s = new(); s['trip']['to'] = 'Goa'; s['bill'] = {**bill, 'trip': {**bill['trip'], 'to': 'Goa'}}; r = T.say(s, 'plan my days')
ok('without the map the days come from our own list', len(r['list']['places']) > 2 and all(p['day'] and p['route'] for p in r['list']['places']) and 'to eat' not in r['text'])
A._search, S.asks, S.answer = held, asks, answer
d = lambda n: D.date(2027, 1, n)
ok('45 hours for 3 nights is said, with the dates that work', 'no time in Goa' in B.tight(45, d(8), d(11), 'Goa') and '15 January' in B.tight(45, d(8), d(11), 'Goa')); ok('a night on a bus is fine', not B.tight(12, d(8), d(11), 'Manali') and not B.tight(30, d(8), d(20), 'Goa') and not B.tight(None, d(8), d(11), 'Goa'))
from tripbill import change as C
ok('a change is no great detour', C.hubs('Delhi', 'Goa')[:3] and 'Kolkata' not in C.hubs('Delhi', 'Goa'))
leg = lambda k, x, y: dict(kind=k, name='Bus', likely=500, low=400, high=600, hours=8, url='https://www.redbus.in/x', quote='from 500', offers=[dict(seller='redbus.in', rs=500, url='', quote='', day=None)]) if k == 'bus' and 'Pune' in (x, y) else None
f = C.fare('bus', 'Delhi', 'Goa', leg); ok('two buses over Pune', f['via'] == 'Pune' and f['likely'] == 1000 and f['hours'] == 18 and len(f['parts']) == 2); ok('no second part, no journey', C.fare('bus', 'Delhi', 'Goa', lambda k, x, y: leg(k, x, y) if y == 'Pune' else None) is None)
ok('the way first, then who goes', W.tidy('we are 5 with 2 kids, ooty from bangalore 22 to 25 january') == 'to ooty from bangalore 22 to 25 january, we are 5 with 2 kids')
ok('an anniversary is a couple', '2 people' in W.tidy('udaipur for our anniversary 13 to 16 february'))
s = new(); s['waiting'], s['q'] = 'hotel', 'Shall I take it?'; s['pair'] = [dict(name='Some Hotel', rs=9000, rating=8, away=None, day=str(go), url='https://x.y/z')]
r = T.say(s, 'shops near the hotel'); ok('a question is not a yes to the hotel', r.get('near') == 'shops' and not s['trip']['hotel'] and s['waiting'] == 'hotel')
for words in ('hotel near the market', 'make the food cheaper', 'how much is the food', 'remove shopping', 'budget 20000', 'a cheaper room'): ok('not for the map: ' + words, W.read(new(), words) == (None, None))
r = T.say(new(), 'how do we get from the hotel to hawa mahal'); ok('a route', r.get('go', '').startswith('https://www.google.com/maps/dir/?') and 'Hawa Mahal' in r['text'])
ok('a place in another country is no route', W.read(new(), 'how far is the eiffel tower')[1] is None)
ok('not a route: the way there', W.where(new(), 'how do we get to jaipur') is None and W.where(new(), 'how to get there') is None)
ok('a sight for the hotel that only the map knows', T._area('Hawa Something', 'Jaipur'))

B.make = lambda *a, **k: bill  # the budget is asked once
for words in ('comfort', 'morning flight there', 'hmm no idea'):
    s = dict(T.start(), waiting='budget', q='What is your budget?', told={'from', 'to', 'dates', 'people'}, asked=['budget']); s['trip'].update({'from': 'Pune', 'to': 'Jaipur', 'go': go, 'back': back}); r = T.say(s, words)
    ok('the budget is asked once: ' + words, r['bill'] and r['question'] != 'budget')
print(len(bad), 'wrong'); sys.exit(bool(bad))
