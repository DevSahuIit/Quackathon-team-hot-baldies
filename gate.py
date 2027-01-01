"""The gate. One command, live: python3 gate.py   No page before it passes.   python3 gate.py more: four other trips.

What happened, 31 Dec:
1. Rules fixed before the first run (commit 04f1e5d). It passed on Goa, Jaipur and Srinagar.
2. A review found holes in the readers and in this file. After the fixes, two fresh trips were added (Kochi, Bengaluru to Jaipur).
   All five failed: our room searches asked for more text than one reply holds.
3. Fixed, and two fresh trips were added again (Bengaluru to Goa, Mumbai to Udaipur). 2 of 7 passed: Produck holds credits for
   every open call, and with 16 calls at once some were refused as "out of credits".
4. With 4 calls at once Udaipur still failed: one refused search held the only fare. Now 3 calls at once and longer waits.
   The trips below were not swapped again, and the readers were not changed after seeing them.
5. The credits then ran out (plain "out_of_credits", no holds). Best result with the final rules: 2 of 3. NOT PASSED YET.
6. A second review, offline: five more fixes in the readers and in this file. Then the live run passed 3 of 3
   (31 Dec, 09:54 IST, commit e54961e). Of the four other trips 3 passed. Kochi failed because six calls got no answer.
7. A check of the saved pages found a fare from a 20 day old page and a trip that lands at the other Mumbai airport.
   Pages older than 14 days are now refused, and a different airport is said. The live run passed 3 of 3 (89b8573).
8. Some room prices already had the tax in them, and we added it again. Those rows are dropped now. The live run passed 3 of 3
   (3a6f1f9), see gate_result.json. 
9. A test of the page: tax on an assumed room and the reserve are now called assumed, a nearby date is a field of its own,
   and taking a line out is counted in one place. Prices are read as before. 
10. Flights are searched step by step and stop when the code has enough. Tested first on 4 new trips, 40 live searches: the same fare on 8 of 8
   flights with 21 searches. A page that two searches returned is now read in both copies. 
11. Styles of travel were added, and the gate failed 2 of 3: one search no longer returned the only page with a fare for Udaipur to Mumbai.
   That search now asks for 8 shorter pages and not 5: the same fare on 3 other flights, and this one found again. 
12. The same fare was missed again at 12:13 IST (commit 21399d9): it was on one page only, and the search dropped it. A sixth search asks five ticket
   sites for the cheapest days of the month. Alone it found the exact day on 6 of 6 routes, and with it 11 of 12 new flights. Then 3 of 3, twice,
   and 4 of 4 of the other trips. The last live run is in gate_result.json.
13. The total now holds only prices with a source: the cheapest seller of each flight, a room and its tax. Our own estimates stand beside it.
   The gate checks that each fare is the first of the offers. The reserve is gone.
14. 8 calls at once and not 3, two rounds of flight searches and not three: 6 to 21 seconds a trip in three runs. In note 4 more calls at once were refused, because
   Produck held the credits of open calls. That did not happen now, and a refused call waits and tries again. At 21:11 IST the gate failed 2 of 3:
   seven calls got no answer, 69 seconds. A try now waits 12 seconds at most, a position 4. Two minutes later 3 of 3.
15. Hotels also from the cards of a list. The gate passed 3 of 3 at 23:55 IST on commit 5df16cf. Afterwards only the choice between two hotels in the chat changed.
16. 1 January 2027, 08:09 IST, with ways to travel, hotels for the exact nights and one change: 3 of 3, 6 to 10 seconds, no failed call. The four other trips: first 18 of 19 calls
   failed for Srinagar, because Produck answered with error pages. A few minutes later 4 of 4. Two of these bills have no named hotel, and the gate lets that pass."""
import datetime as D, json, os, sys, time
from tripbill import bill, services as S
from tripbill.__main__ import show

