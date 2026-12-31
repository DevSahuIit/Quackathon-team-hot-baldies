"""Bad (and good) inputs for the trip bill. Data only; run(fare, room) at the end is optional.

CASES: one search result each.
  kind "fare": wanted leg a -> b on `day`. expect = one-way fare per person in rupees for that exact day, None = refuse.
  kind "room": a = place, b = None, `day` = check-in. expect = price per room per night BEFORE tax, None = no found price
               (an undated or other-day price may still feed an "assumed" range, but must not be shown as found).
  also   : other answers that are right too (for example a stay total correctly divided by its nights).
  format : "real"    = the row's wording was seen in saved lab results or quoted by the build chat (numbers may differ),
           "guessed" = layout invented here; replace the text with a real reply before trusting a pass or a fail.
           no key    = made up to show one mistake.
Dollar fares use USD_INR below, so the answer does not move with the live rate. 1% tolerance."""
USD_INR = 90.0
IX, MMT = 'https://www.ixigo.com/delhi-to-goa-flights', 'https://www.makemytrip.com/flights/delhi-goa-cheap-airtickets.html'
EXA = 'https://exa.ai/library/flights/trip/DEL,DXN,HDO-GOI,GOX?date=2027-01-08'
EXP = 'https://www.expedia.co.in/Goa-Hotels.d6051080.Travel-Guide-Hotels'
def F(name, text, expect, url=IX, a='Delhi', b='Goa', day='2027-01-08', **k): return dict(name=name, kind='fare', a=a, b=b, day=day, url=url, text=text, expect=expect, **k)
def H(name, text, expect, url=EXP, a='Goa', day='2027-01-08', **k): return dict(name=name, kind='room', a=a, b=None, day=day, url=url, text=text, expect=expect, **k)

