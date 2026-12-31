"""python3 tests/test_say_more.py : who travels, days that do not exist, and questions about the bill. Made-up services, offline."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent.parent / 'examples')]
import make_layout
from tripbill import bill, talk as T, services as S
from tripbill import services as _s; _s.famous = lambda name: None; _s.road = lambda a, b: None  # offline: no map service
TODAY, bad, n = D.date(2026, 12, 31), [], [0]
def flights(q):
    a, b = ('goa', 'new-delhi') if q.lower().startswith('goa') else ('new-delhi', 'goa')
    if 'mumbai to' in q.lower(): a = 'mumbai'
    if 'to mumbai' in q.lower(): b = 'mumbai'
    return [(f'https://www.ixigo.com/{a}-{b}-flights', ' '.join(f'{d} {m} ₹8,000' for m in ('Jan', 'Feb') for d in range(1, 29)))]
def count(q): S.CALLS.append(dict(service='test', ok=True, status=200, why=None)); return make_layout.pages(q) if 'hotel' in q else flights(q)
S.exa = lambda q, n=5, chars=0, domains=None: count(q)
S.google = lambda frm, to, day: []  # no live page in a test
S.tavily = lambda q, n=8, domains=None: count(q)
def ok(name, got, want=True):
    n[0] += 1
    if got != want: bad.append(name); print('FAIL', name, '| wanted', want, '| got', got)

# who travels: (text, people now, wanted). None: not clear, so the page asks and does not guess in silence
for text, now, w in [
    ('me and my wife', 2, 2), ('me, my wife and 2 kids', 2, 4), ('w my wife n 2 kids', 2, 4), ('my wife, me and our son', 2, 3), ('with my parents', 2, 3), ('my wife and i with my parents', 2, 4),
    ('me, my wife, 2 kids and my mother', 2, 5), ('couple with a baby', 2, 3), ('a couple with 2 kids', 2, 4), ('me, my wife and 2 friends', 2, 4), ('me and my 5 year old son', 2, 2), ('with my wife and 2 year old daughter', 2, 3),
    ('my mother is 72 and joins', 4, 5), ('my mother is joining us', 2, 3), ('add my brother', 3, 4), ('and my mother', 2, 3), ('my wife and 2 kids join us', 1, 4), ('remove my mother', 5, 4), ('my father is not coming', 3, 2), ("my wife can't come", 2, 1),
    ('husband, wife and two children', 2, 4), ('we are 3 couples', 2, 6), ('trip with my son, daughter and wife', 2, 4), ('my dad wants to join', 2, 3), ('taking my parents to goa with my wife', 2, 4), ('i and my husband with our twins', 2, 4), ('our kids are not coming', 4, None),
    ('with my kids', 2, None), ('with my wife and kids', 2, None), ('with friends', 2, None), ('with my family', 2, None),
    ('trip for 4 with my wife and 2 kids', 2, 4), ('we are 5, me, my wife, 2 kids and my mother', 2, 5), ('4 people with my mother', 2, 4), ('family of 4 with my mother', 2, 4), ('2 adults and 2 kids', 2, 4),
    ('visit my grandmother in goa', 2, None), ('my mother cannot walk far', 4, None), ("my wife's birthday", 3, None), ('and my mother cannot walk far', 4, None), ('my wife wants to come back a day earlier', 2, None), ('is it good for my mother', 3, None),
    ('visit my parents with my wife', 2, 2), ('i want my wife to be happy', 3, None), ('hotel near the house of my friend', 3, None)]: ok(text, T.read_people(text, None, now), w)

for text, w in [('30 to 31 february', '30 February'), ('28 to 30 february', '30 February'), ('31 april', '31 April'), ('february 30', '30 February'), ('8 to 45 january', '45 January'), ('29 february', '29 February'), ('29 february 2028', None), ('2027-02-30 to 2027-03-02', '30 February 2027'),
                ('8 to 12 january', None), ('28 january to 2 february', None), ('january 8 to 12', None), ('in january 2027', None), ('8 january 2027 to 12 january 2027', None), ('30 december to 3 january', None), ('2 people in may', None), ('30 january to 31 january', None), ('january 30 to february 2', None)]:
    ok(text, T.bad_day(text, TODAY), w)

s = T.start(TODAY); r = T.say(s, 'Delhi to Goa 30 to 31 February, 3 people'); ok('a day that does not exist, no bill', (r['bill'], r['question'], 'no 30 February' in r['text']), (None, 'dates', True))
r = T.say(s, '8 to 12 January'); ok('the rest was kept', (r['bill']['trip']['to'], r['bill']['trip']['people'], r['bill']['trip']['go']), ('Goa', 3, '2027-01-08'))
r = T.say(s, '30 to 31 February'); ok('the trip stays', (r['bill']['trip']['go'], 'no 30 February' in r['text'], 'kept the trip' in r['text'], r['calls']), ('2027-01-08', True, True, 0))

s = T.start(TODAY); r = T.say(s, 'somewhere warm in january for 2'); r = T.say(s, 'Delhi'); ok('Delhi as the place', (r['question'], r['bill']), ('from', None)); r = T.say(s, 'Mumbai'); ok('then the start', (r['bill']['trip']['from'], r['bill']['trip']['to'], r['bill']['trip']['people']), ('Mumbai', 'Delhi', 2))

s = T.start(TODAY); T.say(s, 'Delhi to Goa 8 to 12 January'); r = T.say(s, 'my mother is joining us'); ok('one more than a guess is asked', (r['question'], r['bill']['trip']['people'], 'How many' in r['text']), ('people', 2, True)); ok('and answered', T.say(s, '3')['bill']['trip']['people'], 3)
s = T.start(TODAY); T.say(s, 'Delhi to Goa 8 to 12 January, 4 people'); r = T.say(s, 'my mother is 72 and joins'); ok('one more than a said number', (r['bill']['trip']['people'], '5 people' in r['text']), (5, True))
r = T.say(s, 'remove my mother'); ok('and away again, with what was counted for her', (r['bill']['trip']['people'], r['bill']['trip']['elder']), (4, False))
r = T.say(s, 'with my kids'); ok('kids without a number are asked', (r['question'], 'How many' in r['text'], r['bill']['trip']['people']), ('people', True, 4))

s = T.start(TODAY); T.say(s, 'Delhi to Goa 8 to 12 January, 2 people'); before = s['bill']; L = {l['id']: l for l in before['lines']}
for q, words in [('why is food assumed?', ('Food', 'Assumed', L['food']['note'])), ('where does the flight price come from?', ('Flight Delhi to Goa', 'Flight Goa to Delhi', 'ixigo.com', L['flight_out']['quote'][:60])), ('how much is only the hotel?', ('Room', T._rs(L['room']['likely']), 'tax')),
                 ('why do I pay a booking fee?', ('Booking fee', 'Assumed')), ('which numbers are assumed?', ('is assumed (', 'Food')), ('where do these numbers come from?', ('is found (', 'Flight Delhi to Goa')), ('how much is the seat?', ('not counted',))]:
    r = T.say(s, q); ok(q, [w for w in words if w not in r['text']], []); ok(q + ' nothing changed', (r['bill'] is before, r['calls'], r['changed']), (True, 0, []))
for q in ('why is it so expensive?', 'what if we are 3?', 'what about the train?', 'remove insurance', 'how much for 3 people?', 'hello'): ok(f'not a question about a line: {q}', T.explain(before, q) is None or q == 'how much for 3 people?')
r = T.say(s, 'how much is the hotel for 3 people?'); ok('a change is a change', r['bill']['trip']['people'], 3)
lost = {**before, 'lines': [{**l, 'likely': None, 'label': 'not found', 'source': None, 'quote': None} if l['id'] == 'room' else l for l in before['lines']]}
ok('no price is said', 'no price' in T.explain(lost, 'how much is the hotel?'))
abroad = {**before, 'lines': [{**l, 'source': 'https://example.com/a', 'quote': 'AED 450', 'note': 'A stored page.'} if l['id'] == 'flight_out' else l for l in before['lines']]}
ok('a line in other money keeps its own words', 'AED 450' in T.explain(abroad, 'where is the outbound flight from?') )
print(f'say more tests: {n[0] - len(bad)} of {n[0]} passed'); sys.exit(bool(bad))
