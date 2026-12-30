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
| Idea | **Open.** New favourite: the false "nothing found" guard (next section). The API swap is second. Waiting for Jatin and Dev |
| Must submit | Public repo, video of 3 minutes or less, short write-up. Deployed link is optional |
| Who builds what | Not agreed yet |
| Blocked | On Jatin's key, Exa and Tavily answer `out_of_credits`, with 386 credits showing. Free services work |

## New favourite: catch a false "nothing found"
An agent asks a service, gets an empty answer marked as a success, and tells you "none exist". Often it only asked in the wrong way.

**Example, run on 31 Dec:** we asked OSV about `log4j-core` 2.14.1, the version with the Log4Shell flaw. Answer: success, nothing found. With the full package name: 8 flaws. A made-up package gets the same empty answer.

**What we build:** a small layer between the agent and Produck. The user installs it once. When an answer is empty, it asks the same service a looser question and gives one of two results:
- **"Nothing for version X":** the service knows the subject, but has nothing for this version or date. We never say "safe".
- **Do not trust it:** wrong list, a close match exists, or the service does not know the subject. It says which.

**Test:** the first rule got 10 of 15 and wrongly trusted three answers. After one fix it got 12 of 12 on new cases, with none wrongly trusted. Four more cases across both sets were left out because the service did return results. No AI model, free services only, 2 to 4 calls per check.

**Then our second agent tried to break it (31 Dec):**
- It wrongly trusted 5 answers. In 4 of them the rule took a list name such as `Ubuntu:22.04` for a version. A stricter rule cuts those 4 to 1.
- A mistyped version that does not exist still passes as a real "no".
- "Empty" looks different on each service. The first check misread 4 of 10 real answers; a new one misreads 1 of 10.
- It raised a false alarm once: there really were no weather alerts for Guam.

**Not proven yet, and it decides the idea:** do real coding agents make this mistake? If they already use the full package name, our main example is weak. Test, with questions and rules locked before any run: 10 package questions to a real agent, without and with the guard. We need at least 3 false "none found" answers without it and 0 with it. **Not run yet; waiting for Jatin.**

**Others:** the problem is known (blog posts by Tian Pan and Telerik). IBM's agent toolkit asks an AI model to review an answer. Vouqis tests servers in advance. We found no tool that asks the service again to test an empty answer, but our search was short.

## Idea proposal: swap an API and prove it
An API your app uses becomes paid or shuts down. You give the tool the calls your app already recorded (test fixtures or a HAR file). It searches Produck for a replacement. Your coding agent proposes how the fields match, and the recorded answers accept or refuse that. If it passes, you get the adapter. If not, the tool refuses and says why.

**Who it is for:** a solo developer or maintainer. OpenWeather closed One Call 2.5 in June 2024 and many hobby apps had to change. (Weather itself is a poor first example, see the limit below.)

**Live moment:** drop in a recorded call, watch a free service get found and the values line up. Then drop in one that has no safe replacement and watch it refuse.

**Why not the earlier ideas** (our own rating, 10 = seen everywhere):

| Idea | Generic | Reason |
|---|---|---|
| Check the claims in an AI report | 8 | Several entries already check claims or evidence |
| Test services and pick the best | 7 | Treg already compares and routes providers |
| Repair a company's list of data processors | 4 | Fresh, but needs web search credits |
| **Swap an API with proof** | **4** | Parts exist; we found no tool that does all of it |

**Closest tools, code searched on 31 Dec:** Keploy and Replayer record and replay calls to the same API; we found no field mapping to a different provider. Superglue maps fields between systems; in its public code we found no check of a replacement against recorded answers. We searched the code by keyword and did not read all of it.

**Tested 31 Dec, without an AI model:** a full match for **1 of 5** APIs, then 3 of 5 after we corrected two bad recordings. Our limit was 4 of 5, so **that version failed.** Exchange rates, Hacker News and coordinates matched fully. Weather and research papers did not. The right replacement was in Produck's first two results for 5 of 5.

**Known limit:** values that change, such as weather and prices, cannot be checked against old recordings once the old API is gone. Start with stable data: past exchange rates, coordinates, Hacker News posts, package flaws.

**Next test, decides it:** the agent proposes the match, the recorded answers judge it, on 5 new APIs whose answers nobody has looked at. Fewer than 4 of 5: we drop the idea.

## Questions
- @Dev: are you building with us, and how many hours do you have? Which agent do you use?
- @Dev: do you have your own Produck key, and do Exa and Tavily work on it?
- @Dev @Jatin: what is the exact theme text from Discord?
- @Dev: only you can make this repo public. Can you do it by 31 Dec, 18:00 IST?
- @Dev: do you like this idea, or do you have a better one?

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
