"""python3 tests/test_around.py : other ways to travel and places near the hotel, with made-up answers, offline."""
import datetime as D, os, sys, threading
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
os.environ['TRIPBILL'] = 'saved'
from tripbill import around as A, bill as B, cheaper, ground, services as S, talk as T
bad = []


def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)


TRAIN = [('https://www.ixigo.com/trains/pune-to-jaipur', 'Pune to Jaipur trains SL ₹545 3A ₹1,475 2A ₹2,150 1A ₹6,685 21h 10m')]
BUS = [('https://www.redbus.in/bus-tickets/pune-to-jaipur', 'Pune to Jaipur bus starting from ₹1,509')]
S.exa = lambda q, *a, **k: BUS if ' bus ' in q else TRAIN if 'train ticket' in q else []
S.tavily = lambda *a, **k: []
go = D.date.today() + D.timedelta(40); back = go + D.timedelta(5)
s = T.start(); s['trip'].update({'from': 'Pune', 'to': 'Jaipur', 'go': go, 'back': back, 'people': 2})
ok('without a bill there is nothing to choose', A.ways(s, threading.Lock()) == [] and A.near(s, 'food') == dict(places=[]))
s['bill'] = B.make('Pune', 'Jaipur', go, back, 2)
w = {x['kind']: x for x in A.ways(s, threading.Lock())}
ok('every class of the train, for everybody, there and back', [w[k]['rs'] for k in ('sleeper', 'train', 'second', 'first')] == [2180, 5900, 8600, 26740])
ok('the bus', w['bus']['rs'] == 6036 and w['bus']['icon'] == 'bus')
ok('now: the flight, even without a price', w['plane']['now'] and w['plane']['rs'] is None)
ok('the page behind it', w['train']['page'].startswith('https://www.ixigo.com') and '1,475' in w['train']['quote'])
for kind, name in (('second', '2A'), ('first', '1A'), ('sleeper', 'SL'), ('train', '3A'), ('bus', 'Bus')):  # the words of the button are understood, and the bill follows
    c = T.start(); c['trip'].update(s['trip']); c['bill'] = s['bill']; c['told'] = {'from', 'to', 'dates', 'people'}
    r = T.say(c, w[kind]['say'])
    ok('choosing ' + kind, (r['bill']['trip']['ground'] or {}).get('kind') == kind and name in r['bill']['trip']['ground']['name'])
    ok('then it is the one in the plan: ' + kind, [x['kind'] for x in A.ways(c, threading.Lock()) if x['now']] == [kind])
old = dict(s, trip=dict(s['trip'], elder=True)); ok('no sleeper and no bus for an elder', not {'sleeper', 'bus'} & {x['kind'] for x in A.ways(old, threading.Lock())})

place = lambda n, lat, lon, **k: dict(dict(displayName=dict(text=n), location=dict(latitude=lat, longitude=lon), rating=4.5, userRatingCount=900, businessStatus='OPERATIONAL', googleMapsUri='https://maps.google.com/?cid=1'), **k)
asked = []


def maps(tool, args, seconds=9):
    asked.append(args['textQuery'])
    return dict(places=[place('Good Thali 🍛', 26.92, 75.80), place('Far Away', 37.77, -122.41), place('Closed', 26.92, 75.80, businessStatus='CLOSED_PERMANENTLY'), place('Bad', 26.92, 75.80, rating=3.1), place('Other town', 27.9, 75.8), place('Odd link', 26.921, 75.80, googleMapsUri='javascript:alert(1)'), dict(displayName=dict(text='No place'))])


A.apps.run = maps
n = A.near(s, 'food')
ok('only good, open places that are near', [p['name'] for p in n['places']] == ['Good Thali', 'Odd link'])
ok('a way there', n['places'][0]['route'].startswith('https://www.google.com/maps/dir/?api=1&origin=') and n['places'][0]['km'] < 12)
ok('no strange link', n['places'][1]['url'] is None)
k = len(asked); A.near(s, 'food'); ok('asked once', len(asked) == k)
A.apps.run = lambda *a: None; x = A.near(s, 'shops'); ok('without an answer the map still opens', x['places'] == [] and x['map'].startswith('https://www.google.com/maps/search/?api=1&query='))
ok('no other kinds', A.near(s, '<b>') == dict(places=[]))
print(len(bad), 'wrong'); sys.exit(bool(bad))