TRIPS = [('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2), ('Bengaluru', 'Goa', '2027-01-22', '2027-01-25', 2), ('Mumbai', 'Udaipur', '2027-01-14', '2027-01-17', 2)]
MORE = [('Mumbai', 'Jaipur', '2027-01-15', '2027-01-18', 2), ('Delhi', 'Srinagar', '2027-01-19', '2027-01-23', 2),
        ('Mumbai', 'Kochi', '2027-01-22', '2027-01-26', 2), ('Bengaluru', 'Jaipur', '2027-01-29', '2027-02-01', 2)]
LIMIT = 60
LABELS = {'found', 'calculated', 'assumed'}
# from 2 to 3 people the likely number must grow exactly this much: one more seat, a second room, the same car
GROWS = dict(flight_out=1.5, flight_back=1.5, bag=2, booking=1.5, ride_there=1, ride_home=1, room=2, room_tax=2, food=1.5, local=1, activities=1.5, insurance=1.5, seats=1.5)
LOW, HIGH = dict(ride_home=1.5), dict(bag=1.5)  # metro tickets, and a bag for each person, grow with people
LIMIT = 60
LABELS = {'found', 'calculated', 'assumed'}


def check(b, secs):
    x = {l['id']: l for l in b['lines']}
    bad = []
    for k, day in (('flight_out', b['trip']['go']), ('flight_back', b['trip']['back'])):
        if x[k]['likely'] is None: bad.append(f'{k}: not found')
        elif x[k]['date'] != day or 'exact day' not in x[k]['note']: bad.append(f"{k}: {x[k]['date']} is not the exact day {day}")
        elif not x[k]['quote'] or not x[k]['source']: bad.append(f'{k}: no quote or source')
    bad += [f"{l['id']}: label {l['label']}" for l in b['lines'] if l['label'] not in LABELS and l['id'] != 'bag']  # nobody gives us a price for a bag
    bad += [f"{l['id']}: low, likely, high out of order" for l in b['lines'] if l['likely'] is not None and not l['low'] <= l['likely'] <= l['high']]
    bad += [f'total {k} does not add up' for k in ('low', 'likely', 'high') if b['total'][k] != sum(l[k] or 0 for l in b['lines'] if l['included'] and l['label'] != 'assumed')]
    bad += [f'plan {k} does not add up' for k in ('low', 'likely', 'high') if b['plan'][k] != sum(l[k] or 0 for l in b['lines'] if l['included'] and l['label'] == 'assumed')]
    for l in b['lines']:  # the price in the total is the first offer, the cheapest one, and it has a page and its words
        if l['label'] in ('found', 'calculated') and l['likely'] is not None and l['id'] != 'room_tax' and not (l['source'] and l['quote']): bad.append(f"{l['id']}: no page or quote")
        o = l.get('offers')
        p = l.get('chosen') or o and o[0]  # the flight chosen for its value, when its page gives its own price; else the first offer
        if o and o[0]['rs'] != min(x['rs'] for x in o): bad.append(f"{l['id']}: the first offer is not the cheapest")
        if p and (p['url'] != l['source'] or p['quote'] != l['quote']): bad.append(f"{l['id']}: the price is not from the page it names")
        if l.get('chosen') and not (l['chosen']['flight'] in l['quote'] and l['chosen']['flight'] in l['note']): bad.append(f"{l['id']}: the price is not of the flight it names")
        if p and l['id'].startswith('flight') and l['likely'] != p['rs'] * b['trip']['people']: bad.append(f"{l['id']}: not the named price times the people")
    if secs > LIMIT: bad.append(f'{secs:.0f} s is over {LIMIT} s')
    return bad


def check_change(b2, b3, calls):
    bad = [f'2 to 3 people made {calls} calls'] if calls else []
    bad += ['3 people: ' + x for x in check(b3, 0)]
    for p, q in zip(b2['lines'], b3['lines']):
        x = GROWS.get(p['id'])
        if (p['likely'] is None) != (q['likely'] is None): bad.append(f"{p['id']} is missing in one of the two bills")
        elif x and p['likely'] is not None:
            for k, f in dict(low=LOW.get(p['id'], x), likely=x, high=HIGH.get(p['id'], x)).items():
                if abs(q[k] - p[k] * f) > 1: bad.append(f"{p['id']} {k} went from {p[k]} to {q[k]}, not x {f}")
    if [p['id'] for p in b2['lines']] != [q['id'] for q in b3['lines']]: bad.append('the lines are not the same')
    return bad


if __name__ == '__main__':
    more = sys.argv[1:] == ['more']; TRIPS = MORE if more else TRIPS
    if S.mode() == 'saved': sys.exit('The gate must be live. Unset TRIPBILL.')
    os.environ['TRIPBILL'] = 'save'  # still live, and the answers can be used offline afterwards
    if S.tavily('Goa', 1) is None: sys.exit('No gate run: ' + str(S.CALLS[-1]['why']))
    out, failed = [], 0
    for t in TRIPS:
        bill.MEMO.clear(); S.CALLS.clear(); t0 = time.time()
        b = bill.make(*t); secs = time.time() - t0; n, refused = len(S.CALLS), sum(not c['ok'] for c in S.CALLS)
        bad = check(b, secs); show(b)
        c = bill.make(*t[:4], 3); bad += check_change(b, c, len(S.CALLS) - n)
        print(f"  {secs:.0f} s, {n} service calls, {refused} failed {sorted({(c['why'] or str(c['status']))[:90] for c in S.CALLS if not c['ok']}) or ''}. {'PASS' if not bad else 'FAIL: ' + '; '.join(bad)}", flush=True)
        failed += bool(bad); out.append(dict(trip=t, seconds=round(secs, 1), calls=n, failed_calls=refused, problems=bad, bill=b))
    if S.no_credits(): print('The credits ran out during this run, so it says nothing about the code.')
    json.dump(dict(when=D.datetime.now().astimezone().isoformat(timespec='seconds'), passed=not failed, trips=out), open('gate_more.json' if more else 'gate_result.json', 'w'), ensure_ascii=False, indent=1)
    print(f"\nGATE {'PASSED' if not failed else 'FAILED'}: {len(TRIPS) - failed} of {len(TRIPS)} trips"); sys.exit(bool(failed))