CASES = [
 # ---- fares that must be refused, or read as the right number and not the tempting one
 F('price-first list, next day taken', '₹5,100 8 Jan ₹9,900 9 Jan ₹6,200 10 Jan', None, also=[5100]),
 F('old year in the heading', 'Fares January 2025: 8 January ₹3,900', None),
 F('last year written in the row', 'Delhi to Goa 8 Jan 2026 ₹4,500', None),
 F('old year only in the URL', '8 January ₹3,900', None, url=IX + '-january-2025'),
 F('weekday of another year, before', 'Thu, 8 Jan ₹4,100', None),
 F('weekday of another year, after', '₹4,100 on 8 January, Thursday', None),
 F('reverse direction inside a right URL', 'Return flights Goa to Delhi: 8 Jan ₹3,999', None),
 F('reverse direction by airport code', 'GOI–DEL, January 2027, Fri, Jan 08 2027: From ₹7,517 One Way', None),
 F('both directions on one page', 'Delhi to Goa: Fri, 8 Jan ₹8,256 Sat, 9 Jan ₹7,900. Goa to Delhi: Fri, 8 Jan ₹3,999 Sat, 9 Jan ₹4,200', 8256),
 F('round trip price', 'Round trip fares: 8 Jan ₹14,200 return', None),
 F('date range is a round trip', '8 Jan - 12 Jan ₹15,900 round trip', None),
 F('range end read as the return leg', '8 Jan - 12 Jan ₹15,900 round trip', None, a='Goa', b='Delhi', day='2027-01-12', url='https://www.ixigo.com/goa-to-delhi-flights'),
 F('round trip in the URL only', 'Fri, 8 Jan ₹14,100', None, url='https://www.example.com/round-trip/delhi-goa-delhi'),
 F('total for two travellers', 'Total for 2 travellers 8 Jan ₹16,512', None, also=[8256]),
 F('discount, not a fare', 'Save ₹1,500 on 8 January', None),
 F('discount beside a real fare', 'Fri, 8 Jan ₹8,256. Save ₹1,500 on 8 January with bank cards', 8256),
 F('monthly payment, not a fare', 'Fri, 8 Jan ₹1,376/month, no-cost EMI for 6 months', None),
 F('only a nearby day', 'Thu, 7 Jan ₹6,900 Sat, 9 Jan ₹7,100', None),
 F('no price for the day, next row taken', 'Fri, 8 Jan sold out Sat, 9 Jan ₹7,100', None),
 F('other destination', 'Delhi to Mumbai Fri, 8 Jan ₹4,100', None, url='https://www.example.com/delhi-mumbai-goa-flights'),
 F('no currency', 'Fri, 8 Jan 8256 seats checked', None),
 # ---- Exa flight table: the day is in the URL, prices in dollars
 F('exa: other date in the URL', '| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | DEL → GOI | $92 |', None, url=EXA.replace('01-08', '01-15'), format='real'),
 F('exa: no date in the URL or text', '| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | DEL → GOI | $92 |', None, url=EXA.split('?')[0], format='real'),
 F('exa: URL and text disagree on the day', 'Flights on 15 January 2027\n| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | DEL → GOI | $92 |', None, url=EXA, format='real'),
 F('exa: reverse table', '| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | GOI → DEL | $80 |', None, url='https://exa.ai/library/flights/trip/GOI,GOX-DEL,DXN,HDO?date=2027-01-08', format='real'),
 F('exa: cheaper row to another airport', '| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | DEL → BOM | $45 |\n| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | DEL → GOX | $92 |', 92 * USD_INR, url=EXA, format='real'),
 F('exa: round trip in dollars', 'Round trip, return 2027-01-12\n| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | DEL → GOI | $171 |', None, url=EXA, format='real'),
 F('exa: dollars must not be read as rupees', '| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | DEL → GOI | $92 |', 92 * USD_INR, url=EXA, format='real'),
 # ---- fares that must still pass
 F('good: calendar row with weekday', 'Wed, 6 Jan ₹7,400 Fri, 8 Jan ₹8,256 Sat, 9 Jan ₹9,010', 8256, format='real'),
 F('good: "₹ on date"', 'Cheapest: ₹7,485 on 11 Jan', 7485, url=MMT, day='2027-01-11', format='real'),
 F('good: "Oneway fare on"', '₹ 8,256 Oneway fare on 8 January ₹ 7,900 Oneway fare on 9 January', 8256, url=MMT, format='real'),
 F('good: two-digit year', '₹ 8,256 New Delhi to Goa , 8 Jan IndiGo 6E | 2131 06:10 Fri, 8 Jan 27', 8256, url=MMT, format='real'),
 F('good: Air India Express row', 'Delhi (DEL)to Goa (GOX) Depart: Fri, Jan 08 2027 One Way / Economy From ₹8,789', 8789, url='https://www.airindiaexpress.com/flights/delhi-to-goa', format='real'),
 F('good: Air India Express codes', 'DEL–GOI, Fri, Jan 08 2027: From ₹8,545', 8545, url='https://www.airindiaexpress.com/flights/delhi-to-goa', format='real'),
 F('good: number without a comma', 'fares start from ₹10033 on 8 Jan 2027 with Akasa Air', 10033, format='real'),
 F('good: table row', 'Fri, 8 Jan 2027 | ₹8,713 | IndiGo', 8713, format='real'),
 F('good: month first', 'Jan 7 ₹6,601 Jan 8 ₹8,370 Jan 9 ₹7,020', 8370, format='real'),
 F('good: "Round Trip" is only a menu word', 'One Way | Round Trip | Multi City. Delhi to Goa Fri, 8 Jan ₹8,256', 8256),
 F('good: exa table', '| 6E 5341 | IndiGo (InterGlobe Aviation Ltd) | 05:00 | 07:35 | 2h 35m | DEL → GOI | $88 |', 88 * USD_INR, url=EXA, format='real'),
 # ---- rooms
 H('room: per person', 'Double sharing ₹1,500 per person per night, 8 Jan - 12 Jan 2027', None, also=[3000]),
 H('room: price for three nights', 'Package ₹8,900 for 3 nights, 8 Jan - 11 Jan 2027', None, also=[2966.67]),
 H('room: two rooms', '₹9,000 per night for 2 rooms, 8 Jan - 12 Jan 2027', None, also=[4500]),
 H('room: dorm bed', 'Bed in 8-bed dorm ₹900 per night, 8 Jan - 12 Jan 2027', None),
 H('room: no date', 'Mid-range hotels in North Goa charge ₹2,500–₹4,500 per night.', None, format='real'),
 H('room: discount', 'Save ₹1,500 per night on stays 8 Jan - 12 Jan 2027', None),
 H('room: last digits taken', 'Double room 10,800 INR per night, 8 Jan - 9 Jan 2027', 10800),
 H('expedia: other date', 'The price is ₹12,690 ₹14,974 total includes taxes & fees 13 Jan - 14 Jan 2027', None, format='real'),
 H('expedia: last year', 'The price is ₹12,690 ₹14,974 total includes taxes & fees 8 Jan - 9 Jan 2026', None),
 H('expedia: old price first', 'The price was ₹15,000 The price is ₹12,690 ₹14,974 total includes taxes & fees 8 Jan - 9 Jan 2027', 12690, format='guessed'),
 H('expedia: four-night total beside the nightly price', 'The price is ₹4,000 ₹16,800 total includes taxes & fees 8 Jan - 12 Jan 2027', 4000, format='guessed'),
 H('expedia: only a four-night total', '₹16,800 total includes taxes & fees 8 Jan - 12 Jan 2027', None, also=[4000, 4200], format='guessed'),
 H('expedia: date belongs to the hotel before', 'Hotel A The price is ₹2,100 ₹2,205 total includes taxes & fees 5 Jan - 6 Jan 2027 Hotel B The price is ₹4,000 ₹4,200 total includes taxes & fees 8 Jan - 9 Jan 2027', 4000),
 H('good: expedia, one night', 'The price is ₹12,690 ₹14,974 total includes taxes & fees 13 Jan - 14 Jan 2027', 12690, day='2027-01-13', format='real'),
 H('good: room, plain words', 'Double room ₹3,200 per room per night, 8 Jan - 12 Jan 2027', 3200),
 H('good: room, Indian comma style', 'Villa ₹1,25,000 per night, 8 Jan - 9 Jan 2027', 125000),

 # ---- found by the review of the first gate run
 F('heading counts for the second row too', 'Round trip fares: Thu, 7 Jan ₹14,000 Fri, 8 Jan ₹14,200', None),
 F('two travellers in the heading, second row', 'Total for 2 travellers: Thu, 7 Jan ₹14,000 Fri, 8 Jan ₹16,512', None, also=[8256]),
 F('two adults after the price', 'Fri, 8 Jan ₹16,512 (2 adults)', None, also=[8256]),
 F('a destination we do not know', 'Delhi to Goa from ₹7,000. Delhi to Dubai Fri, 8 Jan ₹12,400', None),
 F('reverse with a hyphen', 'Goa - Delhi: Fri, 8 Jan ₹3,999', None),
 F('checked long ago', 'Fares checked in March 2026. ₹ 3,900 Oneway fare on 8 January', None, url=MMT),
 F('business class', 'Business class: Fri, 8 Jan ₹38,000', None),
 H('expedia: the first number is two nights', 'price is ₹7,000 ₹7,350 total includes taxes & fees 8 Jan - 10 Jan 2027', None, also=[3500]),
 H('expedia: dorm bed', 'Hostel dorm bed price is ₹1,100 ₹1,155 total includes taxes & fees 8 Jan - 9 Jan 2027', None),
 # ---- second review
 F('heading, with the airline between rows', 'Round trip fares: Thu, 7 Jan ₹14,000 IndiGo Fri, 8 Jan ₹14,200 IndiGo', None),
 F('heading, price before date', 'Round trip: ₹14,000 on 7 January ₹14,200 on 8 January', None),
 F('unknown destination with a dash', 'Delhi to Goa from ₹7,000. Delhi - Dubai Fri, 8 Jan ₹12,400', None),
 F('unknown start', 'Frankfurt to Goa Fri, 8 Jan ₹32,400', None),
 F('a good heading ends a bad one', 'Round trip fares: Thu, 7 Jan ₹14,000. One way fares: Fri, 8 Jan ₹8,256', 8256),
 # ---- third review, from the live pages
 F('page made 20 days ago', 'Flight Schedule as on 11 Dec 2026. Fri, 8 Jan ₹4,501', None),
 F('calendar that starts 21 days ago', 'Thu, 10 Dec ₹5,100 Fri, 11 Dec ₹5,200 Fri, 8 Jan ₹4,501', None),
 F('page made three days ago', 'Flight Schedule as on 28 Dec 2026. Fri, 8 Jan ₹8,256', 8256),
 H('expedia: the price already has the tax', 'price is ₹5,025 ₹5,025 total includes taxes & fees 8 Jan - 9 Jan 2027', None),
]

