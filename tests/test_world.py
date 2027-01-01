"""python3 tests/test_world.py : places outside our own list, offline. The place answers are real ones from Open-Meteo, prices are made up."""
import datetime as D, json, re, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import bill as B, fares, places as P, rooms, services as S, talk as T, world as W
TODAY, bad, n = D.date.today(), [], [0]
GO = TODAY + D.timedelta(20); BACK = GO + D.timedelta(4)
DATES = f'{GO:%-d %B} to {BACK:%-d %B}'
KNOWN = json.loads((Path(__file__).parent / 'world_places.json').read_text())
asked = []
def call(route, a, timeout=20):
    S.CALLS.append(dict(service='test', ok=True, status=200, why=None))
    if 'geocoding' in route:
        q = a['query']; asked.append(q['name']); land = q.get('countryCode', ''); all_ = KNOWN.get(f"{q['name']}|", [])
        return {'results': KNOWN.get(f"{q['name']}|{land}") or [x for x in all_ if x['country_code'] == land]}  # not recorded for one country: the same answer, only that country
    if 'frankfurter' in route: return {'rate': 25.0}
    q = a['body']['query']; days = [TODAY + D.timedelta(i) for i in range(1, 60)]
    if 'hotel' in q.lower():
        tax = 1.05 if re.search('Ooty|Calangute|Agra|Delhi|Mathura|Vrindavan|Pushkar|Nainital|Rishikesh|Ayodhya|Lonavla|Kochi|Jaipur', q) else 1.276; base = 4000 if tax < 1.1 else 9000
        city = re.sub(r'^(?:3 star hotels in|best hotels in) ', '', q).split(' hotel')[0].split(',')[0].split()[0]
        t = ' '.join(f'The price is ₹{base + i:,} ₹{round((base + i) * tax):,} total includes taxes & fees {d:%-d %b} - {d + D.timedelta(1):%-d %b %Y}' for i, d in enumerate(days))
        return {'results': [{'url': f'https://www.expedia.co.in/{city}-Hotels', 'text': t, 'content': t}]}
    m = re.search(r'(?:flights from )?(.+?) to (.+?) flight', q.replace('cheap flights from ', '')) or re.search(r'from (.+?) to (.+?) (?:January|February|March)', q)
    if not m: return {'results': []}  # trains and buses: no page here
    u, v = (x.split(',')[0].lower().replace(' ', '-') for x in m.groups())
    t = ' '.join(f'{d:%-d %b} ₹21,000' for d in days)
    return {'results': [{'url': f'https://www.ixigo.com/{u}-{v}-flights', 'text': t, 'content': t}]}
S.call, S.rate = call, lambda c: 25.0
ARTICLES = {'machu picchu': ('Machu Picchu', '15th-century Inca citadel in Peru', -13.163, -72.546), 'auli': ('Auli, India', 'Place in Uttarakhand, India', 30.529, 79.570), 'cappadocia': ('Cappadocia', 'Historical region in Central Anatolia, Turkey', 38.658, 34.854), 'wayanad': ('Wayanad district', 'District in Kerala, India', 11.605, 76.083)}  # real answers
ARTICLES['nalanda district'] = ('Nalanda district', 'District of Bihar, India', 25.13, 85.45); ARTICLES['gateway of india'] = ('Gateway of India', 'Monument in Mumbai, India', 18.922, 72.835); ARTICLES['great barrier reef'] = ('Great Barrier Reef', 'Coral reef system off the coast of Queensland, Australia', -18.286, 147.7)
S.famous = lambda name: dict(zip(('name', 'what', 'lat', 'lon'), ARTICLES[name.lower()]), service='Wikipedia') if name.lower() in ARTICLES else None
ROADS = {(27.5, 77.7): (147, 0), (12.0, 93.0): (6, 52), (40.6, 14.2): (6, 33), (36.4, 25.4): (73, 219), (27.6, 91.9): (425, 0), (18.5, 73.9): (148, 0), (30.7, 76.8): (243, 0)}  # real answers of OSRM: km by road, km by ferry
S.road = lambda a, b, name='': next((dict(km=k, ferry=f, hours=3) for p, (k, f) in ROADS.items() if any(W.km(p, x) < 25 for x in (a, b))), None)
def ok(name, x):
    n[0] += 1
    if not x: bad.append(name); print('FAIL', name)
def chat(*said):
    s = T.start(TODAY)
    for m in said: r = T.say(s, m)
    return s, r
CHATS_TO_SHOW = [['Delhi to Dubai ' + DATES + ' for 2 people'], ['Dubai to Bangkok'], ['Trip to Vietnam from Mumbai', 'Hanoi'], ['Birmingham ' + DATES, 'the first'], ['planning Kyoto'], ['Bali'], ['Goa', 'what about Ooty'],
                 ['trip to London, Canada'], ['Goa to Goa'], ['Dubai for 2, budget 90000', DATES, 'no', 'comfort'], ['Goa ' + DATES + ' for 2', 'it will be nice'], ['from Kathmandu to Delhi ' + DATES], ['planning xyzzyq'], ['Agra']]

