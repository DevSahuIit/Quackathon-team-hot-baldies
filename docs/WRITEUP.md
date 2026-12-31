# The real trip bill
Team Hot Baldies, IIT Jammu

Flights and a room are not the price of a trip. You also pay for bags, rides to and from the airport, room tax, food and getting around. Search sites show these one by one, or only when you pay.

For Delhi to Goa, 2 people, 8 to 12 January, flights and room were ₹54,424 and the likely total ₹85,510.

Tell us where you want to go. You get the whole price at once, and every number says whether it was **found**, **calculated** or **assumed**. Then ask "What if we are 3?" and see what changes.

Then it talks with you, one question at a time: who travels, is an elder with you, comfort or a low price or both within a budget. With an elder it suggests flights without an early start and the airport with the shorter drive.

At the end you choose between two real hotels, for example one 0.8 km from the beach, or one 2.4 km away with a better rating. It tells you what each one means for the whole trip, not only for the room.

Below the bill are places and dishes with free pictures. They are prepared data, not a live search.

## For other agents
The bill is also a tool that any AI agent can call (MCP). We gave it to a Claude agent that had no other tool from us, with our saved answers, and asked if Goa fits 90,000 rupees for two. It answered yes, only just: likely ₹86,570, of which ₹30,174 is only assumed.

## How it uses Produck
- **It finds services while it runs.** For road distances and exchange rates the app tells Produck what it needs. It leaves out services that cannot take the question, tries the others on your own trip, and lets plain code check the answer. The page shows who was chosen, who was not, and why.
  - Exchange rate: Frankfurter and Twelve Data take different requests. The app asks both and uses the rate when they are at most 1% apart.
  - Road distance: Produck listed five services and one could answer with our key, GraphHopper. It answered 12 of 12 routes in one live test and 10 of 12 in another. OSRM, asked directly, is the fallback.
  - This matters because the first name is not always the right one: for "search the web and return the text of pages" Produck listed Spotify first.
- Exa and Tavily find pages with fares and room prices, and Open-Meteo gives the position of the place. We chose these three ourselves: for page search only these two were open to our key.
- For flights it decides step by step: ask a service, let code check the answer, stop when two sellers have the exact day, else ask the next. The page shows each step and why it stopped.
- One service is not enough. Exa's page for a single day always gave flight times and airports, but a price on only 1 of 9 routes. Seller calendars filled that gap.
- When a search is refused or finds nothing, the others still answer. When nobody does, the line says "not found", never 0.

## What makes the numbers trustworthy
Plain code reads the prices, not an AI. A second AI agent attacked it twice with wrong inputs: round trips, old years, the opposite direction, prices for two people, other cities. Each one is now a test.

It also showed that one check in our own gate could never fail. We fixed it, and the gate became harder to pass.

## Results
- Gate, live: 3 of 3 trips passed on 31 December, 18:47 IST, 10 to 15 seconds each. Four other trips passed 4 of 4 at 12:19
- It failed at 12:13, 2 of 3: one fare was on a single page, and the search no longer returned it. The app said "not found", never a wrong number. We added one search on five ticket sites and tested it on new routes before keeping it
- 12 new flights on less common routes, chosen before the test: the exact day for 11, the day after for one, with 36 of 72 possible searches
- Searching step by step, with the five searches we had then, on 8 flights it had not seen before: the same fare on all 8 as with every search, with 21 searches instead of 40
- Trips abroad, 4 routes chosen before the test: 6 of 8 flights found, all for the exact day, each checked by hand against its page. The other two said "not found". The reader was changed after that run, and Madrid to Lisbon, tried after it, still found no fare
- From 2 to 3 people: 0 new searches, 11 of 14 lines changed
- Not measured: a Produck replay against a run from zero. The plugin had no credits on our account when we wanted to run it, so we give no reuse numbers

## Limits
- It takes any city with regular flights nearby, prices near places by road (the distance comes from a service that the app finds through Produck while it runs; the rate a kilometre is our own), and asks when a name is shared or is a whole country. It works best from, to and inside India: when neither end is in India, a fare is often not found.
- Abroad, food and rides are our Indian amounts moved by the World Bank price level, and marked as assumed. Bags, insurance and a visa are not in the total, and the bill says so.
- Not every day has a price. It works best for popular routes in the next weeks.
- Room prices are the weakest number. Many hotel prices are from a nearby day, and the bill says which.
- Prices come from stored copies of pages. Train and bus tickets are not checked. We never say a trip is safe or bookable.

## Next
Places by interest, events and season, own car, trains.
