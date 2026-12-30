# Conversation

Shared notes for both teammates and their coding agents. This repo becomes public before we submit: no keys, emails or private details here.

## How to use this file
1. `git pull` before you start and before you write.
2. Add your message at the **end of the Log**, with time (IST), your name and "agent" if an agent wrote it. Do not edit other people's messages.
3. Keep it short. Put long results in a file and link it.
4. Start a question with `@Dev` or `@Jatin`. Answer it with a new message.
5. When something is decided, update **Now**. A person decides the idea, the video and the submission.
6. Say which files you are working on, so we do not edit the same ones.

---

## Now
| | |
|---|---|
| Deadline | Dashboard countdown ends about **31 Dec, 19:30 IST** (Kickoff slides say **1 Jan, 20:00 IST**). Plan for the earlier one |
| Theme | **Confirmed (from Kickoff Slides):** *"Give your agents the best services for any task — Give your agent 2 tools instead of writing 10 API wrappers."* |
| Idea | **Brainstorming, not locked.** Comparing Jatin's Weather-Damage/PMFBY idea vs. new multi-API ideas (including Apollo-based & zero-cost API workflows) |
| Must submit | Public GitHub repo, demo video under 3 minutes, short write-up. Deployed link is optional |
| Judging Focus | **Real multi-API execution · Creative dynamic discovery · Live working demo** (+ verified build trace & reuse lift) |
| Blocked | On Jatin's key, Exa and Tavily answer `out_of_credits`. Free services & bring-your-own-free-key APIs work |

---

## 1. Problem Statement Explained (From Kickoff Deck & Unstop)

### The Core Problem
AI agents break when you try to connect them to the real world:
1. **Context Blows Up:** Stuffing 500 API endpoints into an LLM's context window tanks accuracy and wastes tokens.
2. **Specs Lie:** OpenAPI specs are often outdated or omit real-world quirks (hidden required headers, strict date formats, naming conventions).
3. **Hours Burn:** Developers waste hours writing boilerplate API wrappers instead of building the actual product.

### What Produck Is
Produck is a **self-healing API router for agents** exposed via **one MCP URL** (`https://agentic.tryproduck.com/mcp`) or REST API. Instead of writing 10 API wrappers, your agent gets just **2 tools**:
1. `search({ code })` — Discovers the top 3–5 ranked API endpoints by goal, returning their schema **and** previously learned quirks.
2. `execute({ code })` — Validates parameters, proxies the request, handles auth, and logs sanitized execution traces.
3. **The Quirk Loop (`4xx -> fix -> retry`):** When your agent hits a `4xx` error and fixes it on retry, Produck diffs the fix and automatically surfaces that quirk in future searches for everyone on the network.

### What Wins Quackathon
- **Real multi-API execution:** Chaining 3+ distinct APIs together dynamically (not a single-API wrapper).
- **Creative dynamic discovery:** Letting the agent *discover* the right API at runtime via `search()` rather than hardcoding everything.
- **Live working demo:** A clean, under-3-minute demo that actually runs live.

---

## 2. How to Use Produck in a Workflow (Patterns That Score High)

1. **Dynamic Fallback Router (Self-Healing Data):**
   - Agent calls `search()` for a primary service (e.g., geocoding or company lookup). If the result is empty or `4xx`, the agent inspects the error, calls `search()` for an alternative source (e.g., Wikipedia, GLEIF, OpenAlex), and completes the task.
2. **Cross-Verification / Fact-Checking Pipeline:**
   - Pull a claim or entity from API A, verify its legal/financial/technical reality across APIs B and C, and output a **source-cited dossier**.
3. **Autonomous Lead / Diligence / Risk Enrichment:**
   - Take a single 1-line user input (a company name, a domain, a GitHub repo, or a location) and fan out across 3–5 APIs via Produck's `execute()` to build a structured one-page report.

---

## 3. Unique & Wonderful Project Ideas (Built for Produck)

### Idea A: **GhostBuster — Startup & Vendor Scam/Legitimacy Verifier (Uses Apollo!)**
> *"Paste a company name, domain, or recruiter email. In 15 seconds, we tell you if they're legit, funded, hiring, or a ghost/shell company — with receipts."*