line = lambda r, i: next(l for l in r['bill']['lines'] if l['id'] == i)
if __name__ == '__main__':
    # which place
    one = lambda name, c=None: W.look(name, c)
    ok('Bali is the island, not the town in West Bengal', one('bali')['code'] == 'ID' and one('bali')['airports'] == ['DPS'])
    ok('London is the big one, and the others are named', one('london')['code'] == 'GB' and 'Canada' in one('london')['others'][0] and {'LHR', 'LGW'} <= set(one('london')['airports']))
    ok('Birmingham is asked', one('birmingham')['kind'] == 'which' and len(one('birmingham')['options']) == 2)
    ok('a country is not a city', one('maldives')['kind'] == 'country' and one('vietnam')['capital'] == 'Hanoi')
    ok('nonsense is unknown', one('xyzzyq')['kind'] == 'unknown')
    ok('no airport of its own', not one('kyoto')['own'] and 'KIX' in one('kyoto')['airports'] and one('ooty')['airports'] == ['CJB'])
    # conversation
    s, r = chat('Delhi to Dubai ' + DATES + ' for 2 people')
    ok('Delhi to Dubai', (s['trip']['from'], s['trip']['to'], s['trip']['people']) == ('Delhi', 'Dubai', 2))
    ok('both flights found', all(line(r, f)['likely'] == 42000 for f in ('flight_out', 'flight_back')))
    ok('no Indian tax abroad', 'GST' not in line(r, 'room_tax')['name'] and abs(line(r, 'room_tax')['likely'] / line(r, 'room')['likely'] - .276) < .01)
    home = chat('Mumbai to Goa ' + DATES + ' for 2 people')[1]
    ok('no Indian amounts abroad', abs(line(r, 'food')['likely'] / line(home, 'food')['likely'] - B.times('Dubai')) < .01 and 'World Bank' in line(r, 'food')['note'] and line(r, 'food')['label'] == 'assumed')
    ok('the visa is open, and said', line(r, 'visa')['likely'] is None and 'visa' in r['bill']['unpriced'] and 'visa' in r['text'] and not r['bill']['complete'])
    ok('no visa inside India', 'visa' not in [l['id'] for l in home['bill']['lines']] and home['bill']['unpriced'] == ['bag'] and 'GST' in line(home, 'room_tax')['name'])
    s, r = chat('Dubai to Bangkok'); ok('neither end in India', (s['trip']['from'], s['trip']['to']) == ('Dubai', 'Bangkok'))
    s, r = chat('Trip to Vietnam from Mumbai'); ok('which city?', r['bill'] is None and 'Hanoi' in r['text'])
    r = T.say(s, 'Hanoi'); ok('the first message is not lost', (s['trip']['from'], s['trip']['to']) == ('Mumbai', 'Hanoi'))
    for a, w in (('the first', 'United Kingdom'), ('Alabama', 'Alabama'), ('2', 'Alabama'), ('England', 'United Kingdom')):
        s, r = chat('Birmingham ' + DATES, a); ok(f'Birmingham, {a}', w in (s['trip']['to'] or '') and s['trip']['go'] == GO)
    s, r = chat('Birmingham ' + DATES, 'for 3 people in Goa'); ok('another answer drops the question', s['trip']['to'] == 'Goa')
    s, r = chat('planning Kyoto'); ok('the airport city is said', 'Osaka' in r['text'] and P.gateway('Kyoto') == 'Osaka')
    s, r = chat('trip to London, Canada'); c = s['trip']['to']; s, r = chat('trip to London')
    ok('two Londons stay two', 'Canada' in c and s['trip']['to'] == 'London' and P.country('London') == 'GB' and P.country(c) == 'CA')
    s, r = chat('Dubai for 2, budget 90000'); ok('a bare name with more', (s['trip']['to'], s['trip']['budget'], s['trip']['people']) == ('Dubai', 90000, 2))
    ok('over budget is said', 'over your budget' in r['text'] or '90,000 is not enough' in r['text'])
    s, r = chat('Goa ' + DATES + ' for 2'); before = s['trip']['to']; T.say(s, 'that would be nice'); ok('nice is a word, not Nice', s['trip']['to'] == before == 'Goa')
    s, r = chat('trip to Nice', 'a nice hotel'); ok('also when Nice is the trip', s['trip']['to'] == 'Nice')
    s, r = chat('trip to nice places'); ok('nice places is no city', s['trip']['to'] is None)
    s, r = chat('Goa', 'what about Ooty'); ok('any town in India', s['trip']['to'] == 'Ooty' and 'Coimbatore' in r['text'] and line(r, 'room')['likely'])
    s, r = chat('Goa to Goa'); ok('the same place twice', r['bill'] is None and 'both Goa' in r['text'])
    s, r = chat('Delhi', 'Dubai'); ok('a start outside India as an answer', s['trip']['from'] == 'Dubai' or s['trip']['to'] == 'Dubai')
    s, r = chat('Delhi to Dubai ' + DATES + ' for 2', 'why is food assumed?'); ok('why works abroad', 'World Bank' in r['text'])
    s, r = chat('planning xyzzyq'); ok('an unknown place', 'Xyzzyq' in r['text'] and r['bill'] is None)
    s, r = chat('Dubai ' + DATES + ' for 2'); r = T.say(s, 'comfort'); ok('comfort abroad uses the price level', B.band('comfort', None, 'Dubai')[1] > 40000 and '20,600' in r['text'])  # the made-up rooms cost 9,000, so there is none
    # faults found by the second agent, with real place answers
    def trip(said, frm, to):
        try: s, r = chat(*said)
        except Exception as e: return ok(f'{said}: {type(e).__name__}', False)
        ok(f"{said}: {s['trip']['from']} to {s['trip']['to']}", (frm is None or s['trip']['from'] == frm) and s['trip']['to'] == to)
        return s, r
    trip(['Delhi to Goa ' + DATES + ' for 2', 'what about Bangkok instead'], 'Delhi', 'Bangkok'); trip(['Delhi to Goa ' + DATES + ' for 2', 'from London'], 'London', 'Goa')
    trip(['Delhi to Dubai ' + DATES + ' for 2', 'what about Goa instead'], 'Delhi', 'Goa')
    for said, to in (('Hong Kong', 'Hong Kong'), ('Cape Town', 'Cape Town'), ('Ho Chi Minh City', 'Ho Chi Minh City'), ('Saigon', 'Ho Chi Minh City'), ('Washington', 'Washington'), ('Mysore', 'Mysuru'), ('Pondicherry', 'Puducherry'), ('Coorg', 'Coorg'),
                     ('Bombay', 'Mumbai'), ('Andaman', 'Port Blair'), ('Monaco', 'Monaco'), ('Macau', 'Macau'), ('Mauritius', 'Mauritius'), ('Colombo', 'Colombo'), ('Barcelona', 'Barcelona'), ('KL', 'Kuala Lumpur'), ('NYC', 'New York'), ('Mexico City', 'Mexico City'), ('Dubai City', 'Dubai')):
        trip(['Delhi to ' + said + ' ' + DATES], 'Delhi', to)
    ok('Washington has its airports', {'DCA', 'IAD'} <= set(P.codes('Washington'))); ok('Manali is the one in the mountains', P.world.look('manali')['region'] == 'Himachal Pradesh')
    trip(['Goa from Singapore ' + DATES], 'Singapore', 'Goa'); trip(['Mumbai Dubai ' + DATES], 'Mumbai', 'Dubai'); trip(['Delhi se Dubai ' + DATES], 'Delhi', 'Dubai')
    s, r = chat('Hyderabad, Pakistan ' + DATES); ok('a named country wins', P.country(s['trip']['to']) == 'PK' and s['trip']['to'] != 'Hyderabad'); trip(['Hyderabad ' + DATES], 'Delhi', 'Hyderabad')
    trip(['South Korea ' + DATES, 'Seoul'], 'Delhi', 'Seoul')
    for said in ('planning a surprise for my wife', 'take us to the mountains', 'south east asia trip', 'trip to relax', 'I want to go to a wedding'):
        s, r = trip([said], None, None) or (None, dict(text='')); ok(f'{said}: asks where', 'Where do you want to go' in r['text'])
    for said, to in (('Benares', 'Varanasi'), ('Banaras', 'Varanasi'), ('Baroda', 'Vadodara'), ('Calicut', 'Kozhikode'), ('Poona', 'Pune'), ('Peking', 'Beijing'), ('Vegas', 'Las Vegas'), ('Salt Lake City', 'Salt Lake City'), ('Bali Indonesia', 'Bali'), ('Bali', 'Bali')):
        trip(['Delhi to ' + said + ' ' + DATES], 'Delhi', to)
    s, r = trip(['Delhi to Paris, Texas ' + DATES], 'Delhi', 'Paris, Texas'); s, r = chat('Delhi to Paris'); ok('Paris alone is in France', P.country(s['trip']['to']) == 'FR')
    s, r = chat('Delhi to Kiev'); ok('no flights to Kyiv, and no airport in another country', r['bill'] is None and 'no airport' in r['text'])
    for said, city in (('trip to Kerala', 'K'), ('trip to Kashmir', 'Srinagar'), ('trip to Ladakh', 'Leh'), ('trip to Tuscany', 'Florence'), ('trip to Himachal', 'Shimla')):
        s, r = chat(said); ok(f'{said}: which city', r['bill'] is None and 'is a region of' in r['text'] and city in r['text'])
    s, r = trip(['Delhi to Mysuru ' + DATES], 'Delhi', 'Mysuru'); ok('hotel pages under the old name count', rooms.about('https://www.expedia.co.in/Mysore-Hotels.d1', P.NAMES['Mysuru']))
    trip(['trip to Kerala', 'Kochi'], 'Delhi', 'Kochi'); s, r = chat('trip to Georgia'); ok('Georgia is a country here', 'whole country' in r['text'])
    for said in ('trip to nowhere', 'planning a college trip'): s, r = chat(said); ok(f'{said}: not priced', r['bill'] is None)
    KNOWN['tinytown|'] = [dict(name='Tinytown', admin1='Ohio', country_code='US', population=900, feature_code='PPL', latitude=40.0, longitude=-83.0)]
    s, r = chat('trip to Tinytown'); ok('a small place is asked first', r['bill'] is None and 'small place' in r['text']); r = T.say(s, 'yes'); ok('and yes takes it', s['trip']['to'] and 'Tinytown' in s['trip']['to'])
    trip(['lets do Singapore'], 'Delhi', 'Singapore'); s, r = chat('Dubai ' + DATES + ' for 2', 'how much is the visa?'); ok('the visa is explained', 'passport' in r['text'])
    down, S.call = S.call, lambda route, a, timeout=20: None if 'geocoding' in route else call(route, a); B.MEMO.clear()
    trip(['Delhi to Vienna ' + DATES], 'Delhi', 'Vienna'); S.call = down  # the lookup is down: our own list of cities answers
    for name in ('birmingham', 'san jose', 'valencia'): ok(f'{name} is still asked', one(name)['kind'] == 'which')
    P.learn(dict(kind='place', name='Noida', asked='noida', region='Uttar Pradesh', code='IN', country='India', currency='INR', spot=(28.58, 77.33), airports=['DEL', 'DXN'], own=True))
    day = dict(go=GO, back=BACK, people=2)
    ok('two towns with one airport go by road', T._problem({'from': 'Delhi', 'to': 'Noida', **day}, TODAY) is None and 15 < B.by_road('Delhi', 'Noida')['km'] < 40 and T._problem({'from': 'Delhi', 'to': 'Dubai', **day}, TODAY) is None)
    ok('a city with the name of its region is a city', one('phuket')['kind'] == 'place' and one('kyoto')['kind'] == 'place')
    # famous places that are not cities: found, or asked. Never another place without a question
    for q, w in (('lombok', 'Lombok Island'), ('palawan', 'Palawan Island')): r = one(q); ok(f'{q} is the island', r['kind'] == 'place' and r['name'] == w)
    for q, w in (('ranthambore', 'Ranthambore National Park'), ('zion national park', 'Zion National Park'), ('isle of skye', 'Isle of Skye'), ('boracay', 'Boracay Island')): r = one(q); ok(f'{q} is asked', r['kind'] == 'which' and r['options'][0]['name'] == w)
    r = one('amarnath'); ok('Amarnath is no suburb of Mumbai', r['kind'] == 'which' and 'Ladakh' in r['options'][0]['label'] and len(r['options']) == 2)
    ok('Periyar is not simply Erode', one('periyar')['kind'] == 'which'); ok('a place on the equator', one('galapagos')['kind'] != 'failed')
    s, r = chat('Delhi to Zion National Park ' + DATES); ok('Zion National Park is not Jerusalem', r['bill'] is None and 'Utah' in r['text']); r = T.say(s, 'yes'); ok('and yes plans it', r['bill'] and 'Zion' in s['trip']['to'])
    for q, land in (('Machu Picchu', 'Peru'), ('Cappadocia', 'Turkey')):
        s, r = chat(f'Delhi to {q} ' + DATES); ok(f'{q} is asked, in {land}', r['bill'] is None and 'Do you mean that one' in r['text'] and land in r['text'] and 'Antarctica' not in r['text'] and 'Norway' not in r['text'])
        r = T.say(s, 'yes'); ok(f'and yes plans {q}', r['bill'] and r['bill']['trip']['place_by'] == 'Wikipedia' and P.country(s['trip']['to']) == {'Peru': 'PE', 'India': 'IN', 'Turkey': 'TR'}[land])
    s, r = chat('Delhi to Auli ' + DATES); ok('Auli, the only one in India, is taken at once and said', r['bill'] and r['text'].startswith('I take Auli') and r['bill']['trip']['place_by'] == 'Wikipedia')
    for q, w in (('Green Park Kanpur', 'Kanpur'), ('Old Town Prague', 'Prague'), ('Queen Victoria Market Melbourne', 'Melbourne')):
        s, r = chat(f'trip to {q} ' + DATES); ok(f'{q}: the city is asked', r['bill'] is None and f'I know {w}' in r['text']); r = T.say(s, 'yes'); ok(f'and yes plans {w}', r['bill'] and s['trip']['to'].startswith(w))
    s, r = chat('Delhi to Golden Gate Bridge ' + DATES + ' for 2'); ok('Golden Gate Bridge is not the town Golden Gate', r['bill'] is None)
    s, r = chat('Delhi to Goa ' + DATES + ' for 2', 'go to bed early'); ok('going to bed is no trip', s['trip']['to'] == 'Goa' and 'Bed' not in r['text'])
    s, r = chat('trip to New York Marathon ' + DATES); ok('the city at the beginning is asked too', r['bill'] is None and 'I know New York' in r['text'])
    for q, w in (('Nalanda', 'Bihar'), ('Gateway of India', 'Mumbai'), ('Great Barrier Reef', 'Queensland')):
        s, r = chat(f'Delhi to {q} ' + DATES); ok(f'{q} is taken, and that is said, when only one place in India has this name; else it is offered first', (r['text'].startswith('I take ') or r['bill'] is None) and w in r['text'].split('2. ')[0])
    ok('LA is Los Angeles', chat('Delhi to LA ' + DATES)[0]['trip']['to'] == 'Los Angeles'); ok('but La Paz is not', 'Los Angeles' not in str(chat('Delhi to La Paz ' + DATES)[0]['trip']['to']))
    s, r = chat('Delhi to Goa ' + DATES + ' for 2', 'go to school'); ok('school is no trip', s['trip']['to'] == 'Goa' and 'Missouri' not in r['text'])
    for q in ('what about mathura from delhi?', 'how about mathura from delhi', 'and mathura from delhi?', 'lets do mathura, from delhi', 'what about mathura from delhi for 2', 'actually, mathura from delhi'):
        s, r = chat('Bengaluru to Goa ' + DATES + ' for 2', q); ok(f'{q}: both cities count', (s['trip']['from'], s['trip']['to']) == ('Delhi', 'Mathura'))
    for q in ('what about 3 people from delhi?', 'what about the flight from delhi?', 'what about leaving from delhi?', 'what about dinner from delhi', 'what about tomorrow from delhi'):
        s, r = chat('Bengaluru to Goa ' + DATES + ' for 2', q); ok(f'{q}: no other place', (s['trip']['from'], s['trip']['to']) == ('Delhi', 'Goa'))
    for q in ('not Goa, Mathura', 'forget Goa, Mathura it is', 'is Mathura cheaper?', 'can we do Mathura instead of Goa', 'same trip but Mathura', 'switch to Mathura', 'we changed our mind, Mathura', 'my wife wants Mathura', 'what would Mathura cost'):
        s, r = chat('Delhi to Goa ' + DATES + ' for 2', q); ok(f'{q}: the new place', s['trip']['to'] == 'Mathura' and s['trip']['people'] == 2)
    for q in ('we want to stay in Jaipur ' + DATES, 'stay at Jaipur, from Delhi'): s, r = chat(q); ok(f'{q}: a destination', (s['trip']['from'], s['trip']['to']) == ('Delhi', 'Jaipur'))
    ok('stay in Jaipur is no new start', chat('Mumbai to Goa ' + DATES, 'can we stay in Jaipur')[0]['trip']['to'] == 'Jaipur')
    for q in ('villa in Goa from Mumbai ', 'guest house in Goa from Mumbai ', 'not Kochi, Goa from Mumbai ', 'Mumbai is home, take us to Goa '):
        s, r = chat(q + DATES); ok(f'{q}: Goa', (s['trip']['from'], s['trip']['to']) == ('Mumbai', 'Goa'))
    for q in ('my sister lives in jaipur', 'jaipur is too cold', 'how far is jaipur', 'my wife is from jaipur', 'flight stops in mumbai?', 'anything but jaipur', 'not mumbai airport', 'goa is too expensive'):
        s, r = chat('Delhi to Goa ' + DATES + ' for 2', q); ok(f'{q}: nothing moves', (s['trip']['from'], s['trip']['to']) == ('Delhi', 'Goa'))
    for q, to in (('why not jaipur?', 'Jaipur'), ('i have been to jaipur, show me kochi', 'Kochi')): ok(q, chat('Delhi to Goa ' + DATES + ' for 2', q)[0]['trip']['to'] == to)
    ok('too expensive still explains the bill', 'largest lines' in chat('Delhi to Goa ' + DATES + ' for 2', 'goa is too expensive')[1]['text'])
    G2 = 'Delhi to Goa ' + DATES + ' for 2'
    for q, people, nights in (('not 4 nights, 5', 2, 5), ('not 4 nights but 5 nights', 2, 5), ('5 nights, not 4', 2, 5), ('not 2 people, 3', 3, 4), ('3 people, not 2', 3, 4), ('not 2, 3 people', 3, 4)):
        t = chat(G2, q)[0]['trip']; ok(q, (t['people'], (t['back'] - t['go']).days) == (people, nights))
    ok('not 90000, 70000', chat(G2 + ', budget 90000', 'not 90000, 70000')[0]['trip']['budget'] == 70000)
    for q, k in (('my friend from mumbai joins', 3), ('two friends from mumbai join', 4)):
        s, r = chat(G2, q); ok(f'{q}: the start stays, and it is said', (s['trip']['from'], s['trip']['people']) == ('Delhi', k) and 'way from Mumbai is not in it' in r['text'])
    for q in ('goa and then jaipur', 'both goa and jaipur'): s, r = chat(G2, q); ok(f'{q}: one place at a time', s['trip']['to'] == 'Goa' and 'Jaipur is not in this' in r['text'])
    s, r = chat(G2, 'add jaipur'); ok('add jaipur: Goa is out, and it is said', s['trip']['to'] == 'Jaipur' and 'Goa is not in this' in r['text'])
    s, r = chat('Goa, Kochi and Jaipur from Delhi ' + DATES); ok('three places at the start', s['trip']['to'] == 'Goa' and 'Kochi and Jaipur are not in this' in r['text'])
    ok('one place says nothing about it', not any('one place' in chat(q)[1]['text'] for q in (G2, 'what about Kochi from Mumbai ' + DATES, 'Goa from Delhi ' + DATES + ', hotel near Calangute')))
    # a building with the name of a city
    ARTICLES.update({n.lower(): (n, 'building in New Delhi', 28.614, 77.228) for n in ('Jaipur House', 'Hyderabad House', 'Patiala House', 'Delhi Gate')})
    for q, a, to in (('Jaipur House', 'Delhi', 'Delhi'), ('Jaipur House', '2', 'Jaipur'), ('Hyderabad House', 'the first', 'Delhi'), ('Patiala House', 'delhi', 'Delhi'), ('Jaipur House', 'no, Goa', 'Goa'), ('Jodhpur Mess', 'yes', 'Jodhpur')):
        s = T.start(TODAY); r = T.say(s, f'Mumbai to {q} {DATES} for 3 people'); ok(f'{q} is asked, not priced', r['bill'] is None and 'the city' in r['text'] or 'Which city' in r['text'])
        T.say(s, a); ok(f'{q}, {a}: {to}, and nothing is lost', (s['trip']['from'], s['trip']['to'], s['trip']['people'], s['trip']['go']) == ('Mumbai', to, 3, GO))
    s, r = chat('Delhi to Goa ' + DATES + ' for 2', 'what about Jaipur House?'); ok('mid chat it is asked too', s['trip']['to'] == 'Goa' and 'Which city' in r['text'])
    s, r = chat('from Jaipur House to Goa ' + DATES, 'Delhi'); ok('as a start', (s['trip']['from'], s['trip']['to']) == ('Delhi', 'Goa'))
    for q, to in (('Bangalore Palace', 'Bengaluru'), ('Mumbai Central', 'Mumbai'), ('Delhi University', 'Delhi'), ('Agra Fort', 'Agra'), ('Delhi Gate', 'Delhi')): ok(f'{q} stays in its city', chat(f'Chennai to {q} ' + DATES)[0]['trip']['to'] == to)
    s, r = chat('Delhi to Goa ' + DATES + ' for 2', 'Mathura for 3 people'); ok('new place and more people', (s['trip']['to'], s['trip']['people']) == ('Mathura', 3))
    for q in ('is it cheaper?', 'not goa', 'try baga', 'i want calangute', 'my wife wants a pool', 'so nice', 'show me hotels', 'no breakfast', 'ok saving then', 'try surprise'):
        ok(f'{q}: still Goa', chat('Delhi to Goa ' + DATES + ' for 2', q)[0]['trip']['to'] == 'Goa')
    s, r = chat('Bengaluru to Goa ' + DATES + ' for 2', 'make it tawang from guwahati'); ok('no price is never called 0', s['trip']['to'] == 'Tawang' and '₹0' not in r['text'] and (r['bill']['total']['likely'] or 'no price' in r['text']))
    for q, city in (('hmm goa is too costly, what does jaipur cost', 'Jaipur'), ('ok scrap that. singapore please', 'Singapore'), ('would mathura be cheaper than goa?', 'Mathura'),
                    ('replace goa with mathura', 'Mathura'), ('kids want singapore', 'Singapore'), ('goa is boring, jaipur?', 'Jaipur'), ('my wife prefers jaipur', 'Jaipur')):
        s, r = chat('Bengaluru to Goa ' + DATES + ' for 2', q); ok(f'{q}: the new place', s['trip']['to'] == city)
    for q in ('i live near jaipur', 'goa is fine', 'goa is nice, any wifi?', 'my mother wants a quiet room', 'we want breakfast', 'is it safe?', 'goa is hot, right?'):
        s, r = chat('Bengaluru to Goa ' + DATES + ' for 2', q); ok(f'{q}: still Goa', s['trip']['to'] == 'Goa')
    for q, frm, to in (('not jaipur', 'Delhi', 'Goa'), ('not jaipur but udaipur', 'Delhi', 'Udaipur'), ('i changed my mind, mumbai is where we start', 'Mumbai', 'Goa'), ('my friend in mumbai likes goa', 'Delhi', 'Goa'),
                       ('Goa is nice, but Jaipur?', 'Delhi', 'Jaipur'), ('goa or jaipur?', 'Delhi', 'Jaipur'), ('forget it, delhi is home', 'Delhi', 'Goa'), ('Manali for 3 people', 'Delhi', 'Manali'), ('switch to Manali', 'Delhi', 'Manali')):
        s, r = chat('Delhi to Goa ' + DATES + ' for 2', q); ok(f'{q}: {frm} to {to}', (s['trip']['from'], s['trip']['to']) == (frm, to) and 'same' not in r['text'])
    s, r = chat('Delhi to Goa ' + DATES + ' for 2', 'switch to Blorptown'); ok('an unknown place is named, and the trip stays', 'Blorptown' in r['text'] and 'I kept' in r['text'] and s['trip']['to'] == 'Goa')
    ok('an agent can confirm by the full name', T.confirmed('Machu Picchu (15th-century Inca citadel in Peru)') and T.confirmed('Machu Picchu (a pizza place)') is None)
    ok('Goa has no famous place service', chat('Mumbai to Goa ' + DATES)[1]['bill']['trip']['place_by'] is None)
    KNOWN.setdefault('dinner|', [dict(name='Dinner Island', admin1='Florida', country_code='US', feature_code='ISL', latitude=29.7, longitude=-81.3)]); s, r = chat('Delhi to Goa ' + DATES + ' for 2', 'ok lets go to dinner'); ok('dinner is no island', 'Island' not in r['text'] and s['trip']['to'] == 'Goa')
    ARTICLES.pop('wayanad'); s, r = chat('Delhi to Wayanad ' + DATES); ok('an unknown place: the town near it', 'near' in r['text'] and r['bill'] is None); r = T.say(s, 'Kochi'); ok('then it is planned', r['bill'] and s['trip']['to'] == 'Kochi' and str(s['trip']['go']) == str(GO))
    # by road: near places without a big airport
    ids = lambda r: {l['id'] for l in r['bill']['lines']}
    s, r = chat('okay i want to travel to mathura'); ok('Mathura gets a bill at once', s['trip']['to'] == 'Mathura' and r['bill'] and 'by road' in r['text'] and 120 < r['bill']['trip']['road'] < 220)
    ok('by road there is no flight, bag, seat or airport', 'road_out' in ids(r) and not ids(r) & {'flight_out', 'flight_back', 'bag', 'booking', 'ride_there', 'ride_home', 'seats'} and r['bill']['fit'] is None)
    ok('the road price is ours, and says so', line(r, 'road_out')['label'] == 'assumed' and 'No timetable' in line(r, 'road_out')['note'] and line(r, 'road_out')['low'] < line(r, 'road_out')['likely'])
    ok('no missing flight is said', not {'flight_out', 'flight_back'} & set(r['bill']['missing']))
    r = T.say(s, 'from Mumbai'); ok('from far away it is a flight again', 'flight_out' in ids(r) and r['bill']['trip']['road'] is None and 'Delhi' in r['text']); r = T.say(s, 'undo'); ok('and undo goes back to the road', 'road_out' in ids(r))
    r = T.say(s, 'add seats'); ok('no seats by road', 'by road' in r['text']); r = T.say(s, 'we are 3 with my grandmother'); ok('an elder by road', 'seats' not in r['text'] and line(r, 'road_out')['low'] == line(r, 'road_out')['likely'])
    for a, b in (('Delhi', 'Vrindavan'), ('Jaipur', 'Pushkar'), ('Delhi', 'Nainital'), ('Delhi', 'Agra'), ('Delhi', 'Rishikesh'), ('Dubai', 'Abu Dhabi')):
        s, r = chat(f'{a} to {b} {DATES}')
        if r['question'] is None and r['bill'] is None or s.get('open'): r = T.say(s, 'yes')
        ok(f'{a} to {b} by road', s['trip']['to'] == b and r['bill'] and r['bill']['trip']['road'])
    ok('known cities still fly', not chat('Delhi to Jaipur ' + DATES)[1]['bill']['trip']['road'] and not chat('Mumbai to Goa ' + DATES)[1]['bill']['trip']['road'])
    s, r = chat('i want to visit ayodhya'); ok('an airport with another name', P.codes(P.gateway('Ayodhya')) == ['AYJ'])
    s, r = chat('Delhi to Mathura ' + DATES); ok('the real road, not our guess', r['bill']['trip']['road'] == 147 and 'OpenStreetMap' in line(r, 'road_out')['note'])
    s, r = chat('Port Blair to Havelock Island ' + DATES); s, r = (s, T.say(s, 'yes')) if s.get('open') else (s, r); ok('a ferry is no road', r['bill'] and r['bill']['trip']['road'] == 6 and 'ferry' in r['bill']['unpriced'] and 'ferry' in r['text'])
    s, r = chat('Delhi to Havelock Island ' + DATES); s, r = (s, T.say(s, 'yes')) if s.get('open') else (s, r); ok('also after a flight', r['bill'] and 'ferry' in r['bill']['unpriced'] and line(r, 'ride_there')['likely'] < 2500)
    s, r = chat('Athens to Santorini ' + DATES); s, r = (s, T.say(s, 'yes')) if s.get('open') else (s, r); ok('the sea between two airports: a flight', r['bill'] and not r['bill']['trip']['road'])
    ok('every place of our own list has a position', not [p for p in P.FIXED if P.where(p) is None])
    for a, b in (('Srinagar', 'Gulmarg'), ('Srinagar', 'Pahalgam'), ('Bagdogra', 'Darjeeling')): ok(f'{a} to {b} by road', (chat(f'{a} to {b} ' + DATES)[1]['bill'] or {'trip': {'road': None}})['trip']['road'])
    ok('near big cities go by road', chat('Mumbai to Pune ' + DATES)[1]['bill']['trip']['road'] == 148 and chat('Delhi to Chandigarh ' + DATES)[1]['bill']['trip']['road'] == 243)
    s, r = chat('Mumbai to Pune ' + DATES, 'by plane'); ok('unless a plane is wanted', r['bill']['trip']['road'] is None and 'flight_out' in ids(r)); r = T.say(s, 'can we go by car?'); ok('and back', r['bill']['trip']['road'] == 148)
    s, r = chat('Delhi to Jaipur ' + DATES + ' for 2', 'can we go by car?'); ok('by car on request', r['bill']['trip']['road'] and 'road_out' in ids(r)); r = T.say(s, 'what about Goa'); ok('another place starts fresh', s['trip']['by'] is None)
    s, r = chat('Delhi to Dubai ' + DATES, 'can we go by car?'); ok('no car to Dubai', 'too far' in r['text'] and 'flight_out' in ids(r))
    s, r = chat('Lonavala'); ok('a misspelled name alone', 'Did you mean Lonavla' in r['text'])
    s, r = chat('thanks'); ok('thanks is no place', 'Did you mean' not in r['text'])
    s, r = chat('Delhi'); ok('our own start as the destination', r['bill'] is None and 'start from' in r['text'])
    s, r = chat('Mumbai to Lonavala'); ok('a spelling mistake is asked', 'Did you mean Lonavla' in r['text']); r = T.say(s, 'yes'); ok('and yes plans it', s['trip']['to'] == 'Lonavla' and s['trip']['from'] == 'Mumbai' and r['bill']['trip']['road'])
    # pages: another route on the same page is still refused
    page = lambda t, u='https://www.ixigo.com/x': [f['rs'] for f in fares.page_fares(u, t, 'Delhi', 'Dubai', GO)]
    g = f'{GO:%-d %b}'
    ok('the route asked for', page(f'Delhi to Dubai {g} ₹21,000') == [21000])
    ok('the other direction', page(f'Dubai to Delhi {g} ₹21,000') == []); ok('another city', page(f'Delhi to Bangkok {g} ₹21,000') == [] and page(f'Delhi to Helsinki {g} ₹21,000') == [])
    ok('Goa does not take a fare to Dubai', fares.page_fares('https://www.ixigo.com/x', f'Delhi to Dubai {g} ₹21,000', 'Delhi', 'Goa', GO) == [])
    ok('a range of days is a return trip', page(f'DEL–DXB, {GO:%-d %b %Y} – {BACK:%-d %b %Y}: From INR30,363') == [])
    euro = lambda t: [f['rs'] for f in fares.page_fares('https://www.wizzair.com/x', t, 'Delhi', 'Dubai', GO)]
    ok('an airline row in its own currency', euro(f'DEL–DXB, {GO:%-d %b %Y}: From EUR100 ') == [2500])
    ok('not the other way, not a return trip, not an unknown currency', euro(f'DXB–DEL, {GO:%-d %b %Y}: From EUR100 ') == euro(f'DEL–DXB, {GO:%-d %b %Y} – {BACK:%-d %b %Y}: From EUR100 ') == euro(f'DEL–DXB, {GO:%-d %b %Y}: From QQQ100 ') == [])
    short = f'The price is ₹6,628 ₹6,628 ₹8,020 total {GO:%-d %b} - {GO + D.timedelta(1):%-d %b %Y}'
    ok('a room page that only says total', len(rooms.dated('https://www.expedia.co.in/Tokyo-Hotels', short, TODAY, 1.4)) == 1 and rooms.dated('https://www.expedia.co.in/Goa-Hotels', short, TODAY) == [])
    print(f'world tests: {n[0] - len(bad)} of {n[0]} passed'); sys.exit(bool(bad))
