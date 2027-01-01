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
| Idea | **Brainstorming, not locked.** Leaning towards help after weather damage, with farmers as the example (next section) |
| Must submit | Public repo, video of 3 minutes or less, short write-up. Deployed link is optional |
| Who builds what | Not agreed yet |
| Blocked | On Jatin's key, Exa and Tavily answer `out_of_credits`, with 386 credits showing. Free services work |

## Where we are now: brainstorming (31 Dec, 00:55 IST)
**Not locked. No product code for this idea yet.** We want to agree on the idea first, then the workflow and what happens when each step fails, then build.

**The idea we lean towards: help after weather damage.** Farmers are our example.

> Say what happened and where. We tell you how long you have, what to send, and what the weather record shows.

Example input: *"Heavy rain damaged my crop in Lethpora yesterday."*

**Why:** under India's crop insurance scheme (PMFBY), farmers must report local crop loss within 72 hours ([government page](https://pib.gov.in/PressReleasePage.aspx?PRID=2191224)). Missing the deadline or a detail can cost the claim. Insurers can buy weather reports for a claim address ([Verisk](https://www.verisk.com/496586/siteassets/media/downloads/claims/access-property-specific-weather-data-for-faster-claim-validation-benchmark-accelerator.pdf) sells them). In two short searches we found nothing similar for the person claiming.

**How it could work**
1. Understand the place, the date and the damage.
2. Show the hours left and what to send. This comes first, even if a service is down.
3. Find services through Produck and call them.
4. **Feedback loop:** is the answer empty, about the wrong place, or for the wrong date? If so, say why, find another service and try again.
5. Show the place we found and ask "is this yours?"
6. Give a one-page record with the source of every number. If something is missing, say so.

The feedback loop is part of the product, not the product. That was Jatin's correction, and it fits the kickoff slide: "Real multi API execution, creative dynamic discovery, live working demo".

**Looked at from several sides**

| Side | What follows |
|---|---|
| Ease against value | Costs the farmer nothing: no money, app or login, one line of input. They get the deadline, the checklist and the record |
| Real situation | Many get help from someone else, so one light page that a village helper can use for many farmers |
| When it is wrong | Wrong village means wrong rain. Always confirm the place |
| Insurer reading it | Every number has a source. The rain comes from a weather model, not a rain gauge, and we say so. Never "proof" |
| Privacy | We never ask for a name, phone or policy number. Only place and date go to the services |
| Transparency | Code and method are open. The person's details are not |
| Running it | Open-Meteo is free for non-commercial use. A company would need a paid plan |

**What we tested, free services only**
- Lethpora: the place service returns nothing, Wikipedia has the position, Open-Meteo returns the rain.
- The place service found 11 of 20 villages in the right state. Wikipedia had 6 of the 9 missing ones. In a list of 14 smaller villages it had no position for 9.
- "Rampur" in Pulwama: the first result is a Rampur in another state, with no warning.

**Weak points**
- Produck does not suggest Wikipedia for "coordinates of a village". Finding the fallback at run time is the hardest part.
- Official apps and a helpline (14447) exist. We do not file the claim.
- We have not talked to a farmer or a helper.
- An insurer may ignore a weather model.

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
