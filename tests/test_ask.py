"""python3 tests/test_ask.py : people we had not imitated before. Every line here went wrong once. Made-up services, offline."""
import datetime as D, os, sys
os.environ['TRIPBILL'] = 'saved'
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent.parent / 'examples')]
import make_layout
from tripbill import ask, find, talk as T, services as S
find.look = lambda need, wait=0: []
S.famous, S.road, S.locate, S.rate = lambda name: None, lambda a, b: None, lambda p, near=None: None, lambda c: 90.0
TODAY, bad, n = D.date(2026, 12, 31), [], 0
def pages(q):
    if 'hotel' in q: return make_layout.pages(q)
    a, b = ('goa', 'new-delhi') if q.lower().startswith('goa') else ('new-delhi', 'goa')
    return [(f'https://www.ixigo.com/{a}-{b}-flights', ' '.join(f'{d} Jan ₹8,000' for d in range(1, 29)))]
S.exa = lambda q, n=5, chars=0, domains=None: pages(q)
S.google = lambda frm, to, day: []  # no live page in a test
S.tavily = lambda q, n=8, domains=None: pages(q)
def ok(name, got, want=True):
    global n
    n += 1
    if got != want: bad.append(name); print('FAIL', name, '| wanted', want, '| got', got)
def chat(*lines):
    s = T.start(TODAY)
    for l in lines: r = T.say(s, l)
    return s['trip'], r['text'], s, r
FULL = 'Delhi to Goa 8 to 12 January, 2 people'
day = lambda t: (t['from'], t['to'], str(t['go']), str(t['back']), t['people'])

# numbers that are no budget, and a budget without the word
ok('a fare seen elsewhere', chat(FULL, 'makemytrip shows 4,000 for the flight')[0]['budget'], None)
ok('a fare seen elsewhere, first message', chat(FULL + ', I found flights for 7,500')[0]['budget'], None)
ok('a limit for one night', chat(FULL, 'hotel max 5000 per night')[0]['budget'], None)
ok('a room for around 6000 a night is no area', 'Near which place' in chat(FULL + ', hotel around 6000 a night')[1], False)
ok('the boss says so', chat(FULL, 'my boss says 60000 max')[0]['budget'], 60000)
ok('for flights and hotel', chat(FULL, '80,000 for flights and hotel')[0]['budget'], 80000)
ok('a bare number in the first message', chat(FULL + ' 90000')[0]['budget'], 90000)
ok('before there is a place', chat('somewhere warm, 40,000')[0]['budget'], 40000)
ok('forget the budget', chat(FULL + ', budget 90000', 'forget the budget')[0]['budget'], None)
t = chat(FULL, 'not sure', 'budget 90000')[0]; ok('an amount is no kind of trip', (t['budget'], t['style']), (90000, 'usual'))
t = chat(FULL, 'not sure', 'no budget')[0]; ok('no budget is no kind of trip', (t['budget'], t['style']), (None, 'usual'))
for m in ('money is not a problem', 'money is no problem', "money doesn't matter", 'money no bar'): ok(m, chat(FULL, m)[0]['style'], 'luxury')

# days and people
ok('morning there, evening back', day(chat('need to be in Goa 15 jan morning, back 18 jan evening, flying from Delhi')[0])[:4], ('Delhi', 'Goa', '2027-01-15', '2027-01-18'))
ok('pax', chat(FULL, '3 pax')[0]['people'], 3)
ok('one of us is 68', (lambda t: (t['people'], t['elder']))(chat(FULL.replace('2 people', '4 people'), 'one of us is 68')[0]), (4, True))
ok('72 and 70', (lambda t: (t['people'], t['elder']))(chat('My wife and I are 72 and 70. Delhi to Goa, 8 to 12 January')[0]), (2, True))
ok('a price of 72 is no age', T.read_elder(ask.words('the cost is 72')), None)
t = chat('We are 65 people from an office, Delhi to Goa 8 to 12 January', '4 people')[0]; ok('too many: the rest stays said', day(t), ('Delhi', 'Goa', '2027-01-08', '2027-01-12', 4))
ok('2, as an answer to the budget question', chat('goa', '3')[0]['people'], 3)
ok('delhi, after goa', (lambda c: ('same place' in c[1], c[0]['from'], c[0]['to']))(chat('goa', 'delhi')), (False, 'Delhi', 'Goa'))
ok('and without her', chat(FULL, 'my mother in law may join', 'ok and without her')[0]['people'], 2)
ok('she is not coming', chat(FULL, 'she is not coming')[1], 'How many are you now?')

# Hindi in Latin letters
ok('Hindi: route and days', day(chat('Bhai Delhi se Goa jana hai 8 se 12 January')[0])[:4], ('Delhi', 'Goa', '2027-01-08', '2027-01-12'))
ok('Hindi: with parents', day(chat('Mumma papa ke saath Goa jana hai Delhi se 8 January se 12 January')[0]), ('Delhi', 'Goa', '2027-01-08', '2027-01-12', 3))
t = chat('Bhai Delhi se Goa jana hai 8 se 12 January', 'hum 4 log hain', 'budget 90 hazaar')[0]; ok('Hindi: people, money', (t['people'], t['budget']), (4, 90000))
ok('Hindi: cheaper', T.read_style(ask.words('thoda sasta karo')), 'saving')
ok('bro is no place', chat('bro cheapest trip to goa from delhi 8-12 jan')[0]['to'], 'Goa')

# questions about the bill change nothing
for q, w in [('is there a pool?', 'cannot check what a hotel offers'), ('is food included?', 'Not in the total'), ('what is not included?', 'The total is only for'), ('book it', 'I do not book'), ('send me the invoice', 'no invoice'),
             ('is that price certain?', 'not certain'), ('what is the worst case?', 'high end of every line'), ('what does it cost per person?', 'For each of 2'), ('what if the flight gets more expensive tomorrow?', 'I do not know how the fares move'),
             ('hostel is fine', 'I do not check hostels'), ('must be near the airport', 'Name the area'), ('will it rain?', 'weather'), ('which is cheaper, monday or friday?', 'only the days that you name'), ('that is too much', 'largest lines')]:
    a, text, s, r = chat(FULL, q); b = T.start(TODAY); T.say(b, FULL); ok(q, w in text); ok(q + ': nothing changes', a, b['trip'])
r = chat(FULL, 'start over'); ok('start over', (r[2]['bill'], r[2]['trip']['to'], r[3]['afresh']), (None, None, True))
ok('no place yet: a beach', 'by the sea' in chat('somewhere warm', 'near a beach')[1])
ok('no place yet: you choose', 'do not choose it for you' in chat('i dont know, you tell me')[1])
ok('no change of planes', (chat(FULL, 'we do not want to change planes')[0]['wish'] or {}).get('direct'))
print(f'everyday words: {n - len(bad)} of {n} passed'); sys.exit(bool(bad))
