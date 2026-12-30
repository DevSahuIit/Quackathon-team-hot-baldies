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
| Deadline | **Plan for 31 Dec, 19:30 IST** (dashboard countdown, checked again 31 Dec, 02:05). Dev reads 1 Jan, 20:00 IST in the slides, and two other teams write "Dec 30 to Jan 1". Unstop says 30 Dec, 20:00 IST, which looks out of date. An organiser must confirm |
| Theme | **From the kickoff slides, read by Dev:** "Give your agents the best services for any task" |
| Idea | **Locked 31 Dec: "Is this job abroad worth it?"** Backed by Jatin and by Dev's review ("lock and ship this"). The farmer app is dropped |
| Must submit | Public repo, video of 3 minutes or less, short write-up. Deployed link is optional |
| Who builds what | Services, loop and tests: Jatin's side. Page, public repo and video: Dev's side (as Dev proposed) |
| Blocked | On Jatin's key, every paid service answers `out_of_credits`, with 386 credits showing. Jatin asks the organisers. Free services work |

## The plan (locked 31 Dec): "Is this job abroad worth it?"
**Someone in India pastes a job offer, even a messy WhatsApp message. They see what it really pays, which costs they should not be paying, and what to ask before they hand over money.** No login, no cost.

Example (made up): "Driver chahiye Muscat, 150 rial, service 30,000 + visa 25,000 + ticket 35,000, cash only"
- Pay: about 36,480 rupees a month. "Rial" here is Omani, not Saudi (that would be 3,740).
- Service 30,000: within the limit. Visa and ticket, 60,000: by the rules, the employer pays these. Cash: not allowed.
- Ask: are food and housing included? Get the costs in writing, and a receipt.
- Always: check the agent on emigrate.gov.in, helpline 1800 11 3090.

| Step | Service through Produck | What it adds | If it fails |
|---|---|---|---|
| 1. Read the message | the agent itself | Job, city, pay, each cost, company | Ask one short question |
| 2. Country | Place search | Muscat is in Oman | Wikipedia, then ask |
| 3. Currency | Wikipedia country page | Omani rial. Does it fit the message? | Ask "which rial?" |
| 4. Pay in rupees | Frankfurter | Live rate, with its date | Say the rate is missing, never guess |
| 5. Company, only if named | GLEIF, by legal name | "Which of these three?" | "Not found", never "fake" |
| 6. Heat, only for outdoor jobs | Open-Meteo, last 92 days | "Felt like 40 °C or more on 23 days since October. Ask about midday breaks" | Leave it out |
| 7. Answer | our fixed rules | Each cost line, the questions, the sources, Hindi and English | |

**The feedback loop is the demo:** empty, wrong country, wrong currency or refused input: say why, change something, try again, or ask. Show every step live. The message decides which steps run.

**Fixed rules, from official text**
- [Emigration Rules, 1983, rule 25](https://thc.nic.in/Central%20Governmental%20Rules/Emigration%20Rules%2C%201983..pdf), page 15 of the file: visa fees, medical test, air ticket and stay before departure are paid by the foreign employer. Payment only digitally or by bank draft.
- [Government press office](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1985025): service charge at most 30,000 rupees plus 18% GST (35,400), with a receipt.
- These rules are for recruiting agents in India. Ask who wants the money.

**Never say** an offer is safe, fake or legal. A fee under the limit is not a sign of a good agent.

**Known limits**
- No cost of living or average wage service exists in Produck (checked all 55), so we ask about food and housing instead. Do not add World Bank data as if it came from Produck.
- Produck's free routes include no language model. Step 1 runs on our own Claude Code or Codex login, on the laptop. A public link would need another way.
- Not tested yet: reading messy messages. That is the first test: 10 messages, fixed before we run them, pass at 8.

**Build order:** (1) 10 test messages and step 1, (2) steps 2 to 4 with the loop, (3) the fixed rules, (4) page with live steps, (5) company and heat, (6) replay against a run from zero, (7) video, README, write-up. Build with the Produck plugin on, inside this repo. **No more new ideas or research.**

| Who | What |
|---|---|
| Jatin's side | Steps 1 to 7, the loop, the tests, the replay |
| Dev's side | Page, making the repo public, video |

**Hackathon rules: where we stand**

| Rule | Us |
|---|---|
| Build around the theme, using Produck | Yes, by design |
| Start at kickoff, no pre-built projects | Looks fine. Code from Jatin's side starts 31 Dec, 00:04 IST |
| Everyone 18 or older, in India, registered here and on Unstop, in one Produck team | Jatin and Dev to confirm |
| Several real services working together | Place, Wikipedia, exchange rate, company register, heat. Which ones run depends on the message |
| Build trace, and a Produck replay beating a run from zero | Not started |
| Public repo, video, write-up | Not started |
| Terms | The Terms link opens Produck's homepage, so we could not read them |

## Ideas we set aside
Full text is in this file's git history.

| Idea | Why |
|---|---|
| Guard against a false "nothing found" | Good, but better as the feedback loop inside a product. Example: OSV returns nothing for `log4j-core` 2.14.1, and 8 flaws for the full package name |
| Swap an API with proof | Matched 1 of 5 APIs, then 3 of 5 after we corrected two recordings. Our limit was 4 |
| Test services and pick the best | 28 of 30 right, against 27 of 30 for always using Exa. No real gain |
| Farmer app: grain, water, spray | Close to City Brief, few services, weak for small villages, power cuts blocked by credits. Full plan in commit a3938e6 |
| Bank margin, free journals, foreign invoice, old-answer alerts | One service only, data cannot confirm it, no proof of need, or close to another entry |

## Questions
- @Dev: please confirm here that you take the page, the public repo and the video.
- @Dev @Jatin: do you know someone who was offered work abroad? One real message, with names removed, would help a lot.
- @Dev: how many hours do you have, and which agent do you use?
- @Dev: through your own Produck plugin, do one web search and one page read work, or do you also get "out of credits"?
- @Dev: where in the kickoff slides is the deadline of 1 Jan, 20:00?
- @Jatin: please ask the organisers for the exact deadline, the credits and the terms.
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
