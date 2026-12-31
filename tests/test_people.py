"""python3 tests/test_people.py : how different people write and speak, offline, before any search. One line is one person."""
import datetime as D, json, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import bare, services as S, talk as T
S.rate, bad, n = lambda c: 90.0, [], 0
KNOWN = json.loads((Path(__file__).parent / 'world_places.json').read_text())


def call(route, a, timeout=20):
    """No network here: places come from the recorded answers, everything else is refused."""
    if 'geocoding' not in route: raise AssertionError(f'a test asked {route}')
    q = a['query']; land = q.get('countryCode', '')
    return {'results': KNOWN.get(f"{q['name']}|{land}") or [x for x in KNOWN.get(f"{q['name']}|", []) if x['country_code'] == land]}


S.call = call
NOW = D.date(2026, 12, 31)


def person(name, *lines, **want):
    """want: from_, to, go, back, people, budget, q (the next question)."""
    global n; n += 1
    st = T.start(NOW); st['first'] = True
    for x in lines: r = T.say(st, x)
    t = st['trip']; got = dict(from_=t['from'], to=t['to'], go=(t['go'].month, t['go'].day), back=(t['back'].month, t['back'].day), people=t['people'], budget=t['budget'], q=r['question'])
    miss = {k: (v, got[k]) for k, v in want.items() if got[k] != v}
    if miss: bad.append(name); print('FAIL', name, 'wanted and got:', miss)


