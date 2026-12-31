"""Decides which search to ask next for a flight. Ask, let the code check the answer, stop or ask the next.

The readers in fares.py do not change: this file only chooses the searches and hands over the pages.
Rule: we want the cheapest seller. Stop only when the two cheapest sellers have the exact day at the same price, at most 1% apart. Else ask all of them:
stopping at any two sellers missed a cheaper one on Delhi to Goa (8,825 and not 8,256)."""
import time
from . import fares

# number in fares.searches(), service, what we ask it for
ASK = {2: ('Exa', 'the calendars of ixigo and MakeMyTrip'), 0: ('Exa', 'pages about that day'), 1: ('Exa', "the airline's own page"),
       5: ('Exa', 'the cheapest days on five ticket sites'), 4: ('Tavily', 'the calendars of six sellers'), 3: ('Tavily', 'fares for that month'), 6: ('Ignav', 'every flight of that day, live')}
EXTRA, LIMIT = 6, 9.5  # an extra source, asked first and read last: when it fails, or is not there 9.5 seconds after the start, the bill is made without it
ROUNDS = [(2, 0, 5), (1, 4, 3)]  # one search never gave two sellers in 14 flights, and two were rarely enough, so the first ones go together: a round less to wait for
SAME = 1.01  # two sellers this close have the same fare
NOW = []  # the steps of the bill being made, for the page to show while it waits


def _found(pages, leg, usd):
    c = fares.choose(pages, *leg, usd) if pages else None
    return c if c and 'likely' in c else None


def flight(leg, usd, submit):
    """leg = (from, to, day), usd = gives the rate of the dollar, needed only to read the pages, submit = pool.submit. Returns (pages, did every search answer, steps)."""
    asks, pages, steps, whole, sellers, best = fares.searches(*leg), [], [], True, 0, None
    ask = lambda i: (i, dict(leg=f'{leg[0]} to {leg[1]}', service=ASK[i][0], asked=ASK[i][1], found=None, answered=None), submit(asks[i]))
    start, extra, stop = time.time(), ask(EXTRA), None
    for turn in [*ROUNDS, None]:
        if turn and stop: continue
        jobs = [ask(i) for i in turn] if turn else [extra]
        steps += [step for _, step, _ in jobs]; NOW.extend(step for _, step, _ in jobs)  # shown as asked, filled in when the answer is read
        for i, step, job in jobs:
            try: got = job.result(max(.1, start + LIMIT - time.time())) if i == EXTRA else job.result()
            except TimeoutError: got = None
            rate = usd()
            alone = _found(got, leg, rate)
            pages += got or []
            best = _found(pages, leg, rate)
            now = best['sellers'] if best and best['exact'] else 0
            if got is None: said, whole = 'no answer', whole and i == EXTRA
            elif not alone: said = 'no fare near that day'
            elif not alone['exact']: said = f"only a nearby day, {alone['day']}"
            elif now > sellers: said = f"the exact day, {now} seller{'s' if now > 1 else ''} so far"
            else: said = 'the exact day, but no new seller'
            sellers = now
            step.update(found=said, answered=got is not None)
        if turn and sellers > 1 and best['offers'][1]['rs'] <= SAME * best['offers'][0]['rs']:
            stop = 'the two cheapest sellers have the same price for this day'
    why = stop or (f"all searches used, cheapest of {sellers} seller{'s' if sellers > 1 else ''}" if sellers else 'all searches used, no fare for this day' if not best else 'all searches used, only a nearby day')
    steps.append(dict(leg=f'{leg[0]} to {leg[1]}', stopped=why, searches=len(steps), of=len(asks))); NOW.append(steps[-1])
    return pages, whole, steps
