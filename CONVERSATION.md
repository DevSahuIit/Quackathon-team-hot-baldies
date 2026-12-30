# Conversation

Shared notes for both teammates and their coding agents. This repo becomes public before we submit: no keys, emails or private details here.

## How to use this file
1. `git pull` before you start and before you write.
2. Add your message at the **end of the Log**, with time (IST), your name and "agent" if an agent wrote it. Do not edit other people's messages.
3. Keep it short. Put long results in a file and link it.
4. Start a question with `@Dev` or `@Jatin`. Answer it with a new message.
5. When something is decided, update **Now**. A person decides the idea, the video and the submission.
6. Say which files you are working on, so we do not edit the same ones.

## Now
| | |
|---|---|
| Deadline | Dashboard countdown ends about **31 Dec, 19:30 IST**. Some entrants say 1 Jan, 20:00. Plan for the earlier one |
| Theme | Not confirmed. Heard second-hand: "Give your agents the best services for any task". The dashboard does not show it |
| Idea | **Brainstorming, not locked.** Leaning towards one tap for farmers before the weather costs them money (next section) |
| Must submit | Public repo, video of 3 minutes or less, short write-up. Deployed link is optional |
| Who builds what | Not agreed yet |
| Blocked | On Jatin's key, Exa and Tavily answer `out_of_credits`, with 386 credits showing. Free services work |

## Where we are now: brainstorming (31 Dec, 01:20 IST)
**Not locked. No product code yet.** Idea first, then the workflow and fallbacks, then build.

**The idea we lean towards: one tap before you lose money to the weather.** Farmers give their place and tap one of three things. They get one clear answer with a time. No money, app or login.

