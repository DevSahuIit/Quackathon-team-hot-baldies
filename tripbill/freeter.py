"""A small secret: type "freeter". The lowest honest price of the trip on the bill: sleeper train, dorm bed, thali, bus.

It only writes a message. The bill on the page is not changed and nothing is searched."""
import datetime as D
from . import bill as B, places

# Sleeper class, Mail and Express trains: up to this many km, this base fare. Railway Board circular 24 of 2025, valid from 26 December 2025.
FARE_LIST = 'https://www.staffnews.in/wp-content/uploads/2026/01/CC_24_2025-Revised-Rail-Fare-26-12-2025.pdf'
SLEEPER = [tuple(map(int, x.split(':'))) for x in """
    200:130 205:146 210:148 215:150 220:153 225:156 230:158 235:162 240:164 245:166 250:168 255:170 260:172 265:173 270:177 275:181 280:183 285:185
    290:187 295:190 300:192 310:196 320:201 330:206 340:211 350:216 360:221 370:225 380:231 390:234 400:237 410:242 420:247 430:254 440:258 450:262
    460:267 470:271 480:277 490:282 500:286 510:301 520:306 530:310 540:314 550:319 560:321 570:325 580:331 590:335 600:337 610:342 620:346 630:350
    640:357 650:360 660:364 670:368 680:373 690:376 700:379 710:385 720:388 730:393 740:397 750:401 760:403 770:407 780:411 790:415 800:417 810:422
    820:425 830:429 840:434 850:437 860:441 870:444 880:449 890:452 900:454 910:457 920:461 930:465 940:468 950:472 960:476 970:480 980:484 990:488
    1000:489 1025:498 1050:506 1075:514 1100:520 1125:530 1150:536 1175:545 1200:550 1225:560 1250:566 1275:576 1300:581 1325:590 1350:596 1375:605
    1400:611 1425:620 1450:627 1475:635 1500:641 1525:650 1550:658 1575:667 1600:672 1625:681 1650:687 1675:696 1700:701 1725:711 1750:717 1775:726
    1800:732 1825:742 1850:749 1875:757 1900:763 1925:772 1950:778 1975:786 2000:792 2025:800 2050:805 2075:811 2100:814 2125:821 2150:825 2175:832
    2200:836 2225:842 2250:846 2275:853 2300:856 2325:863 2350:868 2375:874 2400:879 2425:885 2450:889 2475:897 2500:899 2550:910 2600:919 2650:931
    2700:941 2750:951 2800:962 2850:974 2900:984 2950:995 3000:1005 3050:1016 3100:1026 3150:1036 3200:1046 3250:1058 3300:1068 3350:1079 3400:1090
    3450:1100 3500:1110 3550:1122 3600:1131 3650:1143 3700:1154 3750:1163 3800:1173 3850:1184 3900:1195 3950:1205 4000:1216 4050:1228 4100:1237
    4150:1248 4200:1259 4250:1270 4300:1279 4350:1291 4400:1301 4450:1311 4500:1322 4550:1333 4600:1342 4650:1354 4700:1364 4750:1375 4800:1386
    4850:1397 4900:1407 4950:1418 5000:1427
""".split()]
KM = {frozenset(('Delhi', 'Goa')): 2174}  # Goa Express to Madgaon. Other routes: straight line x 1.24, so only about right.
NO_TRAIN = {'Leh', 'Port Blair', 'Srinagar', 'Gulmarg', 'Pahalgam'}
MEAL, SPEED = 80, 55  # a veg meal on the train; km an hour with all stops, as the Goa Express does


def fare(km):
    """One way with reservation (20) and superfast charge (30), rounded to 5 rupees like the ticket."""
    t = next((f for upto, f in SLEEPER if km <= upto), SLEEPER[-1][1]) + 50
    return t if t % 5 == 0 else t - 1 if t % 10 in (1, 6) else t + 5 - t % 5


def cost(trip):
    """For one person: lines of (name, low, likely, high), and the hours on the train each way. None where no train goes."""
    a, b = places.gateway(trip['from']), places.gateway(trip['to'])
    if a == b or {places.country(trip['from']), places.country(trip['to'])} != {'IN'} or NO_TRAIN & {a, b, trip['from'], trip['to']}: return None
    known = KM.get(frozenset((a, b)))
    km = known or round(B.road_km(*(places.SPOT[places.codes(c)[0]] for c in (a, b))) / 1.35 * 1.24)
    hours, nights, month = round(km / SPEED), trip['nights'], D.date.fromisoformat(trip['go']).month
    meals = 2 * max(1, round(hours / 8))
    bed = {12: 1900, 1: 1200}.get(month, 750)  # average dorm bed in Goa by month, Hostelz, read 31 December 2026
    L = [('Sleeper train, both ways', 2 * fare(km), 2 * fare(km), 2 * fare(km if known else km * 1.4)), (f'{meals} meals on the train', *[MEAL * meals] * 3),
         (f'Dorm bed, {nights} nights', 500 * nights, bed * nights, round(bed * 1.5) * nights), ('Thali and poha', *[x * (nights + 1) for x in (350, 500, 800)]), ('Local buses', *[x * (nights + 1) for x in (60, 100, 150)])]
    L.append(('10% for surprises', *[round(sum(l[i] for l in L) / 10) for i in (1, 2, 3)]))
    return L, hours, bool(known)


def say(bill, rs):
    t = bill['trip']; got = cost(t)
    if not got: return f"Freeter mode found! But I know no direct sleeper train between {t['from']} and {t['to']}, so I have no honest lowest price for it."
    L, hours, known = got
    low, likely, high = (sum(l[i] for l in L) for i in (1, 2, 3)); n = t['people']; less = bill['total']['likely'] - likely * n
    who = {1: 'you', 2: 'both of you'}.get(n, f'all {n} of you')
    out = [f"Freeter mode found! Rich in time, low on cash. About {rs(likely)} a person, between {rs(low)} and {rs(high)}" + (f', so {rs(likely * n)} for {who}.' if n > 1 else '.')]
    out.append('For each person:')
    out += [f'{name}: {rs(mid)}' for name, _, mid, _ in L]
    if less > 0 and not bill['missing']: out.append(f"That is {rs(less)} less than your bill, for about {hours} hours on a train each way.")
    else: out.append(f'You sit on a train for about {hours} hours each way.')
    out.append('The train fare follows the official table' + ('' if known else ', with a distance I estimated') + ". Beds, food and buses are my estimates from Goa prices. I did not check if a berth is free." + (' With an elder I would not do this.' if t['elder'] else ''))
    return '\n'.join(out) + '\nYour bill stays as it was.'
