"""python3 tests/test_after.py : what people say after the price, offline, with made-up pages. One line is one sentence.
What matters most: a question changes nothing, and a change is the one that was asked for."""
import copy, datetime as D, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import services as S, talk as T
S.famous, S.road = lambda name: None, lambda a, b, name='': None


def hotel(name, rs, rate, day): return (f"https://www.expedia.co.in/Calangute-Hotels-{name.replace(' ', '-')}.h{rs}.Hotel-Information",
    f"{name} Reviews # {name} Property class: 3 ## Reviews {rate} {rate} out of 10 See all 90 reviews The current price is ₹{rs:,} ₹{round(rs * 1.05):,} total includes taxes & fees {day} Jan - {day + 1} Jan 2027 ")


def pages(q):
    low = q.lower()
    if 'train' in low: return [('https://www.ixigo.com/by-train-rail/delhi-to-goa-by-train', 'Delhi to Goa trains 12345 Test Express 26h 10m SL₹700 WL 4 3A₹1800 AVL 9 2A₹2600')]
    if 'bus ' in low: return []
    if 'hotel' in low: return [hotel('Hill Farm', 2500, 7.6, 14), hotel('Sea Door', 4000, 9.0, 14)] if 'january' in low else []
    if 'january' not in low and 'calendar' not in low: return []
    a, b = ('goa', 'delhi') if low.startswith('goa') else ('delhi', 'goa')
    return [(f'https://www.{s}.com/{a}-{b}-flights', ' '.join(f'{d} Jan ₹{7000 + 10 * d:,}' for d in range(2, 31))) for s in ('ixigo', 'makemytrip')]


S.exa = lambda q, n=5, chars=0, domains=None: pages(q)
S.google = lambda frm, to, day: []  # no live page in a test
S.tavily = lambda q, n=8, domains=None: pages(q)
S.rate, S.locate = lambda c: 90.0, lambda p, near=None: (15.54, 73.75)
FIRST = T.start(D.date(2026, 12, 31))
T.say(FIRST, 'goa from delhi 14 to 18 january, 2 people, budget 40000')
KEEP, bad, n = ('to', 'go', 'back', 'people', 'budget', 'by'), [], 0


def after(line, words='', **want):
    """Every part of the trip that is not named in want must be as before."""
    global n; n += 1
    st = copy.deepcopy(FIRST); r = T.say(st, line); was, now = FIRST['trip'], st['trip']
    day = lambda v: v.day if isinstance(v, D.date) else v
    miss = {k: (want.get(k, day(was[k])), day(now[k])) for k in KEEP if day(now[k]) != want.get(k, day(was[k]))}
    if words.lower() not in r['text'].lower(): miss['text'] = (words, r['text'][:160])
    if miss: bad.append(line); print('FAIL', line, 'wanted and got:', miss)


assert FIRST['bill'] and FIRST['bill']['total']['likely'], 'no first bill'
# changes, and only the one that was asked for
after('my budget is actually 30', '₹30,000', budget=30000)
after('can you do it in 35', '₹35,000', budget=35000)
after('how about we skip one night', back=17)
after('make the stay shorter', back=17)
after('make it a week', back=21)
after('i want to come back on sunday', back=17)
after('we can start one day before', go=13)
after('no i said 15 to 19', go=15, back=19)
after('is there a night train', 'sleeper', by='sleeper')
after('my cousin is coming too', people=3)
after('two nights are enough for us', back=16)
after('not goa, mathura', to='Mathura')
after('we have only 3 days off', back=16)
after('we can come back on 19th', back=19)
# questions and wishes that change nothing
after('drop the hotel, we stay with my uncle', 'take the room and its tax off')
after('i already have the train tickets', 'for the room and its tax')
after('my office pays for the flight', 'for the room and its tax')
after('we want a better room but the same budget', 'next room up is')
after('can we upgrade the room for one night', 'one room for all the nights')
after('i cant take leave on friday', 'name the days')
after('can we go by bus and come back by plane', 'same way there and back')
after('not goa, somewhere cold', 'name the place')
after('i am bored of goa', 'name the place')
after('my friend will join from the second day', 'everyone for the same days')
after('we need two beds', 'do not tell me the beds')
after('do we need two rooms', 'I count 1 room')
after('something quieter', 'rate best')
after('is the airport close to the hotel', 'km each way')
after('only show me the flight cost', 'for the way there and back')
after('we are vegetarian', 'Food is')
after('we will rent a scooter', 'Getting around')
after('how do i pay', 'I take no money')
after('can i pay in installments', 'up to the site')
after('send me this on whatsapp', 'cannot send')
after('too many numbers, tell me simply', 'In short')
after('is this for return also', 'way back')
after('sorry i meant february', 'Which days in February')
after('hmm let me think', 'Take your time')
after('can i see photos of the hotel', 'pictures')
after('do i have to pay everything now', 'pay me nothing')
after('can we stop at mumbai on the way', 'one place for each trip')
after('flight only, no hotel', 'take the room and its tax off')
after('this is for my parents not me', 'counts 2 people')
after('can we stay in two different hotels', 'one hotel for all the nights')
after('would a bus be cheaper', 'Cheaper ways')
after('tell me the hotel name again', 'The room is in')
after('nothing below 8 rating please', 'Hotels by rating')
after('my wife has knee pain so no long train', 'keep the plane')
after('which hotel is it and how far', 'The room is in')
print(f'{n} sentences, {len(bad)} wrong'); sys.exit(bool(bad))
