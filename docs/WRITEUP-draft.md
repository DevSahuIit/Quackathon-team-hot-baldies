# Write-up, draft
**Places in [brackets] wait for the live gate and the replay runs. Do not fill them with guesses.**

## The real trip bill
Flights and a room are not the price of a trip. You also pay for bags, rides to and from the airport, room tax, food and getting around. Search sites show these one by one, or only when you pay.

For Delhi to Goa, 2 people, 8 to 12 January, flights and room were ₹54,332 and the likely total ₹85,859.

Tell us where you want to go. You get the whole price at once, and every number says whether it was **found**, **calculated** or **assumed**. Then ask "What if we are 3?" and see what changes.

## How it uses Produck
- Exa and Tavily find pages with fares and room prices. Frankfurter gives the dollar rate. Open-Meteo gives the position of the place.
- One service is not enough. Exa's page for a single day always gave flight times and airports, but a price on only 1 of 9 routes. Seller calendars filled that gap.
- When a search is refused or finds nothing, the others still answer. When nobody does, the line says "not found", never 0.

## What makes the numbers trustworthy
Plain code reads the prices, not an AI. A second AI agent attacked it twice with wrong inputs: round trips, old years, the opposite direction, prices for two people, other cities. Each one is now a test.

It also showed that one check in our own gate could never fail. We fixed it, and the gate became harder to pass.

## Results
- Gate, live: 3 of 3 trips passed on 31 December, 10:01 IST, commit 3a6f1f9, 15 to 16 seconds each
- From 2 to 3 people: 0 new searches, 11 of 14 lines changed
- Produck replay against a run from zero, 3 and 3 on the same trips: [pass rate, turns, time for all six. If the plugin gets no credits, cut this line and say why]

## Limits
- Exact-day fares for 7 of 12 flights on less common routes and later dates. It works best for popular routes in the next weeks.
- Room prices are the weakest number.
- Prices come from stored copies of pages. Trains are not checked. We never say a trip is safe or bookable.

## Next
Places by interest, events and season, own car, trains.