# These three mistakes need more than one page, so they cannot be a row in CASES.
# prices for the same leg and day -> how many separate sellers, and whether the line must be shown as a range (over 1.5 times apart)
SELLERS = [
 dict(name='same site with and without www', found=[('https://www.ixigo.com/x', 7965), ('https://ixigo.com/y', 8432)], sellers=1, range=False),
 dict(name='two pages of one site', found=[('https://www.ixigo.com/x', 7965), ('https://www.ixigo.com/y', 8432)], sellers=1, range=False),
 dict(name='two real sellers', found=[('https://www.ixigo.com/x', 7453), ('https://www.makemytrip.com/y', 7453)], sellers=2, range=False),
 dict(name='far apart', found=[('https://www.ixigo.com/x', 5000), ('https://www.makemytrip.com/y', 7600)], sellers=2, range=True),
]
# lines of a finished bill (None = not found) -> must the gate pass?
BILLS = [
 dict(name='all lines there', lines=dict(flight_out=16512, flight_back=15930, room=16000, transfer=3000, food=5000), total=56442, gate=True),
 dict(name='room missing, sum still adds up', lines=dict(flight_out=16512, flight_back=15930, room=None, transfer=3000, food=5000), total=40442, gate=False),
 dict(name='everything missing but food', lines=dict(flight_out=None, flight_back=None, room=None, transfer=None, food=5000), total=5000, gate=False),
]
# after a full bill for Goa, 8 to 12 Jan, 2 people -> what must be looked up again
CHANGES = [
 dict(name='3 people', change=dict(n=3), lookups=[]),
 dict(name='same month, one week later', change=dict(go='2027-01-15', back='2027-01-19'), lookups=['flight_out', 'flight_back', 'room']),
 dict(name='one more night', change=dict(back='2027-01-13'), lookups=['flight_back', 'room']),
 dict(name='nothing changed, but the room search failed the first time', change={}, failed_first=['room'], lookups=['room']),
]

def ok(case, got):
    if got is None: return case['expect'] is None
    return any(abs(got - v) <= .01 * v for v in [case['expect'], *case.get('also', [])] if v is not None)
def run(fare=None, room=None):
    """fare(case) and room(case) return rupees or None. Prints the failures, returns (passed, tried)."""
    p = n = 0
    for c in CASES:
        f = fare if c['kind'] == 'fare' else room
        if not f: continue
        n += 1
        try: got = f(c)
        except Exception as e: got = repr(e)[:80]
        good = not isinstance(got, str) and ok(c, got); p += good
        if not good: print('FAIL', c['name'], '| wanted', c['expect'], *(['or', c['also']] if 'also' in c else []), '| got', got, '| GUESSED FORMAT' if c.get('format') == 'guessed' else '')
    print(f'{p} of {n} passed'); return p, n
