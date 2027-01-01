# The real trip bill
Team Hot Baldies, IIT Jammu

Search sites show the lowest price. But the lowest price can be a flight that lands at midnight, or a room far from everything, and food and rides come on top.

So we ask what you can spend and what you want, and look for the best value. For Delhi to Goa, 2 people, 8 to 12 January, from the live test of 31 December, 23:55 IST, for best value, and the same answers for the others:

| Kind of trip | Flights, room and tax |
|---|---|
| Best value | ₹59,468 |
| Cheapest | ₹42,336 |
| Comfort | ₹75,516 |

Our estimate for food, rides and extras, about ₹19,800 for the best value trip, stands beside it. It is never mixed into the price.

Every price in the total has a page, and the words on it. If we found no price, the line says "not found". Each flight also says what is usual on this route in these weeks: Bengaluru to Goa on 22 January is ₹4,367, the usual fare is ₹3,000, so this is a dear day, and on 19 January it is ₹2,500.

The app asks for your budget first, while it already searches. Then it asks what kind of trip you want, the dates, who travels, and your wishes. Say "no early flight" or "what if we are 3?" at any time, and the plan follows. If you say everything in one sentence, it does not ask again.

At the end you choose between two real hotels, for example one 0.1 km from the lake, or one 0.2 km away with a better rating. When the pages give no distance, it says so. It tells you what each one means for the whole trip, not only for the room.

Below the bill are places and dishes with free pictures. They are prepared data, not a live search.

## For other agents
The bill is also a tool that any AI agent can call (MCP). We gave it to a Claude agent that had no other tool from us, live, in one run: "We are 2 people in Bengaluru with 80,000 rupees. Does Goa from 22 to 25 January 2027 fit? No early morning flight." It called the tool once, with the wish, and had the bill after about 24 seconds. With the version of that evening it answered yes: about ₹42,600, of which ₹26,098 comes from web pages and ₹16,504 is our estimate. It named the flights that avoid the early morning, and said that they can cost more than the fare in the bill and that a bag is not included. One of the 16 searches failed, so only one service gave the exchange rate.

## It finds services while it runs
For three needs the app has no fixed first choice. It tells Produck what it needs, for example "road distance between two places", and gets a list of services. It leaves out those that need an account of their own or cannot take the question, tries the rest on your own trip, and lets plain code check the answer. The page shows who was chosen, who was not, and why.
- **Road distance.** GraphHopper was found this way. An answer is refused when it is shorter than the straight line, more than four times as long, at an impossible speed, or without the part that says what is ferry. So the sea to Santorini or Capri is not priced as a road.
- **Exchange rate.** Frankfurter and Twelve Data take different requests. The app fits the request to each, asks both at once, and uses the rate only when they are at most 1% apart. When only one answers, the page says so.
- **Famous places.** Machu Picchu, the Golden Temple or Dal Lake are no cities, and a map lookup offered Antarctica and Colorado. When our own lists are not sure, the app asks an encyclopedia that it found through Produck, Wikipedia, for the position, and then always asks you: "I found Machu Picchu (15th-century Inca citadel in Peru). Do you mean that one?"
- **When Produck's search is down**, which happened while we tested, the app waits at most 4 seconds and then uses its last list, if that is at most 7 days old. Every answer is still asked for and checked now. Only without a list or a good answer does it ask a fallback that we chose, and the page calls it a fallback, not a discovery.

It is still small: for road distance and for famous places only one of the listed services could answer with our key, so that is finding and checking, not a contest. For web pages with prices only Exa and Tavily were open to us, and we use both.

**What would get worse with three fixed calls instead?** Until now, no answer that we measured. We asked for 15 currencies, live: Frankfurter, the service we would have fixed, answered all 15, and Twelve Data 14. So finding services has not yet saved an answer that a fixed call would have lost. What it gave us is a check: for 14 of 15 currencies a second service confirmed the rate to within 1%. With one fixed call nobody would notice a wrong rate. For road distance, 2 of 12 routes were refused, and there the fallback that we chose helps, not a second service that was found. We expect more from it when Produck lists more services that work with one key.

## How it uses Produck
- Exa and Tavily find pages with fares and room prices. Open-Meteo gives the position of the place.
- For flights it decides step by step: ask a service, let code check the answer, stop when the two cheapest sellers have the same price for the day, else ask the next. An earlier version stopped at any two sellers, and on Delhi to Goa it missed a fare of ₹8,256 because it already had ₹8,825. The page shows each step and why it stopped.
- One service is not enough. Exa's page for a single day always gave flight times and airports, but a price on only 1 of 9 routes. Seller calendars filled that gap.
- When a search is refused or finds nothing, the others still answer. When nobody does, the line says "not found", never 0.

