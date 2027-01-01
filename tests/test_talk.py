"""python3 tests/test_talk.py : the conversation with made-up services, offline."""
import datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent.parent / 'examples')]
import make_layout  # puts made-up answers in place of the services
from tripbill import bill, talk as T, services as S
from tripbill import services as _s; _s.famous = lambda name: None; _s.road = lambda a, b, *name: None  # offline: no map service
from tripbill.fares import M
import re
TODAY, bad, n = D.date(2026, 12, 31), [], [0]
from tripbill import world; world.look = lambda name, country=None, part=None: dict(kind='failed')  # here the lookup of places is down: a place we do not know is named, and never replaced. test_world.py has the real answers
def flights(q):  # the same made-up fare on every day of January and February
    a, b = ('goa', 'new-delhi') if q.lower().startswith('goa') else ('new-delhi', 'goa')
    if 'mumbai to' in q.lower(): a = 'mumbai'
    if 'to mumbai' in q.lower(): b = 'mumbai'
    return [(f'https://www.ixigo.com/{a}-{b}-flights', ' '.join(f'{d} {m} ₹8,000' for m in ('Jan', 'Feb') for d in range(1, 29)))]
def count(q): S.CALLS.append(dict(service='test', ok=True, status=200, why=None)); return make_layout.pages(q) if 'hotel' in q else flights(q)
S.exa = lambda q, n=5, chars=0, domains=None: count(q)
S.tavily = lambda q, n=8, domains=None: count(q)
def ok(name, got, want=True):
    n[0] += 1
    if got != want: bad.append(name); print('FAIL', name, '| wanted', want, '| got', got)
tr = T.start(TODAY)['trip']; d = lambda s: D.date.fromisoformat(s)
for text, a, b in [('8 to 12 january', '2027-01-08', '2027-01-12'), ('8-12 jan 2027', '2027-01-08', '2027-01-12'), ('january 8 to 12', '2027-01-08', '2027-01-12'),
                   ('28 january to 2 february', '2027-01-28', '2027-02-02'), ('from 30 december to 3 january', '2027-12-30', '2028-01-03'), ('2027-01-08 to 2027-01-12', '2027-01-08', '2027-01-12'),
                   ('15 january for 3 nights', '2027-01-15', '2027-01-18'), ('2 people from 8 to 12 january', '2027-01-08', '2027-01-12')]:
    ok(text, T.read_dates(text, tr, TODAY), (d(a), d(b)))
base = {**tr, 'go': d('2027-01-08'), 'back': d('2027-01-12')}
for text, a, b in [('what if we go a week later', '2027-01-15', '2027-01-19'), ('two days earlier', '2027-01-06', '2027-01-10'), ('one more night', '2027-01-08', '2027-01-13'), ('1 night less', '2027-01-08', '2027-01-11'), ('only 2 nights', '2027-01-08', '2027-01-10')]:
    ok(text, T.read_dates(text, base, TODAY), (d(a), d(b)))
for text, w in [('what if we are 3?', 3), ('three of us', 3), ('just me', 1), ('4 people', 4), ('8 to 12 january', None), ('we are 3 nights there', None), ('a couple', 2)]: ok(text, T.read_people(text, None), w)
for text, now, w in [('we are a family of 4', 2, 4), ('goa with 3 friends from 8 to 12 jan', 2, 4), ('me and my 2 friends', 2, 3), ('2 adults and 1 child', 2, 3), ('a couple with a kid', 2, 3), ('what if one person drops out', 4, 3),
                     ('one more person', 2, 3), ('me and my wife', 5, 2), ('me, my wife and 2 kids', 2, 4), ('with a friend', 1, 2), ('2 more people join', 2, 4), ('one more night', 2, None), ('3 friends', 2, 3), ('budget 50000 per person', 2, None), ('what about a week later', 2, None)]: ok(text, T.read_people(text, None, now), w)