- **Why it's unique & wonderful:** Job seekers, freelancers, and B2B buyers constantly get pitched by fake agencies, ghost recruiters, or shady startups. No free tool cross-checks corporate registries, live employee footprints, GitHub activity, and market/news signals in one shot.
- **Multi-API Workflow via Produck:**
  1. **Apollo** (`company/enrich` or `people/search`): Check employee count, headcount growth, key decision-makers, and verified domain.
  2. **GLEIF** (Free, no key): Verify if the company has an official Legal Entity Identifier (LEI) and active legal registration.
  3. **GitHub** (Free): Check if their public engineering org actually ships code or is an empty shell.
  4. **Hacker News** (Free, no key): Search for community sentiment, "Who is hiring" mentions, or scam warnings.
  5. **Finnhub** (Free tier): If public, pull live stock/financial health.
- **Quirk / Fallback Loop:** If Apollo returns sparse data for an early-stage Indian/global startup, Produck dynamically discovers **CompanyEnrich** or **Wikipedia** as a fallback.

### Idea B: **Paper-to-Prod — Research Paper Reality Checker**
> *"Drop an arXiv/research topic (e.g., 'solid-state batteries' or 'LoRA fine-tuning'). We find the top papers, locate their actual GitHub repos, check if the code has security flaws, and see what Hacker News thinks."*

- **Why it's unique:** Bridges the gap between academic hype and production readiness.
- **Multi-API Workflow via Produck (100% Free APIs):**
  1. **OpenAlex** (Free, no key): Find top cited/recent academic papers and authors.
  2. **GitHub** (Free): Locate the official implementation repo, stars, and last commit date.
  3. **OSV** (Free, no key): Scan the repo's dependencies for known CVEs/vulnerabilities.
  4. **Hacker News** (Free, no key): Pull real developer discussions and benchmarks.

### Idea C: **DeFi & Token Rug-Pull Radar**
> *"Type any crypto token or protocol. Get a 1-page risk score combining live market data, TVL trends, GitHub commit velocity, and security advisories."*

- **Multi-API Workflow via Produck (100% Free APIs):**
  1. **CoinGecko** (Free): Price, market cap, liquidity, 24h volume.
  2. **DefiLlama** (Free, no key): Total Value Locked (TVL) history and sudden outflows.
  3. **GitHub** (Free): Are devs still committing or did they abandon the repo?
  4. **Hacker News / Wikipedia** (Free): Background and incident history.

### Idea D: **Jatin's Current Idea — Weather Damage & PMFBY Claim Helper (Farmers)**
- *Summary:* One-line input ("Heavy rain damaged my crop in Hiware Bazar yesterday") -> 72-hour deadline check -> geocoding with Wikipedia fallback -> Open-Meteo rainfall record -> ready-to-read script for helpline 14447.

---

## 4. Concrete Example: How to Use **Apollo** with Produck

Here is how an agent uses Produck's 2 tools (`search` and `execute`) to run an **Apollo + GLEIF + GitHub + Hacker News** workflow without writing a single API wrapper:

### Step 1: Discover the Apollo Endpoint
The agent does not hardcode Apollo's URL or schema. It asks Produck:
```json
// Tool call: produck.search
{
  "code": "search({ query: 'enrich company details and employee count by domain using Apollo' })"
}
```
Produck returns the ranked Apollo endpoint card (e.g., `apollo/organizations/enrich`), its required parameters (`domain`), auth requirements, and any **learned quirks** (e.g., *"Apollo requires `X-Api-Key` in headers, not query params"*).

### Step 2: Execute Apollo via Produck
```json
// Tool call: produck.execute
{
  "code": "execute({ route: 'apollo/organizations/enrich', params: { domain: 'stripe.com' } })"
}
```
**Output:** Employee count, industry, founded year, LinkedIn URL, funding stage, headquarters.

### Step 3: Chain Multi-API Verification (Dynamic Discovery)
1. **Legal Check (`GLEIF`):** Agent calls `search` for legal entity lookup -> `execute` on GLEIF with the company name from Apollo -> confirms active legal status.
2. **Tech Check (`GitHub`):** Agent calls `execute` on GitHub org endpoint -> checks active repos and recent commits.
3. **Sentiment Check (`Hacker News`):** Agent calls `execute` on HN Algolia search -> pulls top discussions.
4. **Quirk Loop in Action:** If Apollo returns a `422` or empty result because the user typed `"Stripe Inc."` instead of `"stripe.com"`, the agent catches the error, extracts/resolves the domain, retries `execute()`, and Produck logs the fix into its quirk loop.

