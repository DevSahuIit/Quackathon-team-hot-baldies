# The real trip bill
Team Hot Baldies, IIT Jammu. Produck Quackathon, 31 December 2026.

**Tell us where you want to go. We show the whole price of the trip, and every number says whether it was found, calculated or assumed.** Flights and a room are not the price of a trip: there are also bags, rides, tax, food and a reserve.

## Run it
Needs Python 3.10 or newer and a Produck API key. No other packages.

    export PRODUCK_API_KEY=...
    python3 -m tripbill Delhi Goa 2027-01-08 2027-01-12 2          # add a budget, or --json
    python3 gate.py                                                # the live test
    python3 -m tripbill.talk                                       # talk to it
    for t in tests/test_*.py; do python3 $t; done                  # offline tests

Each paid search uses Produck credits, about 7 for a bill. `TRIPBILL=save` keeps the answers on your computer, and `TRIPBILL=saved` works from those without calling anyone.

## How it works
1. Five searches for each flight and four for the room run through Produck (Exa and Tavily). Frankfurter gives the dollar rate, Open-Meteo the position of the place.
2. Plain code reads the pages, not an AI. It needs the right direction, the exact day and a rupee sign or dollar sign beside the number. When it is unclear what a price means, it is refused.
3. Every line has a low, likely and high number, a label, a source and a date. Missing is "not found", never 0.
4. A line remembers its lookups. Going from 2 to 3 people asks nothing again.
5. The conversation is read by plain code too: a rough bill at once, at most 3 questions, then "what if".

## What we do not promise
- Prices are from search results, so they can be hours or days old. Look again before you book.
- Trains and free seats are not checked. We never call a trip safe or bookable.
- Food, local travel, rides, bags and fees are assumed, and say so.
- On 12 flights on less common routes and later dates, we found the exact-day fare for 7.

## Status
**The gate has not passed yet with the final rules.** Best full run: 2 of 3 trips. `gate.py` says what happened in each run.

Four other trips were used in earlier runs and then moved out of the main list. Their last results, from a run where Produck refused 2 to 5 searches per trip for credits:

| Trip | Last result |
|---|---|
| Mumbai to Jaipur, 15 to 18 Jan | passed |
| Delhi to Srinagar, 19 to 23 Jan | failed: the room had to be searched again for 3 people |
| Mumbai to Kochi, 22 to 26 Jan | failed: return fare only for a nearby day |
| Bengaluru to Jaipur, 29 Jan to 1 Feb | failed: outward fare only for a nearby day |

Run them again with `python3 gate.py more`.
 The code began as a lab prototype on 31 December, after kickoff, and was moved here the same night. AI coding agents wrote it with us.
