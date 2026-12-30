"""The gate. One command, live: python3 gate.py   No page before it passes.

Fixed on 31 Dec before the first run. The last two trips were never used while writing the code.
If the code is changed because of a failure on them, they are no longer new: put two others in and say so."""
import datetime as D, json, sys, time
from tripbill import bill, places, services as S
from tripbill.__main__ import show

TRIPS = [('Delhi', 'Goa', '2027-01-08', '2027-01-12', 2), ('Mumbai', 'Jaipur', '2027-01-15', '2027-01-18', 2), ('Delhi', 'Srinagar', '2027-01-19', '2027-01-23', 2)]
LIMIT = 60
LABELS = {'found', 'calculated', 'assumed'}


def check(b, secs):
    x = {l['id']: l for l in b['lines']}
    bad = []
    for k, day in (('flight_out', b['trip']['go']), ('flight_back', b['trip']['back'])):
        if x[k]['likely'] is None: bad.append(f'{k}: not found')
        elif x[k]['date'] != day or 'exact day' not in x[k]['note']: bad.append(f"{k}: {x[k]['date']} is not the exact day {day}")
        elif not x[k]['quote'] or not x[k]['source']: bad.append(f'{k}: no quote or source')
    bad += [f"{l['id']}: label {l['label']}" for l in b['lines'] if l['label'] not in LABELS]
    bad += [f"{l['id']}: low, likely, high out of order" for l in b['lines'] if l['likely'] is not None and not l['low'] <= l['likely'] <= l['high']]
    bad += [f'total {k} does not add up' for k in ('low', 'likely', 'high') if b['total'][k] != sum(l[k] or 0 for l in b['lines'] if l['included'])]
    if secs > LIMIT: bad.append(f'{secs:.0f} s is over {LIMIT} s')
    return bad


def check_change(b2, b3, calls):
    bad = [f'2 to 3 people made {calls} calls'] if calls else []
    for p, q in zip(b2['lines'], b3['lines']):
        moved, may = [p[k] for k in ('low', 'likely', 'high')] != [q[k] for k in ('low', 'likely', 'high')], 'people' in p['depends_on']
        if moved and not may: bad.append(f"{p['id']} changed and should not")
        if p['id'] in ('flight_out', 'flight_back') and p['likely'] and q['likely'] * 2 != p['likely'] * 3: bad.append(f"{p['id']} is not 3/2 of before")
    if [p['id'] for p in b2['lines']] != [q['id'] for q in b3['lines']]: bad.append('the lines are not the same')
    return bad


if __name__ == '__main__':
    out, failed = [], 0
    for t in TRIPS:
        bill.MEMO.clear(); S.CALLS.clear(); t0 = time.time()
        b = bill.make(*t); secs = time.time() - t0; n, refused = len(S.CALLS), sum(not c['ok'] for c in S.CALLS)
        bad = check(b, secs); show(b)
        c = bill.make(*t[:4], 3); bad += check_change(b, c, len(S.CALLS) - n)
        print(f"  {secs:.0f} s, {n} service calls, {refused} failed. {'PASS' if not bad else 'FAIL: ' + '; '.join(bad)}", flush=True)
        failed += bool(bad); out.append(dict(trip=t, seconds=round(secs, 1), calls=n, failed_calls=refused, problems=bad, bill=b))
    json.dump(dict(when=D.datetime.now().astimezone().isoformat(timespec='seconds'), passed=not failed, trips=out), open('gate_result.json', 'w'), ensure_ascii=False, indent=1)
    print(f"\nGATE {'PASSED' if not failed else 'FAILED'}: {len(TRIPS) - failed} of {len(TRIPS)} trips"); sys.exit(bool(failed))
