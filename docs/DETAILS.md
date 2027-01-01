# The real trip bill, in detail

The short version is in the [README](../README.md). Here: how every part works, what it does not promise, and where the data is from.

## Give it to your agent
The same bill is a tool for other AI agents (MCP, still no other packages). In Claude Code, from this folder:

    claude mcp add trip-bill -e PRODUCK_API_KEY=$PRODUCK_API_KEY -e PYTHONPATH=$PWD -- python3 -m tripbill.agent

Then ask your agent: "We are 2 people in Delhi with 90,000 rupees. Does Goa from 8 to 12 January fit?" It gets one tool, `trip_bill`. Every line keeps its label, source and quote, so your agent can say which numbers are only assumed. Wrong input gets a sentence it can act on, and nothing is searched for it.

## How it works
1. Prices are searched through Produck: Exa and Tavily with an API key. When the Produck program is linked to an account on this computer, flights also come from Ignav, rooms for the exact nights from Google Hotels when no page names one, and places from Google Maps. Without the program, or when that account has no credits, the bill is made without these three. For a flight, code checks each answer and stops only when the two cheapest sellers have the exact day at the same price, at most 1% apart. Otherwise it asks all six searches. The page shows these steps. The room always gets four searches, because room prices differ more. Luxury hotels get one more, only when you ask for luxury. Open-Meteo gives the position of the place. For road distances and exchange rates the app asks Produck which services there are, see "Services found while the app runs".
2. Plain code reads the pages, not an AI. It needs the right direction, the exact day and a rupee sign or dollar sign beside the number. When it is unclear what a price means, it is refused.
3. The total holds only prices with a source: flights, room and tax. Our own estimates for food, rides, fees and extras have their own sum. A budget fits only when both fit. A bag has no price, because the fare pages do not say if it is included. Missing is "not found", never 0.
4. A line remembers its lookups. Going from 2 to 3 people asks nothing again.
5. The conversation is read by plain code too. It asks for your budget first, while the search already runs, then shows the same trip as best value, cheapest, comfort and luxury with their real prices. If you do not choose, it takes best value. Then it asks for dates, people and wishes, such as "no early flight" or "only IndiGo". What you already said is not asked again, and you can change your mind at any time.
   Hotels come from their own pages and from lists. Only a rating from at least ten reviews counts, and in India a hotel in another town is left out when the page names the town and we know it. A price on your nights goes first. Without one, the best value within three weeks counts, and the bill says the day.
   Best value is our own rule, not a fact. For a room, one point of guest rating above 7 is worth a fifth more money, and each kilometre from the main sight a twentieth less. For a flight, an hour more at the destination counts 100 rupees a person, and an hour too early 500. The cheaper choice is shown with what you give up. When a page gives no price for each single flight, the bill has the cheapest fare of the day and says so.
   Each flight also says what is usual on this route in these weeks, when at least 10 days have a fare. We say "cheapest we found", never "best price", because we see only some sellers.
6. Below the bill are places and dishes with pictures. This is prepared data, not a live search: `tools/make_cards.py` chose it from Wikivoyage, Wikidata and Wikimedia Commons, and an AI agent corrected the choice afterwards. Each picture has its author and free licence. Your browser loads the pictures from Wikimedia after the bill.
   Questions about the place, such as "what about food?", "I am free after 2 pm" or "is it cold there?", go to Exa's answer service through Produck, with the place, the dates and the number of people, never the budget. The reply names its web pages and never changes the bill. Without an answer, or without credits, three places that lie close together come from our own list.
7. "undo" gives back the trip before the last change. On the page, assumed numbers carry a tag and open to show why. Under "Services" you can turn one off and see what the others still find.

Ask "can we make it cheaper?" as often as you like. It prices other days (first 2 days earlier or later, then up to 10), a train or a bus, a cheaper room, one night less, and these together. Each way is a whole new bill with its own total. When these are used up, it searches one more month each time. Train and bus fares are read from ticket sites. They have no date, and free seats are not checked. The app says how many hours the way takes.

## The way, and the days
- **Ways to travel:** flight, four classes of train, bus and a car with driver are compared by price and hours. Ask "what about bus", "bus or cab which is better" or "fastest way".
- **One change:** when no page sells a direct train or bus, the app joins two parts over a big city that is hardly a detour, and counts two hours for the change. It does not match the times of the two parts.
- **No flight found inside India:** the cheaper of train and bus is planned, and that is said.
- **Hours on the way:** when they eat most of the trip, the app says so first and names the day to come back on that would give the full stay.
- **No place yet:** "somewhere near Pune for a weekend under 8000" gets names to choose from.
- **Around the hotel:** food, cafes, shops, sights or your own words, such as "bike rental" or "quiet place to work", from Google Maps, else from web pages. "Plan my days" puts places near each other into one day, with somewhere to eat at the end.
- **Nothing found is not the same as could not ask.** The app says which of the two it is.

