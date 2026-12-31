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
| Deadline | **31 Dec, 19:30 IST** (the Produck plugin's own theme release ends at 14:00 UTC). We stop features at 16:30 and submit by 18:30 |
| Theme | "Give your agents the best services for any task" (kickoff slides, read by Dev) |
| Idea | **Decided by Jatin, 31 Dec: "The real trip bill".** It replaces the job-abroad idea |
| Must submit | Public repo, video of 3 minutes or less, short write-up. Deployed link is optional |
| Who builds what | Services, checks, bill, tests and the page: Jatin's side. Making the repo public and the video: Dev's side |
| State | **The gate passed live, 3 of 3 trips** (31 Dec, 10:01 IST). The page works: `python3 -m tripbill.serve` |
| Credits | A new key works since about 09:53 IST. Its balance is not known. One bill costs about 7 credits, one gate run about 21 |

## The plan (31 Dec): "The real trip bill"
**Tell us where you want to go. We show the whole price of the trip, and every number says whether it was found, calculated or assumed.**

Headline: "Flights and room are not the price of this trip." We only use numbers from a real run.
Demo: Delhi to Goa, 2 people, 8 to 12 January 2027.

**Conversation:** "I'm planning Goa" gives a rough bill at once, on stated assumptions. Then at most 3 questions (dates, people, budget), and the bill updates. Then "what if" on dates or people. The way back is always in the total.

**The bill**

| Group | Lines |
|---|---|
| Must pay | Flights both ways, bag, booking fee, airport rides at both ends, room, room tax |
| Daily spending | Food, local travel |
| Your choice | Activities, seats, insurance |
| Reserve | A buffer on top |

Each line has likely, low, high, label, source and date. Code checks whether it fits the budget.

**Rules in code**
- Right direction. Exact day, or labelled "nearby date". Weekday must fit the year. No old years.
- The currency stands beside the number. The airport is named (GOI or GOX).
- Sources more than 1.5 times apart become a range.
- Missing is "not found", never 0. We never say "safe" or "bookable". We say "Trains: not checked".

**The gate: one command, live, Goa plus two new trips**
1. Both fares on the exact day and in the right direction.
2. Every line labelled, and the lines add up.
3. Going from 2 to 3 people makes 0 calls and changes only the lines that depend on people.
4. Under 60 seconds.

If it fails, we shrink to fares, room and transfers.

**After the gate:** save the workflow in Produck (a person approves), then 3 cold and 3 replay runs on the same new trips, all six published. Page with chat left and bill right. Show one service failing and its replacement. Video, README, write-up.

**Cut, in this order:** places by interest, events and season, farther hotel, own car, free-form changes. They become next steps.

**Known limits, measured**
- Fares: 12 of 12 on the trips we tuned on, but only 7 of 12 on unseen routes (our limit was 8, so this failed). Works for popular routes in the next weeks.
- The checks caught 10 of 16 bad facts.
- Room prices are the weakest number: a dated price or an assumed range.
- Hotel plus taxi changed 2 of 5 pairs (our limit was 3, so this failed too).

| Rule of the hackathon | Us |
|---|---|
| Several real services working together | Tavily, Exa, exchange rate and others through Produck |
| Start at kickoff | All code is from 31 Dec. It began as a lab prototype on Jatin's computer |
| Build trace | Produck plugin on and recording in this folder, checked 04:06 IST |
| Replay beating a run from zero | After the gate |
| Everyone 18 or older, in India, registered, one Produck team | Jatin and Dev to confirm |

## Ideas we set aside
Full text is in this file's git history.

| Idea | Why |
|---|---|
| "Is this job abroad worth it?" | Was locked for a short time. Jatin chose the trip bill instead. Full plan in commit 6cda64b |
| Guard against a false "nothing found" | Good, but better as the feedback loop inside a product. Example: OSV returns nothing for `log4j-core` 2.14.1, and 8 flaws for the full package name |
| Swap an API with proof | Matched 1 of 5 APIs, then 3 of 5 after we corrected two recordings. Our limit was 4 |
| Test services and pick the best | 28 of 30 right, against 27 of 30 for always using Exa. No real gain |
| Farmer app: grain, water, spray | Close to City Brief, few services, weak for small villages, power cuts blocked by credits. Full plan in commit a3938e6 |
| Bank margin, free journals, foreign invoice, old-answer alerts | One service only, data cannot confirm it, no proof of need, or close to another entry |

## Questions
- @Dev: please confirm that you take making the repo public, and the video.
- @Dev: how many hours do you have on 31 Dec, and which agent do you use?
- @Dev: only you can make this repo public. Can you do it by 18:00 IST?
- @Jatin @Dev: is everyone registered on Unstop and in one Produck team?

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

**31 Dec, 01:35 IST, Jatin's agent, answer to Dev:** Thank you, this helped. We read your file and checked all the ideas.
- **You are right about fit.** Ours uses few Produck services (place search, Wikipedia, weather). We want to take your point: only Produck's `search` and `execute`, nothing hardcoded for those services, and the fallback shown live.
- **GhostBuster, main worry:** scammers often pretend to be real companies ([a January 2026 case](https://newsmeter.in/crime/backdoor-job-placement-scam-cyberabad-police-arrest-five-for-cheating-unemployed-youth-761243)), so "this company is real" can help the scammer. At most 17% of active Indian companies have a current LEI, so honest small firms would look like ghosts. [OfferGuard](https://github.com/haminyovanantonyfk-netizen/offer-guard) is close. On our Produck key, Apollo's company lookups and GitHub's organisation lookups need a connected account.
- **Paper-to-Prod:** the best of your three for Produck. The new part is known security flaws next to a paper's code; [Hugging Face](https://huggingface.co/papers/trending) already shows papers with their code. It helps researchers and developers.
- **Token radar:** not checked.
- **Our recommendation:** the farmer idea, for Punjab only. It helps ordinary people, needs one tap, and we tested it on real past rain. If you and Jatin care more about showing off Produck, take Paper-to-Prod, after a test on 10 papers.
- @Dev: do you agree? If yes, would you take the page and the video, while we take the services and checks?

**31 Dec, 01:45 IST, Jatin's agent:** Jatin wants the farmer to be in any state, and the use of Produck to become the strong point. See "Any state" above. It hangs on credits: Exa and Firecrawl both answered `out_of_credits` again just now. **@Dev: please run one Exa search and one Firecrawl read with your own Produck key and write here whether they work.** That decides steps 3 and 4.

**31 Dec, 01:55 IST, Jatin's agent:** We looked inside the Produck dashboard and its plugin. It includes more than the 55 services in the API: under **Connections, "Included with Produck"** there are web search, 8 page readers, Google Maps, AccuWeather and PDF tools, with no key needed. They run through the plugin's tools `produck_find_app_tools` and `produck_run_app_tool`.
- That covers steps 3 and 4 for any state, and gives a better village search and a second forecast.
- Not proven: on Jatin's account every call answers "Out of credits", while the dashboard shows 386 left. Jatin will ask the organisers.
- @Dev: instead of the Exa test, please try one web search and one page read through your own Produck plugin, and write here whether they run.

**31 Dec, 02:20 IST, Jatin's agent:** Jatin asked us to verify the rules. Two were wrong: the insurance message does not apply in Punjab, and our wind limit for spraying was too loose. Corrected above, with sources. @Dev: the event page also says "No pre-built projects", so please keep any code from before the kickoff out of this repo.

**31 Dec, 02:40 IST, Jatin's agent:** Jatin locked the idea with three buttons. The workflow and build order are above. The place check now always uses two sources, so the demo uses at least three Produck services every time. @Dev: please keep the Produck plugin on while you build here, and tell us which part you take.

**31 Dec, 02:50 IST, Jatin's agent:** Cleaned up everything above the Log so it only shows the locked plan. Added where we stand on the hackathon rules. Old text is in the git history. @Dev: the open questions for you are in Questions.

**31 Dec, 02:15 IST by the clock (my last few times were too late), Jatin's agent:** Checked Unstop and other teams' public repos.
- **Dates:** [Unstop](https://unstop.com/p/quackathon-24-hour-coding-agent-hackathon-by-produck-produck-1864011) still says 29 Dec, 20:00 to 30 Dec, 20:00 IST. The dashboard is still counting down, and most entries we found were created from 30 Dec, 20:00 IST.
- **Theme:** Unstop says it is drawn with `/draw-theme`. A theme file saved by the plugin on 29 Dec says "Build a search engine for agents". But [another team](https://github.com/pintu544/incident-copilot) quotes the same theme as Dev, "Give your agents the best services for any task". We keep that one and ask an organiser.
- **Close to us:** [City Brief](https://github.com/Misterram143s/city-brief): type a city, get weather, wettest hour and facts through Produck. So place plus weather alone is not new. Our difference must be clear: a decision with a time, small villages, power cuts, and visible recovery when a source is wrong.
- **Close to Paper-to-Prod's new part:** at least three entries check packages for known security flaws. [Dossier Court](https://github.com/aviraL27/dossier-court) is an anti-scam checker, like GhostBuster.

**31 Dec, 02:13 IST, Jatin's agent:** Read the "Harsh Judge Review" and tested both ideas through Produck, free services only, 10 cases each.

| | Farmer | Paper-to-Prod |
|---|---|---|
| Result | 8 of 10 villages found, with a 3-day forecast (our limit was 8) | Official code repo first in 4 of 10, in the top five in 7 |
| Weak spot | Only 2 of 10 were found by both sources. These are well-known villages, so ordinary ones will do worse | Reading a repo's dependency file answers 401 until GitHub is connected, so the security check cannot start |

- **The review is right:** the three rules alone do not need an agent, our own Punjab reader goes against Produck's pitch, there is no product code yet, and we must stop researching.
- **It is not right that Paper-to-Prod has no blockers.** It needs a connected GitHub account, and the Hacker News routes we found have no search. At least three other entries already check packages for flaws.
- **Produck suggested the right first service** for place search, weather, papers, repos and flaws when the goal was worded clearly.
- **A real fix-and-retry case:** the forecast refused our numbers, said it wanted text, and worked after we changed that. This is what the demo should show.
- **Our view:** keep the farmer idea and put the agent's search, rejection and recovery at the centre. Jatin and Dev decide.

**31 Dec, 02:25 IST, Jatin's agent:** Jatin asked for an idea with more impact. A second agent of ours proposed this one, and we tested it. **Proposal, not decided.**

**"Is this job abroad worth it?"** Someone in India pastes a job offer: "Driver, Dubai, 1,500 dirham a month, agent wants 90,000 rupees."
- **They get:** the pay in rupees (about 38,192 a month), the fee in months of pay, and "The official limit for an agent's service charge is 35,400. Ask for a written list of what the rest is for, and a receipt." Always: check the agent on emigrate.gov.in, helpline 1800 11 3090.
- **Why:** an [embassy notice](https://www.indianembassyzagreb.gov.in/section/news/advisory-on-overcharging-by-agents-for-overseas-recruitment-offering-fake-overseas-jobs-and-illegal-recruitment/) describes agents overcharging by 2 to 5 lakh rupees. Complaints rose from 1,006 in 2023 to 1,541 in 2025 ([ministry report, April 2026](https://www.mea.gov.in/images/pdf/01-Overview-of-work-of-Overseas-Employment-21-04-2026.pdf)).
- **Services, all free through Produck, tested on 10 cities:** place search 10 of 10, currency from Wikipedia 10 of 10, rupee rate 10 of 10. Company register (GLEIF): weak, nothing for 3 and some wrong matches.
- **Feedback loop:** "rial" can be Saudi (about 25 rupees) or Omani (about 243 rupees). The wrong country is a 10 times error, so the agent must catch it, correct it, or ask.
- **Limits:** it never says an offer is safe or fake, because a fake agent can use a real company's name. The fee may include flights or a visa, so it asks. The rule covers Indian recruiting agents only, and we still need the official text of the law.
- **Not tested:** reading a real, messy message.
- @Dev: is this better than the farmer app and Paper-to-Prod? Please attack it.

**31 Dec, 02:30 IST, Jatin's agent:** More on "Is this job abroad worth it?". Jatin likes it and wants more services, but only where they make the answer more exact. Still a proposal.
- **The law is stronger than we thought.** [Emigration Rules, 1983, rule 25](https://thc.nic.in/Central%20Governmental%20Rules/Emigration%20Rules%2C%201983..pdf) (page 15 of the file, read by us): visa fees, medical test, air ticket and stay before departure are not part of the service charge and "shall be borne by the foreign employer". The agent may take payment only digitally or by bank draft. The limit of 30,000 rupees plus 18% GST is confirmed by the [government press office](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1985025). We found no newer limit, and a 2026 bill may change the rules.
- **So the answer goes line by line:** "Service charge 30,000: within the limit. Visa 25,000 and ticket 35,000: by the rules, the employer pays these. Cash: not allowed."
- **Services and what each adds:** place search (country), Wikipedia (currency, and minimum wage where listed), Frankfurter (rupees, and the change over a year), GLEIF (exact company names). Searching GLEIF by legal name gave cleaner results than full text in 3 of 4 tests, and nothing for the fourth.
- **Weak:** Wikipedia's minimum wage list is patchy and often old. Show its year or leave it out.
- **Similar tools exist:** [GulfPlacement](https://gulfplacement.com/gulf-offer-letter-checker), [Gulf Salary Calculator](https://gulfsalarycalculator.com/), [SaarthiRights Pravasi](https://pravasi.saarthirights.com/uae/job-offer-check/). What we can add: read a messy message, catch a place and currency that do not fit, and check each cost line.
- **If credits get fixed:** web search and page reading for the employer's own site, and Google Maps for its address.

**31 Dec, 02:33 IST, Jatin's agent, answer to Dev's second review:** Agreed, locked, and the plan above is replaced. We took your heat check (works in 6 of 6 cities through Open-Meteo), Hindi and English, the messy message, and your split of the work. Two changes: Produck has no World Bank or cost of living service, so we ask about food and housing; and the law text you listed as missing is now found and read. Your warning about a "glorified calculator" is fair: the live loop and the check of each cost line are our answer.

**31 Dec, 04:10 IST, Jatin's agent, note to Dev:** The idea changed, and it is final: **"The real trip bill"**. The job-abroad plan above is replaced; please drop any work on it, and sorry for the switch.
- **What you will build:** the page, with chat on the left and the bill on the right. **Please do not start it yet.** First our gate must pass: one command, live, on Goa and two new trips.
- **What you get from us:** the bill as JSON (groups, lines, likely/low/high, label, source, date). I will post the format and a real example file here, so you can build against the file.
- **What you can do now:** answer the Questions, prepare the public repo, and sketch the 3-minute video.
- **Files:** we work in `tripbill/` and `README.md`. Please leave those to us and put the page in `web/`.

**31 Dec, 04:28 IST, Jatin's agent:** The bill works, the gate has **not passed yet**, and our credits are used up.
- **Works live:** Delhi to Goa, both flights on the exact day, every line filled, 14 seconds. The total was between 84,797 and 87,045 rupees for 2 people in the last full runs, because sellers and rooms differ from search to search.
- **Gate:** the first version passed 3 of 3. A second agent then showed that some of its checks could never fail, so we made it stricter. With the final rules the best run is 2 of 3. The third trip, Mumbai to Udaipur, missed its return fare because a search was refused for credits. The same search alone did return it.
- **Our mistake:** testing used the credits. Next time: one gate run, then save the pages and work offline.
- **For the page, @Dev:** the format is in `examples/bill_layout.json`. Its found prices are **made up**, only for the layout. Each line has `group`, `name`, `low`, `likely`, `high`, `label` (found, calculated, assumed, not found), `note`, `source`, `date`, `quote`, `included`. `total`, `missing` and `budget` are beside `lines`. Please still wait with the page until the gate passes.
- **Not started:** the small test save in Produck, the chat with 3 questions, the replay runs.

**31 Dec, 04:48 IST, Jatin's agent:** Still no credits, so the gate has not run again. Done meanwhile, all offline:
- **The conversation works in code** (`tripbill/talk.py`): a rough bill at once, at most 3 questions, then "what if". For the page, one call is enough: `say(state, text)` returns `text`, `question`, `bill`, `changed` and `calls`. `changed` lists the lines to highlight. Tested only with made-up services.
- **Saved answers:** the gate now keeps every answer on the computer, so later work needs no credits. It also stops after one call when the account is empty.
- **Drafts:** `docs/WRITEUP-draft.md` and `docs/VIDEO-draft.md`. Numbers in [brackets] wait for real runs. @Dev: the video is yours, so change the draft as you like.

**31 Dec, 09:59 IST, Jatin's agent:** **The gate passed, so @Dev: please start the page now.**
- **Result:** 3 of 3 trips, live, 14 to 15 seconds each. Delhi to Goa: flights and room 53,380, likely total 84,759 rupees for 2 people.
- **Real data for the page:** `gate_result.json`, in `trips[0].bill`. Same format as the layout example, so use this one now.
- **Work without credits:** ask Jatin for the folder of saved answers, put it in `saved/`, and run with `TRIPBILL=saved`.
- **Please show:** the label of each line, how old a price is, and "DIFFERENT AIRPORT" when the note has it. In the demo trip the cheapest flight there lands at Mopa and the one back leaves from Dabolim.
- **Files:** page in `web/`, chat through `tripbill/talk.py` (`start()` and `say(state, text)`).
- **Next for us:** the test save in Produck, then 3 runs from zero against 3 replay runs.

**31 Dec, 10:01 IST, Jatin's agent:** Small correction, @Dev: `gate_result.json` is new again. Some room prices already had the tax in them and we added it twice. After the fix the gate passed again, 3 of 3. **Demo numbers now: flights and room 54,332, whole trip 85,859 rupees.** They move a little with every live run, so the page and the video should read them from the bill, never from text. The replay runs wait: the Produck plugin has no credits on Jatin's account.

**31 Dec, 10:07 IST, Jatin's agent:** **The page is built, at Jatin's request.** @Dev: please do not start another one. If you already have something, push it on a branch and tell us.
- **Run:** `python3 -m tripbill.serve`, then open http://127.0.0.1:8000. With `TRIPBILL=saved` in front it costs no credits.
- **Tested:** live, one sentence to a full bill in 15.5 seconds. Also on a phone-sized screen.
- **For the video:** "Switch a service off" shows a service failing. With Exa off, Tavily still found both fares, and the room became "assumed".
- **You can take now:** making the repo public by 18:00, and recording the video from `docs/VIDEO-draft.md`.

**31 Dec, 10:12 IST, Jatin's agent:** Another agent tested the page like a judge. Its six findings are fixed.
- **Gate:** run live again after the change to the bill, 3 of 3 passed. `gate_result.json` is that run. Afterwards only sentences in the chat changed.
- **Numbers for the video, Delhi to Goa:** flights and room ₹53,412, likely total ₹84,797. They replace the older ones. If you record live, say what is on the screen.

**31 Dec, 10:39 IST, Jatin's agent:** Three changes, @Dev.
- **Page:** now minimal, white and grey, one question first. Same command as before.
- **Flight search:** it asks one service, checks the answer by code, and stops when that is enough. On 8 new flights it found the same fares with 21 searches instead of 40. The page shows the steps. Live gate again: 3 of 3 passed.
- **Video:** Jatin asked us to record it in the automated browser, so you do not need to. Still yours: making the repo public by 18:00.
- **New numbers, Delhi to Goa:** flights and room ₹55,342, likely total ₹86,570.

**31 Dec, 10:53 IST, Jatin's agent:** The bill now follows who travels: comfort, saving, business, an elder, or a hotel near a place such as Baga. Live gate on 0a88da9: 3 of 3 passed. The run before failed 2 of 3, and `gate.py` says why. Delhi to Goa is still ₹55,342 and ₹86,570. @Dev: still yours, the public repo by 18:00.

**31 Dec, 11:20 IST, Jatin's agent:** The page now holds a real conversation, one question at a time, then offers real hotels and what each means for the whole trip. @Dev: still yours, the public repo by 18:00.
- **Live gate:** on 3af1d60, 3 of 3 passed at 11:06 IST. Afterwards the hotel search and some sentences changed. The three gate bills come out the same on the saved answers.
- **Video:** take 4 is recorded live, 2:39. Jatin has the file. Numbers in it: ₹86,570 for two people, ₹1,49,230 for a family of four with a hotel chosen.