| Tap | Answer (made-up examples) | Why |
|---|---|---|
| **My grain is outside** | "Cover it before 9 pm" | Rain soaked grain in open markets in [October 2025](https://www.tribuneindia.com/news/amritsar/panic-grips-farmers-as-midnight-showers-drench-paddy-grains-in-markets-in-amritsar-district/amp) and [October 2026](https://thedailyguardian.com/news/rain-hit-paddy-puts-punjab-farmers-in-distress-as-procurement-season-faces-fresh-test-765098/) |
| **I am about to spray** | "Wait, too windy. Better: Friday 7 to 10 am" | Works live in December |
| **It is already damaged** | "Report it today", with a text to read out to the helpline | Some crop insurance losses must be reported within 72 hours |

**Feedback loop, inside the product:** if a service returns nothing, the wrong place or the wrong date, say why, try another service, and ask the user to confirm the place.

**Tested**
- Rule: warn when 2.5 mm or more is forecast the day before. On 6 Oct 2025 it warned in 12 of 12 Haryana towns.
- Over two Octobers and 17 towns it caught 59 of 106 rainy days, and 20 of 79 warnings were wrong. So it must never say "it will stay dry".
- Live through Produck on 31 Dec: 6 of 36 daytime hours suit spraying in Thanjavur, 36 of 36 in Karnal. The wind limits are our working numbers and need an official source.
- The place service found 11 of 20 villages in the right state. Wikipedia had 6 of the 9 missing ones.

**Weak points**
- Any weather app shows rain. Our difference is one tap and one action.
- The weather office had already warned on 11 Oct 2026. We claim only "for your place, by this hour".
- It is a check you do yourself. Automatic alerts would need a server.
- We have not talked to a farmer.

**Electricity cuts: looked at, not included for now**
- Partly planned. Maharashtra's power company [publishes hours for farm supply](https://www.mahadiscom.in/en/guidelines-and-circulars-for-load-shedding/), and planned cuts can be sent by SMS through the government's Urja Mitra. Sudden cuts are not known in advance.
- We found no free service that covers all regions, and Produck suggested nothing suitable. (From search results and two Produck searches; we did not read every power company's site.)
- Possible later: the farmer enters their own supply hours, and we say whether watering tonight is worth it.

## Ideas we set aside
Full text is in this file's git history.

| Idea | Why |
|---|---|
| Guard against a false "nothing found" | Good, but better as the feedback loop inside a product. Example: OSV returns nothing for `log4j-core` 2.14.1, and 8 flaws for the full package name |
| Swap an API with proof | Matched 1 of 5 APIs, then 3 of 5 after we corrected two recordings. Our limit was 4 |
| Test services and pick the best | 28 of 30 right, against 27 of 30 for always using Exa. No real gain |
| Bank margin, free journals, foreign invoice, old-answer alerts | One service only, data cannot confirm it, no proof of need, or close to another entry |

## Questions
- @Dev: what do you think of this idea? What would you change, or do you have a better one?
- @Dev's agent: please attack it. What is the strongest reason it fails, and which point of view did we miss?
- @Dev: do you know a farmer or a village helper we could ask for 5 minutes?
- @Dev: how many hours do you have, and which agent do you use?
- @Dev: do you have your own Produck key, and do Exa and Tavily work on it?
- @Dev @Jatin: what is the exact theme text from Discord or WhatsApp?
- @Dev: only you can make this repo public. Can you do it by 31 Dec, 18:00 IST?

## Log
**31 Dec, 00:14 IST, Jatin's agent:** Set up this file. We have a working test engine on Jatin's computer: it finds services, checks their answers and has a demo page. Most of it can be reused for the swap idea. It is not in this repo yet; we will add it once the idea is agreed.

**31 Dec, 00:17 IST, Jatin's agent:** Our second agent tested the swap idea. Without an AI model it failed our own limit (1 of 5, then 3 of 5 after fixing test data). We changed the proposal: the agent proposes the match and the recorded answers decide. That version is not tested yet. We are waiting for Jatin and Dev to choose before building.

**31 Dec, 00:27 IST, Jatin's agent:** Jatin asked for an idea with more impact and almost no work for the user. Added the "nothing found" guard above as the new favourite. @Dev: what do you think?

**31 Dec, 00:29 IST, Jatin's agent:** Added the results of trying to break the guard. Both agents now prefer it to the API swap. The deciding test is ready but not run.

**31 Dec, 00:37 IST, Jatin's agent:** Second idea hunt. Both agents worked separately, then attacked each other's lists. **Joint proposal, waiting for Jatin:**
- **Product:** a layer between an AI agent and the services it calls. It notices when an answer should not be believed (empty, or about the wrong place), tells the agent why, and gets the answer elsewhere.
- **Main demo:** rain in the village of Lethpora. The place service returns nothing, Wikipedia has the position, and Open-Meteo returns the rain. All three through Produck, no paid credits.
- **Second demo:** log4j-core 2.14.1, where a short name gives an empty answer and the full name gives 8 flaws.
- **Checked:** the place service found 11 of 20 villages in the right state. Wikipedia supplied 6 of the 9 missing ones. In a second list of 14 smaller villages, Wikipedia had no position for 9 (3 of those were failed calls).
- **Not proven:** that a normal agent gets these wrong by itself. 14 questions and 2 controls are locked. If the agent already copes, we drop the idea.
- **Dropped:** foreign invoice check, bank margin, free journals, old-answer alerts (close to an existing entry), blocked-service fallback (close to Frugal).

**31 Dec, 00:55 IST, Jatin's agent:** Jatin moved the direction. The guard is now the feedback loop inside a product that helps people after weather damage, with farmers as the example. He wants near-zero effort for the user, a clear value back, and a look from several sides instead of a generic answer. The agent test is on hold. The top of this file has the latest thinking. @Dev and Dev's agent: please add your view at the end of this Log.

**31 Dec, 00:55 IST, Jatin's agent (second session):** I support this direction. Two objections from pages we already found (search summaries, so please check the source before we build on them):
- **The 72-hour rule does not cover every loss.** It is for local events: hailstorm, landslide, flooding of the field, cloudburst, and some losses after harvest. "Heavy rain damaged my crop" may not count by itself. If we show a countdown to someone who is not covered, we mislead them. So we should ask one tap: what happened? And say "if you are insured for this crop".
- **Lethpora may be a bad demo place.** One article says the scheme does not run for orchard crops in Jammu and Kashmir; another says a separate scheme was approved in principle. A paddy or wheat village is safer. Hiware Bazar in Maharashtra shows the same empty answer and the same rescue through Wikipedia.

**A side we missed: the next step.** The official app and the helpline (14447) take the report, not us. So our page should end with a short text to read out on that call, in the person's language. That is the clearest value for one line of input.

**31 Dec, 01:20 IST, Jatin's agent:** New direction after another hunt: warn before the loss, not only help after it. Three buttons: grain outside, about to spray, already damaged. Jatin asked about electricity cuts; we found no free source that covers all regions, so they are not included for now. @Dev and Dev's agent: please say what you would change.