## What makes the numbers trustworthy
Plain code reads the prices, not an AI. A second AI agent attacked it twice with wrong inputs: round trips, old years, the opposite direction, prices for two people, other cities. Each one is now a test.

It also showed that one check in our own gate could never fail. We fixed it, and the gate became harder to pass.

## Results
- Gate, live: 3 of 3 trips passed on 31 December, 23:55 IST, 7 to 9 seconds each, one failed call of 48. An earlier run at 21:33 IST also passed, 9 to 21 seconds each, two failed calls of 48. At 21:13 and 21:20 it passed in 6 to 11 seconds, and all 28 quotes of the 21:13 run were in the saved copy of the page they name. Four other trips passed 4 of 4 at 12:19, with an earlier version. One of these four was wrong: the Srinagar bill used a room in Rishikesh from a mixed list. The gate checks that the price is on the page, and it did not check the town.
- It failed at 21:11, 2 of 3: seven calls got no answer, and one bill took 69 seconds. We shortened the waits and added our own list of cities as a backup
- It failed at 12:13, 2 of 3: one fare was on a single page, and the search no longer returned it. The app said "not found", never a wrong number. We added one search on five ticket sites and tested it on new routes before keeping it
- 12 new flights on less common routes, chosen before the test: the exact day for 11, the day after for one, with 36 of 72 possible searches
- Searching step by step, with the five searches we had then, on 8 flights it had not seen before: the same fare on all 8 as with every search, with 21 searches instead of 40
- Trips abroad, 4 routes chosen before the test: 6 of 8 flights found, all for the exact day, each checked by hand against its page. The other two said "not found". The reader was changed after that run, and Madrid to Lisbon, tried after it, still found no fare
- Service found for road distance, live: it answered 10 of 12 routes. The other two were refused, one with an error and one with a cut reply, and the fallback is there for such cases. The land routes were within 13 km of a second service, except one with another ferry crossing
- Exchange rate, two live tests: both services answered in time for 4 of 6 currencies, then for 6 of 7. Every time both answered, they agreed. For the others one answer was used
- "okay i want to travel to mathura", typed once, live: a full bill in 10 seconds, with the room price found word for word on its page. Before, the app refused this trip, because Mathura has no big airport
- From 2 to 3 people, or from best value to comfort: 0 new searches
- Luxury, tried live for Mumbai to Udaipur with an earlier version: one more search, 3.8 seconds, a hotel rated 9.2 at ₹26,300 a night, with its page
- "Best value" is a rule we chose, not a measured truth. A price on your nights always goes before a cheaper one from another day. For Bengaluru to Goa that makes the trip ₹33,966 and not ₹26,098, and the bill names the cheaper hotel with its day. A price for each single flight was on 5 of 37 saved pages with flight times
- Not measured: a Produck replay against a run from zero. The plugin had no credits on our account when we wanted to run it, so we give no reuse numbers

- Hotels: we threw away the lists that we had already downloaded. Now each card with a rating and a dated price counts. On 13 saved stays, hotels rated 7 or better with a price within three weeks went from 17 to 52, with no new search. Where a card and the page of the hotel name the same day, 52 of 59 prices are equal
- A test on six routes that the author of the change had not seen found two faults in it, and one that was older: a list for Srinagar in Kashmir also showed Rishikesh, 551 km away, and our bill had used a room there. All three are fixed. The change missed two of the marks set before that test, 3 or more such hotels within a week on four of six routes (it has 2), and a named hotel in the total on five of six (it has 3). It was no worse on any of the six
- A rating counts only from ten reviews. Before, one hotel had "10 out of 10" from two guests
- There are two videos. In trip-bill-live every search is live. trip-bill-prerecorded shows the same talk with the saved answers of our live searches of 31 December, only the road distance service is looked up live. The agent scene in both is a real run on the answers of that video

## Limits
- It takes any city with regular flights nearby, prices near places by road with our own rate a kilometre, and asks when a name is shared or is a whole country. It works best from, to and inside India: when neither end is in India, a fare is often not found.
- Abroad, food and rides are our Indian amounts moved by the World Bank price level, and marked as assumed. Bags, insurance and a visa have no price here, and the bill says so.
- Not every day has a price. It works best for popular routes in the next weeks.
- Room prices are the weakest number. Some places have no single hotel with a good rating and a price near your nights. Then the room is a middle price, and the bill says so. Many hotel prices are from a nearby day, and the bill says which.
- Prices come from stored copies of pages. Train and bus tickets are not checked. We never say a trip is safe or bookable.

## Next
Places by interest, events and season, own car, trains.
