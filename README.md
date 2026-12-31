# The real trip bill
Team Hot Baldies, IIT Jammu. Produck Quackathon, 31 December 2026.

**Tell us where you want to go. We show the whole price of the trip, and every number says whether it was found, calculated or assumed.** Flights and a room are not the price of a trip: there are also bags, rides, tax, food and a reserve.

## Run it
Needs Python 3.10 or newer and a Produck API key. No other packages.

    export PRODUCK_API_KEY=...
    python3 -m tripbill.serve                                      # the page: http://127.0.0.1:8000
    python3 -m tripbill Delhi Goa 2027-01-08 2027-01-12 2          # add a budget, or --json
    python3 gate.py                                                # the live test
    python3 -m tripbill.talk                                       # talk to it
    for t in tests/test_*.py; do python3 $t; done                  # offline tests

Each paid search uses Produck credits, about 5 to 7 for a bill. `TRIPBILL=save` keeps the answers on your computer, and `TRIPBILL=saved` works from those without calling anyone.

## How it works
1. Everything is searched through Produck (Exa and Tavily). For a flight, code checks each answer and stops when two sellers have the exact day, or after three searches when one has it. Otherwise it goes on, up to five searches. The page shows these steps. The room always gets four searches, because room prices differ more. Frankfurter gives the dollar rate, Open-Meteo the position of the place.
2. Plain code reads the pages, not an AI. It needs the right direction, the exact day and a rupee sign or dollar sign beside the number. When it is unclear what a price means, it is refused.
3. Every line has a low, likely and high number, a label, a source and a date. Missing is "not found", never 0.
4. A line remembers its lookups. Going from 2 to 3 people asks nothing again.
5. The conversation is read by plain code too: a rough bill at once, at most 4 questions, then "what if". Say who travels (comfort, saving, business, an elder) or "a hotel near Baga": the rooms, the flight it suggests and the total follow, with the reason. Only a new area needs new searches.
6. On the page, assumed numbers carry a tag and open to show why. Under "Services" you can turn one off and see what the others still find.

## What we do not promise
- Prices are from stored copies of pages, up to 14 days old. The bill says how old when the page does. Look again before you book.
- Business class is noted, not priced. Whether a hotel has a lift is not checked, and the page says so.
- Trains and free seats are not checked. We never call a trip safe or bookable.
- Food, local travel, rides, bags and fees are assumed, and say so.
- On 12 flights on less common routes and later dates, we found the exact-day fare for 7.

## Status
**The gate passed live, 3 of 3 trips, on 31 December at 10:52 IST** with the code of commit 0a88da9, 9 to 17 seconds per trip and no refused search. The full answer, with a quote and a source for every fare, is in `gate_result.json`. It did not pass at every earlier try: `gate.py` lists what failed and what we changed.

Four other trips were used in earlier runs and then moved out of the main list. Their last live run was at 09:57 IST, on slightly older code:

| Trip | Result |
|---|---|
| Mumbai to Jaipur, 15 to 18 Jan | passed |
| Delhi to Srinagar, 19 to 23 Jan | passed |
| Bengaluru to Jaipur, 29 Jan to 1 Feb | passed |
| Mumbai to Kochi, 22 to 26 Jan | failed: six calls got no answer, so there was no room price |

The code began as a lab prototype on 31 December, after kickoff, and was moved here the same night. AI coding agents wrote it with us.

Font on the page: Anek Latin (Ek Type), SIL Open Font License.
