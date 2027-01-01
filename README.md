# The real trip bill

Say where you want to go and what you can spend. Bille, our Royal butler, finds the best value for it, and every price in the total has its page. Team Hot Baldies, IIT Jammu, for the Produck Quackathon.

<img src="media/page.gif" width="820" alt="Delhi to Goa for 30,000 rupees: Bille finds a cheaper room, compares the bus, plans three days, and adds a friend">

Goa for ₹30,000: the first plan costs more, so Bille looks for a way that fits. The recording runs three times as fast, and the prices are saved answers of real searches.

## Architecture

![From words to a bill](media/architecture.png)

- **Trip reader:** takes normal sentences, also with typing mistakes, and asks only for what is missing. Plain code, no AI model.
- **Searches:** go through [Produck](https://produck.dev) at the same time. For roads, exchange rates and famous places the app asks Produck which services there are, tries them and checks the answer.
- **Price reader:** takes a price only with the right direction, the day and the currency beside it. Two sellers have to agree, else it searches more.
- **The bill:** the total holds only prices with a source. Food and rides are our own estimate and stand beside it. Not found is never 0.
- **Find a way:** when the budget is too small, it prices other days, a train or a bus, also with one change, a cheaper room or one night less. It says what you give up, and you say what must stay.

## Results

Seven trips inside India, searched live on 1 January 2027 with the version in this repo.

| 7 trips, 2 people, 3 to 4 nights | |
|---|---|
| Flights with a price for the exact day | 14 of 14, each at two sellers or more |
| Trips with a hotel we can name | 5 of 7. For Srinagar and one Jaipur trip there was only an average price, so the room is not in the total |
| Time for a bill | 6 to 11 seconds |
| Searches for a bill | 13 to 19 |

In the first try of that morning Produck gave errors for the Srinagar trip, and its bill stayed empty. The numbers are from the repeat a few minutes later. All bills, with a quote and a source for every fare, are in `gate_result.json` and `gate_more.json`.

## What does not work yet

- Hotel prices are often from a nearby day, not your nights. The bill says which day.
- Train and bus fares have no date, free seats are not checked, and with one change the times of the two parts are not matched.
- A price of today counts first, then one of the last three days, then an older page, and the bill says how old each one is when the page tells. When a price service does not answer, its last good answer comes back, at most 14 days old. We say "cheapest we found", never "best price". Look again before you book.
- It works best inside India. Abroad a fare is often not found.
- To speak with Bille, open the page on `localhost` and run `pip install faster-whisper` once: your voice is then turned into text on your own computer, in any browser. Without it, Chrome and Edge use their own speech service. Tested with recorded voices through the browser's microphone, not yet with people in a noisy room.
- It does not book anything.

More in [docs/DETAILS.md](docs/DETAILS.md).

## Run it

You need Python 3.10 or newer and a Produck API key. No other packages, only speaking needs one.

```bash
export PRODUCK_API_KEY=...
python3 -m tripbill.serve                                 # the page: http://127.0.0.1:8000
python3 -m tripbill Delhi Goa 2027-01-08 2027-01-12 2     # one bill in the terminal
python3 gate.py                                           # the live test, "more" for four other trips
for t in tests/test_*.py; do python3 $t; done             # offline tests
```

A bill uses Produck credits for each search. `TRIPBILL=save` keeps the answers on your computer, and `TRIPBILL=saved` works from those without asking anyone. Google Maps, live flight times and Google Hotels also need the Produck program on your computer, linked to an account.

The same bill is a tool for other AI agents (MCP):

```bash
claude mcp add trip-bill -e PRODUCK_API_KEY=$PRODUCK_API_KEY -e PYTHONPATH=$PWD -- python3 -m tripbill.agent
```

## What is where

| folder | content |
|---|---|
| `tripbill/` | the app: `talk.py` and `wants.py` read the words, `fares.py`, `rooms.py` and `ground.py` the prices, `bill.py` adds up, `cheaper.py` finds a way |
| `web/` | the page, `bot.js` is Bille |
| `tests/` | offline tests, they spend nothing |
| `tools/` | scripts that made the lists of cities and pictures |
| `docs/` | [write-up](docs/WRITEUP.md), [details](docs/DETAILS.md), the [video](docs/VIDEO.md) and our log |
| `gate.py` | the live test, with the story of its failures |

## Credits

Cities from [GeoNames](https://www.geonames.org/) (CC BY 4.0), airports from OurAirports, price levels from the World Bank (CC BY 4.0), roads © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, places from Wikipedia, Wikivoyage and Wikidata. Pictures are from Wikimedia Commons, each with its author on the page. In the recording: Vagator Beach by Vyacheslav Argenberg (CC BY 4.0), Hawa Mahal by Chainwit. (CC BY-SA 4.0), Dal Lake by Basharat Shah (CC BY 2.0), Dutch Palace by Ranjith Siji (CC BY-SA 4.0). Font: Anek Latin by Ek Type (SIL Open Font License).

The code began on 31 December 2026, after kickoff.
