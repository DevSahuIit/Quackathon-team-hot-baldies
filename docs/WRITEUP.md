# The real trip bill
Team Hot Baldies, IIT Jammu, for the Produck Quackathon

Search sites show the lowest price. But that can be a flight that lands at midnight or a room far from everything, and food and rides come on top. And when your budget is too small, they show nothing that helps.

So you tell Bille, our royal butler, where you want to go and what you can spend. He looks for the best value, and when the money is not enough he does not say no. He finds a way, and says what you give up for it.

## One trip, as in the video
Delhi to Goa, 8 to 12 January, one person, ₹30,000.

| Step | Flights, room and tax | What happens |
|---|---|---|
| First bill | ₹42,298 | over the budget, so Bille looks for a way without being asked |
| "keep the flight", "my dates are fixed" | ₹26,955 | a cheaper room, rated 7.4. Food and rides come on top, about ₹8,684, and he says so |
| "what about going by bus?" | | ₹6,396 there and back with one change, 45 hours each way. He says that most of the trip would be on the road |
| "plan my days" | | three days, places near each other together, on a list that you can change by hand or by voice |
| "my friend joins us, and the budget is sixty thousand" | ₹43,544 | fits, with ₹3,492 left after our estimate for food and rides |

## What you can trust
- Every price in the total has a page, and the words on it. Press "How we know".
- Food and rides are our own estimate. They are always shown apart and marked.
- The newest price counts first: today, then the last three days, then older pages. The bill says how old a price is when the page tells.
- When nothing is found, the line says so. It is never 0. And "I found nothing" is not the same as "I could not ask".
- Plain code reads the prices, not an AI model. Wrong directions, old years and round trips were thrown at it, and each case is now a test.

## How it uses Produck
- **Searches:** Exa and Tavily find pages with fares and rooms, 13 to 19 searches for a bill, all at the same time. Two sellers have to agree, else it searches more.
- **Apps on a linked account:** live flights (Ignav), rooms for the exact nights (Google Hotels) and places near the hotel (Google Maps). When one does not answer, its last good answer of at most 14 days is used, or the web pages are.
- **Services found while it runs:** for road distances, exchange rates and famous places the app tells Produck what it needs, tries the services that come back on your own trip, and lets code check the answers. For 14 of 15 currencies a second service confirmed the rate to within 1%. With one fixed service nobody would notice a wrong rate.
- **A tool for other agents:** the same bill is an MCP tool. A Claude agent used it live and kept the prices from pages apart from the estimates.

## Results
Live, 1 January 2027, trips inside India for 2 people:
- 7 of 7 trips got a bill, in 6 to 11 seconds. In the first try that morning Produck gave errors for one of them, and it passed a few minutes later
- 14 of 14 flights have a price for the exact day
- 5 of 7 trips have a hotel that we can name. The other two had only an average price, and it is not in the total

All bills, with a quote and a source for every fare, are in `gate_result.json` and `gate_more.json`. The longer tests of 31 December, also those that failed, are in [log/tests-31-december.md](log/tests-31-december.md).

## Limits
- Many hotel prices are from a nearby day, not your nights. The bill says which day.
- Train and bus fares have no date, and free seats are not checked. It does not book anything.
- It works best inside India. Abroad a fare is often not found.
- Speaking is tested with recorded voices, not yet with people in a noisy room.
- Not measured yet: a Produck replay against a run from zero.

## Next
A budget for each part of the trip: say "at most ₹7,000 for the room", and Bille searches harder inside that limit. It is the first of our [open issues](https://github.com/DevSahuIit/Quackathon-team-hot-baldies/issues), with several cities in one trip and seats on trains after it.
