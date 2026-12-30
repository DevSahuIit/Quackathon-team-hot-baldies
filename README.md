# The real trip bill
Team Hot Baldies, IIT Jammu. Produck Quackathon, 31 December 2026.

**Tell us where you want to go. We show the whole price of the trip, and every number says whether it was found, calculated or assumed.** Flights and a room are not the price of a trip: there are also bags, rides, tax, food and a reserve.

## Run it
Needs Python 3.10 or newer and a Produck API key. No other packages.

    export PRODUCK_API_KEY=...
    python3 -m tripbill Delhi Goa 2027-01-08 2027-01-12 2          # add a budget, or --json
    python3 gate.py                                                # the live test
    python3 tests/test_bad_inputs.py && python3 tests/test_bill.py # offline tests

## How it works
1. Five searches for each flight and four for the room run through Produck (Exa and Tavily). Frankfurter gives the dollar rate, Open-Meteo the position of the place.
2. Plain code reads the pages, not an AI. It needs the right direction, the exact day and a rupee sign or dollar sign beside the number. When it is unclear what a price means, it is refused.
3. Every line has a low, likely and high number, a label, a source and a date. Missing is "not found", never 0.
4. A line remembers its lookups. Going from 2 to 3 people asks nothing again.

## What we do not promise
- Prices are from search results, so they can be hours or days old. Look again before you book.
- Trains and free seats are not checked. We never call a trip safe or bookable.
- Food, local travel, rides, bags and fees are assumed, and say so.
- On 12 flights on less common routes and later dates, we found the exact-day fare for 7.

## Status
**The gate has not passed yet with the final rules.** `gate.py` says what happened in each run. The code began as a lab prototype on 31 December, after kickoff, and was moved here the same night. AI coding agents wrote it with us.