for text, a, b in [('stay till 14 january', '2027-01-08', '2027-01-14'), ('come back on 14 january instead', '2027-01-08', '2027-01-14'), ('8/1 to 12/1', '2027-01-08', '2027-01-12'), ('next weekend', '2027-01-08', '2027-01-10'), ('mid january', '2027-01-15', '2027-01-19'), ('12 january to 8 january', '2027-01-12', '2027-01-08')]: ok(text, T.read_dates(text, base, TODAY), (d(a), d(b)))
ok('bare 3', T.read_people('3', 'people'), 3); ok('bare 3 when not asked', T.read_people('3', None), None)
for text, w in [('under 80000', 80000), ('budget 80k', 80000), ('budget is ₹1.2 lakh', 120000), ('₹75,000', 75000), ('8 to 12 january', None), ('3 people', None)]: ok(text, T.read_budget(text, None), w)
ok('bare budget', T.read_budget('60,000', 'budget'), 60000); ok('no budget', T.read_budget('no', 'budget'), False)
for text, w in [("i'm planning goa", (None, 'Goa')), ('from mumbai to goa', ('Mumbai', 'Goa')), ('mumbai to goa', ('Mumbai', 'Goa')), ('goa from pune', ('Pune', 'Goa')), ('new delhi to munnar', ('Delhi', 'Munnar')), ('what if we start from mumbai', ('Mumbai', None))]: ok(text, T.read_places(text), w)
# the demo, start to end
bill.MEMO.clear(); s = T.start(TODAY)
r = T.say(s, "I'm planning Goa"); ok('a bill at once', bool(r['bill']['lines']) and 'first guess for 2 people from Delhi, 8 January' in r['text'] and 'I guessed your city, the dates and the people' in r['text'] and r['question'] == 'budget'); ok('the way back is in it', r['bill']['lines'][1]['id'], 'flight_back')
r = T.say(s, '80000'); ok('the budget comes first', (r['question'], r['bill']['budget']['amount'], r['calls']), ('aim', 80000, 0))
r = T.say(s, 'best value'); ok('then the kind of trip', (r['question'], r['bill']['trip']['style'], 'Best value it is.' in r['text'], r['calls']), ('dates', 'usual', True, 0))
r = T.say(s, '8 to 12 January'); ok('dates update', (r['bill']['trip']['go'], r['question']), ('2027-01-08', 'people'))
r = T.say(s, '2'); ok('people', (r['question'], r['calls']), ('wish', 0))
r = T.say(s, 'no'); ok('no wish, no more questions', r['question'], None)
q = T.start(TODAY); T.say(q, 'planning Goa'); r = T.say(q, 'actually Udaipur'); ok('another place instead of a budget: the budget is asked again', (r['bill']['trip']['to'], r['question']), ('Udaipur', 'budget'))
q = T.start(TODAY); T.say(q, 'planning Goa'); r = T.say(q, '80000, comfort, 8 to 12 January, 2 people'); ok('what was said is not asked again', r['question'] not in ('budget', 'aim', 'dates', 'people'))
two = r['bill']['total']['likely']
r = T.say(s, 'What if we are 3?'); ok('3 people, no search', (r['calls'], r['bill']['trip']['people'], r['question']), (0, 3, None)); ok('it says so', 'nothing had to be searched again' in r['text'])
r = T.say(s, 'back to 2 people'); ok('and back', r['bill']['total']['likely'], two)
r = T.say(s, 'What if we go a week later?'); ok('a week later searches again', r['calls'] > 0 and r['bill']['trip']['go'] == '2027-01-15')
r = T.say(s, 'budget 50000 per person'); ok('budget per person', r['bill']['budget']['amount'], 100000); ok('it says the sum', '₹1,00,000 for all' in r['text'])
r = T.say(s, 'what if we are 3?'); ok('budget per person grows', r['bill']['budget']['amount'], 150000); T.say(s, '2 people')
r = T.say(s, 'we are 2 adults and 1 child'); ok('it repeats what it heard', 'Now 3 people.' in r['text'] and 'priced as adults' in r['text'])
r = T.say(s, 'what about the train?'); ok('trains', 'no train fare' in r['text'] and 'Instead' in r['text'])
for said, name in (('Bangalore to Singapore', 'Singapore'), ('Trip to Paris from Delhi', 'Paris'), ('from Paris to Goa', 'Paris'), ('Goa to Paris', 'Paris'), ('I want to go to Dubai 8 to 12 January', 'Dubai'), ('Plan a trip to New York for 2 people', 'New York'), ('Dubai from Mumbai 8 to 12 January', 'Dubai'), ('take me to Vietnam', 'Vietnam')):
    q = T.start(TODAY); r = T.say(q, said); ok(f'{said}: named, and no other trip', name in r['text'] and r['bill'] is None and r['calls'] == 0)
q = T.start(TODAY); one = T.say(q, 'planning Goa'); r = T.say(q, 'what about going to Thailand instead'); ok('the trip on the page stays', 'Thailand' in r['text'] and r['bill'] is one['bill'] and 'kept the trip' in r['text'])
for said in ('I want to go to Goa to relax', 'New Delhi to Goa', 'visit my grandmother in Goa', 'a cheap trip to Goa', 'planning Goa with my family', 'fly to Goa from Navi Mumbai', 'planning a bachelor party in Goa', 'plan a romantic getaway to Udaipur', 'plan a leisure trip to Goa', 'visit Golden Temple Amritsar', 'starting from Mumbai', 'flying from Pune', 'returning from Goa on 14 January'): ok(f'{said}: no stranger', T.read_stranger(said.lower()), None)
for x in ('the 8th to the 12th of January', 'between the 8th and the 12th of January', 'from the 8th of January to the 12th of January', 'January the 8th to the 12th'):  # as people say it
    q = T.start(TODAY); T.say(q, f'Goa from Delhi, {x}, 2 people, budget 80000'); ok(x, (q['trip']['go'].day, q['trip']['back'].day), (8, 12))