## What we do not promise
- By plane, any city works that has an airport with regular flights near it, and the bill says which airport. A name that several cities share is asked, and so is a country, a region or a very small place.
- Near places, such as Mathura from Delhi, are priced by road: up to 400 km when one of them has no big airport, up to 300 km between two big cities. You can say "by car" or "by plane". The distance comes from a service that the app finds through Produck while it runs (see below). When that gives nothing, we ask the free OSRM service directly, not through Produck, and after that we use the straight line times 1.35 and say so. The rate a kilometre is our own. A ferry is named, but has no price. Train and bus fares come from ticket pages, without a date, and free seats are not checked.
- It works best from, to and inside India. When neither end is in India, a fare is often "not found".
- Abroad, food, rides and local travel are our Indian amounts times the World Bank price level of the country. They are assumed, and real prices can differ a lot. Bags, travel insurance and a visa are not in the total, and the bill says so.
- Prices are from stored copies of pages, up to 14 days old. The bill says how old when the page does. Look again before you book.
- Business class is noted, not priced. Whether a hotel has a lift is not checked, and the page says so.
- Many hotel prices are from a nearby day, not your nights. The bill says which day, and adds a quarter at the high end as our own allowance.
- Free seats are not checked. We never call a trip safe or bookable.
- Food, local travel, rides and fees are our own estimates. They are not in the total.
- Exact-day fares are not always there. On 12 new flights on less common routes and dates up to 20 February we found 11, and for one only the day after. An earlier version found 7 of 12 on another set.

## Services found while the app runs
For road distances, exchange rates and famous places the app asks Produck which services there are; our own choice is only the fallback. `tripbill/find.py` tells Produck's search what we need, leaves out services that need an account of their own or cannot take the question, tries the rest on the traveller's own route, and lets code check the answer: not shorter than the straight line, not more than four times as long, a possible speed, and a road near both ends. The one that passes is asked first next time, and is replaced when it goes wrong. On 31 December Produck listed five services for this need, one could answer with our key, GraphHopper, with ferries told apart from the road. In two live tests that day it answered 12 of 12 routes, then 10 of 12: once it gave an error and once, for Delhi to Goa, the reply came back cut, and our code refused it. In between, Produck itself was down for some minutes. In all these cases OSRM answers, and the page says so. So for roads this shows finding and checking, not a contest.
The exchange rate is a contest: Produck listed Frankfurter and Twelve Data, which take different requests. The code fits the request to each, asks both at once, and uses the rate when they are at most 1% apart. When only one answers, we use it and say so. When they differ more, or there is no list, not even an earlier one of the last 7 days, we ask Frankfurter directly. When nobody answers, we use our last good rate, at most 7 days old, and the page names its day. In our live test on 31 December both answered for USD, NPR, JPY and LKR and agreed; for AED and VND Twelve Data did not answer within 3 seconds. In a second test it answered for 6 of 7, not for NPR, and agreed each time.
Famous places that are not cities, such as Machu Picchu or Dal Lake, are the third need. Only when our own lists are not sure, the app asks the service it found for an encyclopedia article, Wikipedia, for the position. The place is always asked and never priced at once. When Produck does not answer, we ask Wikipedia directly, and the page calls that our fallback.
We did not do this for the page search: only Exa and Tavily were open to our key, and we use both. The place search is chosen by us too.

## Data we use
Airports: OurAirports (public domain). Cities, their other names, regions, currencies: [GeoNames](https://www.geonames.org/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), shortened by `tools/make_world.py` and `tools/make_cities.py`. Price levels: World Bank (CC BY 4.0). Road distances: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL), through the service found, or [OSRM](https://project-osrm.org/). Positions and short descriptions of famous places: [Wikipedia](https://en.wikipedia.org/) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).

## Live tests
`gate.py` holds the whole story of its runs, with the failures. The bills of the last runs are in `gate_result.json` and `gate_more.json`, with a quote and a source for every fare.

Trips abroad, live on 31 December with an earlier version: on 4 routes chosen before the run, 6 of 8 flights were found, all 6 for the exact day, and each was checked by hand against its page. Paris to Rome and back said "not found". Madrid to Lisbon still found no fare later.

An early version used a room in Rishikesh for a trip to Srinagar, from a mixed list. The gate checks that the price is on the page, not the town. Since then a hotel in another town is left out when the page names the town and we know it.