J = lambda d: (1, d)
person('voice, all in one', 'i want to go to goa from bangalore on twenty second january and come back on twenty fifth january with my friend', from_='Bengaluru', to='Goa', go=J(22), back=J(25), people=2, q='budget')
person('hinglish, three people', 'haan toh hume goa jaana hai main aur mere do dost', 'mumbai mein rehte hai par delhi se niklenge', 'chaar january se aath january tak', from_='Delhi', to='Goa', go=J(4), back=J(8), people=3, q='budget')
person('hindi numbers', 'mujhe goa jana hai', 'dilli', 'chaar se aath january', 'do log', from_='Delhi', go=J(4), back=J(8), people=2, q='budget')
person('chat words', 'bro goa jana hai yaar', 'delhi se', '4 jan se 8 jan', 'me n my 3 frnds', from_='Delhi', go=J(4), back=J(8), people=4, q='budget')
person('codes in capitals', 'Goa. BLR. 22-25 Jan. 2 pax.', from_='Bengaluru', to='Goa', go=J(22), back=J(25), people=2, q='budget')
person('typos', 'wana go goa frm blore 22-25 jna wit gf', from_='Bengaluru', to='Goa', go=J(22), back=J(25), people=2, q='budget')
person('office', 'Need cost estimate for offsite: 6 employees, Delhi to Goa, 04-Jan-2027 to 08-Jan-2027', from_='Delhi', go=J(4), back=J(8), people=6, q='budget')
person('says where they are', "Hi! I'm in New Delhi and I'd love to see Goa", from_='Delhi', to='Goa', q='dates')
person('long sentence', 'hey so me and my college friends (5 of us) are thinking about goa sometime around 4th of january till the 8th, we are all in delhi', from_='Delhi', go=J(4), back=J(8), people=5, q='budget')
person('returning on', 'goa', 'Leaving from Bengaluru', 'Friday 22 January, returning Monday 25 January', 'me plus one', from_='Bengaluru', go=J(22), back=J(25), people=2, q='budget')
person('the wedding is not the day of arrival', 'My daughter is getting married in Goa on 23 January and we are 4 people coming from Bengaluru', from_='Bengaluru', go=J(22), people=4, q='budget')
person('exam', 'i have a exam in goa on 6th jan', 'delhi', 'only me', go=J(5), people=1, q='budget')
person('not this city, that one', 'sir goa ka kitna lagega 2 admi', 'chandigarh nahi delhi', '5 tarikh se 9 tarikh', from_='Delhi', go=J(5), back=J(9), people=2, q='budget')
person('bare days', 'goa', 'dl', '4-8', '4', from_='Delhi', go=J(4), back=J(8), people=4, q='budget')
person('next month', 'goa', 'delhi', 'next month 5 to 8', 'alone', go=J(5), back=J(8), people=1, q='budget')
person('a month', 'goa', 'delhi', 'any weekend in jan', q='dates')
person('parents', "Good evening, could you please help me plan a short trip to Goa for my parents?", 'They live in Delhi', 'from the 4th of January until the 8th of January please', 'just the two of them', from_='Delhi', go=J(4), back=J(8), people=2, q='budget')
person('forty is not an amount', 'goa', 'delhi', '4 to 8 jan', '2', '40', budget=None, q='budget')
person('old couple', 'goa', 'delhi', 'after new year for four nights', 'husband and wife', go=J(2), back=J(6), people=2, q='budget')
person('a weekend named by its day', 'goa', "im based in bangalore", 'the weekend of 22nd', 'me + bestie', from_='Bengaluru', go=J(22), back=J(24), people=2, q='budget')
person('a holiday', 'goa with my sister', 'bengalooru', 'pongal time', from_='Bengaluru', people=2, q='budget')
person('departing', 'Goa. Self and wife. Departing Delhi 4 January, return 8 January.', from_='Delhi', go=J(4), back=J(8), people=2, q='budget')
person('a list with commas', 'team retreat goa, 8 ppl, blr, 22-25 jan', from_='Bengaluru', to='Goa', go=J(22), back=J(25), people=8, q='budget')
person('cheapest way to', 'cheapest way to goa from delhi 4-8 jan 2 ppl', from_='Delhi', to='Goa', go=J(4), back=J(8), people=2, q='budget')
person('second language', 'Hello, I wish travel to Goa, I am now Delhi', 'the 4 of january and return the 8', 'I and my woman', from_='Delhi', go=J(4), back=J(8), people=2, q='budget')
person('does not know, maybe january', 'goa', 'delhi', 'dont know maybe january', q='dates')
person('there, back and home', 'Kindly provide fare and hotel for Bengaluru - Goa - Bengaluru, 22/01/2027 to 25/01/2027, 2 adults', from_='Bengaluru', to='Goa', go=J(22), back=J(25), people=2, q='budget')
person('leaving on a day', 'take my wife to Goa', 'We stay in Bangalore', 'reaching 22 jan leaving 25th', from_='Bengaluru', go=J(22), back=J(25))
person('a wedding, and the day back later', 'namaste, my nephew is getting married in goa on 16 january, me and my wife will go from pune', 'we can come back on 18th', from_='Pune', go=J(15), back=J(18), people=2, q='budget')
person('the day back alone', 'goa from delhi 4 to 8 january for 2', 'returning on 9th', go=J(4), back=J(9), people=2, q='budget')
person('an interview', 'I need to be in Goa on 6 January for an interview, coming from Delhi', 'alone', from_='Delhi', go=J(5), people=1, q='budget')
person('a range for a wedding', 'goa from delhi 4 to 8 january for a wedding', from_='Delhi', go=J(4), back=J(8))
person('first week', 'goa', 'delhi', 'first week of jan', q='dates')
person('hinglish return', 'bhai 4 log goa jana h delhi se 4 jan ko 8 ko wapas', from_='Delhi', go=J(4), back=J(8), people=4, q='budget')
person('arrow and devs', 'goa trip, 2 devs, blr->goa 22 jan to 25 jan', from_='Bengaluru', to='Goa', go=J(22), back=J(25), people=2, q='budget')
person('six girls', 'bachelorette in goa!! 6 girls from bangalore', '22nd to 25th january', from_='Bengaluru', go=J(22), back=J(25), people=6, q='budget')
person('a child on the phone', 'GOA GOA GOA', 'delhiii', '4 jan to 8 jan', 'me mom dad', from_='Delhi', go=J(4), people=3, q='budget')
person('airport codes', 'BLR-GOI 22JAN 25JAN 1PAX', from_='Bengaluru', to='Goa', go=J(22), back=J(25), people=1, q='budget')
person('two bros', 'lets goooo goa from delhi 4 jan 8 jan me and 2 bros', from_='Delhi', go=J(4), back=J(8), people=3, q='budget')
person('them two', 'goa', 'delhi', 'jan 4 to jan 8', 'just them two', go=J(4), back=J(8), people=2, q='budget')
person('with two colleagues', 'Goa with 2 colleagues after my night shifts, from Delhi', to='Goa', from_='Delhi', people=3, q='dates')
person('there and back without a dash', 'delhi goa delhi 4 jan 8 jan 1 person', from_='Delhi', to='Goa', go=J(4), back=J(8), people=1, q='budget')
person('glued', 'hiii goa 4-8jan frm dilli 2ppl', from_='Delhi', to='Goa', go=J(4), back=J(8), people=2, q='budget')
person('after a day', 'goa', 'delhi', 'any day after 3 january', go=J(4))
person('never been there', 'never been to goa before! want to go w my roomie from delhi', '4 jan - 8 jan', 'us two', to='Goa', from_='Delhi', go=J(4), people=2, q='budget')
# words that must stay what they are
person('do you know', 'do you know goa', people=2, to='Goa', q='from')
for q, x, w in (('budget', '400 euro', '36000'), ('budget', 'you only say', 'not sure'), ('budget', 'dad says 60000', 'budget 60000'), ('budget', 'USD 500', '45000'), ('budget', '5000 per person', '5000 per person')):
    n += 1; got = bare.write(q, x, NOW, S.rate)[0]
    if got != w: bad.append(x); print('FAIL', x, got)
print(f'people tests: {n - len(bad)} of {n} passed'); sys.exit(bool(bad))