q = T.start(TODAY); T.say(q, 'planning Goa'); ok('nothing to undo yet', 'nothing to undo' in T.say(q, 'undo')['text'])
one = T.say(q, '8 to 12 January'); two_ = T.say(q, '4 people'); r = T.say(q, 'undo that'); ok('undo gives back the exact bill', (r['bill'], r['question'], r['calls']), (one['bill'], one['question'], 0))
T.say(q, '3 people'); T.say(q, 'remove insurance'); T.say(q, 'undo'); r = T.say(q, 'Undo.'); ok('undo twice', r['bill'], one['bill']); ok('it says the total', T._rs(one['bill']['total']['likely']) in r['text'])
q = T.start(TODAY); T.say(q, 'planning Goa'); r = T.say(q, 'hmm'); ok('the open question is asked again', 'What is your budget' in r['text'] and r['question'] == 'budget')
r = T.say(q, '12 January to 8 January'); ok('wrong order is said', 'must be after' in r['text'])
q = T.start(TODAY); T.say(q, 'Goa 8 to 12 January, 2 people, budget 80000'); full, plan = q['bill']['total']['likely'], q['bill']['plan']['likely']
r = T.say(q, 'What if we are 3?', {'activities': False, 'insurance': False}); L = {l['id']: l for l in r['bill']['lines']}
ok('ticked lines count on the server', (L['activities']['included'], L['insurance']['included'], r['bill']['plan']['likely'] == sum(l['likely'] for l in L.values() if l['included'] and l['label'] == 'assumed')), (False, False, True))
ok('the chat says the same total', T._rs(r['bill']['total']['likely']) in r['text'])
T.say(q, '2 people'); r = T.say(q, 'add insurance and activities'); ok('put back', (r['bill']['total']['likely'], r['bill']['plan']['likely']), (full, plan))
r = T.say(q, 'remove insurance'); ok('remove insurance', (r['bill']['total']['likely'], r['bill']['plan']['likely'], r['calls']), (full, plan - 600, 0)); ok('the chat says both numbers', T._rs(plan - 600) in r['text'])
ok('food stays', 'part of every trip' in T.say(q, 'remove food')['text']); ok('why expensive', 'largest lines' in T.say(q, 'why is it so expensive?')['text'])
bill.MEMO.clear(); real = S.exa, S.tavily
def none(q, *a, **k): S.CALLS.append(dict(service='test', ok=False, status=0, why='switched off'))
S.exa = none; r = T.say(q, '8 to 12 January'); ok('some sources off', r['bill']['missing'], [])
import copy; q['bill'] = copy.deepcopy(q['bill']); next(l for l in q['bill']['lines'] if l['id'] == 'food')['label'] = 'found'; bill.MEMO.clear()
r = T.say(q, '8 to 12 January'); ok('a weaker line is named', 'Fewer services answered, so this is less sure: Food.' in r['text'])
S.tavily = none; bill.MEMO.clear(); r = T.say(q, '8 to 12 January'); S.exa, S.tavily = real
ok('no inner names', 'flight_out' not in r['text'] and 'Flight Delhi to Goa' in r['text']); ok('says why, not "less"', 'Some services did not answer' in r['text'] and ' less. ' not in r['text'] and 'nothing had to be' not in r['text'])
bill.MEMO.clear(); q = T.start(TODAY); T.say(q, 'Goa 8 to 12 January'); r = T.say(q, '90000'); ok('a big number is the budget', (r['bill']['budget']['amount'], r['bill']['trip']['people']), (90000, 2))
bill.MEMO.clear(); T.say(s, '2 people')
for text in ('tell me a joke', '12 to 8 January', '40 people'):
    keep = dict(s['trip']); r = T.say(s, text); ok(f'"{text}" changes nothing', (s['trip'], r['calls']), (keep, 0))
r = T.say(T.start(TODAY), 'planning Paris'); ok('an unknown place is said', 'Paris' in r['text'] and r['bill'] is None)
print(f'conversation tests: {n[0] - len(bad)} of {n[0]} passed'); sys.exit(bool(bad))
