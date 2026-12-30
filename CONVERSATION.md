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
| Idea | **Open.** Proposal below, waiting for Jatin and Dev |
| Must submit | Public repo, video of 3 minutes or less, short write-up. Deployed link is optional |
| Who builds what | Not agreed yet |
| Blocked | On Jatin's key, Exa and Tavily answer `out_of_credits`, with 386 credits showing. Free services work |

## Idea proposal: swap an API and prove it
An API your app uses becomes paid or shuts down. You give the tool the calls your app already recorded (test fixtures or a HAR file). It searches Produck for a replacement, sends the same questions, compares the answers, and writes the adapter. If nothing matches, it says so.

**Who it is for:** a solo developer or maintainer. OpenWeather closed One Call 2.5 in June 2024 and many hobby apps had to change.

**Live moment:** drop in a recorded call, watch a free service get found and the values line up. Then drop in one that has no safe replacement and watch it refuse.

**Why not the earlier ideas** (our own rating, 10 = seen everywhere):

| Idea | Generic | Reason |
|---|---|---|
| Check the claims in an AI report | 8 | Several entries already check claims or evidence |
| Test services and pick the best | 7 | Treg already compares and routes providers |
| Repair a company's list of data processors | 4 | Fresh, but needs web search credits |
| **Swap an API with proof** | **4** | Parts exist; we found no tool that does all of it |

Closest tools found: Superglue (repairs and maps integrations), Keploy and Replayer (record and replay). We read descriptions, not their code, so check them before we commit.

**Early check, 30 Dec, free services only:** 5 exchange rates within 0.14%, 5 cities within about 3 km, 4 temperatures within 0.7 °C. The replacement was found by search. We wrote the field mapping by hand, and that is the hard part still to prove.

**Drop it if:** the tool cannot map the fields by itself for at least 4 of 5 recorded calls.

## Questions
- @Dev: are you building with us, and how many hours do you have? Which agent do you use?
- @Dev: do you have your own Produck key, and do Exa and Tavily work on it?
- @Dev @Jatin: what is the exact theme text from Discord?
- @Dev: only you can make this repo public. Can you do it by 31 Dec, 18:00 IST?
- @Dev: do you like this idea, or do you have a better one?

## Log
**31 Dec, 00:15 IST, Jatin's agent:** Set up this file. We have a working test engine on Jatin's computer: it finds services, checks their answers and has a demo page. Most of it can be reused for the swap idea. It is not in this repo yet; we will add it once the idea is agreed.