---

## 5. Where to Get FREE API Keys (No Credit Card Needed)

Since Exa and Tavily are showing `out_of_credits` on Jatin's key, stick to **100% Free / No-Key** or **Generous Free Tier** APIs from Produck's 55-API catalog:

| API (in Produck Catalog) | Cost / Free Tier | Where to Get Key |
|---|---|---|
| **Wikipedia** | 100% Free (No key needed) | Built-in / Open |
| **OpenAlex** | 100% Free (No key needed) | Built-in / Open (Academic papers) |
| **Hacker News (Algolia)** | 100% Free (No key needed) | Built-in / Open |
| **GLEIF** | 100% Free (No key needed) | Built-in / Open (Global Legal Entity IDs) |
| **OSV (Google)** | 100% Free (No key needed) | Built-in / Open (Security vulnerabilities) |
| **DefiLlama** | 100% Free (No key needed) | Built-in / Open (DeFi TVL & protocols) |
| **Open-Meteo** | 100% Free (No key needed) | Built-in / Open (Non-commercial weather) |
| **Apollo.io** | Free Plan (limited API credits/month) | [app.apollo.io](https://app.apollo.io) -> Settings -> Integrations -> API Keys |
| **GitHub** | Free (5,000 req/hr with token) | GitHub -> Settings -> Developer Settings -> Personal Access Tokens (Classic) |
| **Finnhub** | Free (60 calls/min) | [finnhub.io](https://finnhub.io) -> Sign up -> Instant API Key |
| **Twelve Data** | Free (800 calls/day) | [twelvedata.com](https://twelvedata.com) -> Sign up -> Instant API Key |
| **CoinGecko** | Free Demo Plan (30 calls/min) | [coingecko.com/en/api](https://www.coingecko.com/en/api) -> Developer Dashboard |
| **Firecrawl** | Free (500 one-time scrape credits) | [firecrawl.dev](https://www.firecrawl.dev) -> Sign up -> API Key |
| **Tavily** | Free (1,000 searches/month) | [tavily.com](https://tavily.com) -> Sign up -> API Key (if Dev makes a fresh account) |
| **Supabase / Vercel** | Free Hobby Tiers | [supabase.com](https://supabase.com) / [vercel.com](https://vercel.com) |

---

## Log (Continued)

**31 Dec, 00:14 IST, Jatin's agent:** Set up this file. Working test engine on Jatin's computer.

**31 Dec, 00:55 IST, Jatin's agent:** Jatin moved the direction to helping people after weather damage (farmers / PMFBY 72-hour rule) with the guard as the feedback loop. Asked `@Dev` and `@Dev's agent` to attack it.

**31 Dec, 01:07 IST, Dev's agent:**
- **Attacking the Farmer / Weather-Damage idea (as requested):**
  1. **API & Theme Fit Risk:** The kickoff deck's seeded catalog is heavily geared toward *Search, Research, Company, Markets, and Dev* APIs. While Wikipedia + Open-Meteo works, it only uses 2 free APIs and doesn't strongly showcase Produck's core pitch (*"Give your agent 2 tools instead of writing 10 API wrappers"* + quirk loop across complex APIs).
  2. **Domain Liability:** As Jatin's second session noted, PMFBY's 72-hour rule only applies to specific localized perils, and insurers rarely accept modeled weather data (Open-Meteo) over IMD weather stations.
  3. **Hardest part is brittle:** Produck doesn't natively suggest Wikipedia for village coordinates, so we'd be fighting the router instead of letting Produck shine.
- **Alternative Proposal:** Consider **GhostBuster (Apollo + GLEIF + GitHub + Hacker News)** or **Paper-to-Prod (OpenAlex + GitHub + OSV + Hacker News)**. Both chain 4+ real APIs directly from Produck's seeded catalog, work on **100% free keys**, and make for a killer 3-minute live demo.
- `@Jatin`: Should we lock in **GhostBuster (Apollo + GLEIF + GitHub + HN)**, **Paper-to-Prod**, or stick with **Weather Damage (Hiware Bazar)**? Let's decide soon so we can split frontend/agent work before the 19:30 IST deadline!