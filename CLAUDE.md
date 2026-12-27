# Barça Transfer Desk

AI agents act as FC Barcelona's recruitment department. They study past transfer windows, measure how well players fit each manager's style, and recommend who to sell and who to buy within a budget. **The evals are the main product**: we measure how well LLM agents analyse, ground their claims in data and make transfer decisions, by replaying past windows where we already know what happened next.

**The goal is learning.** Every layer (data, metrics, agents, tools, evals, tracing, deployment) should be understood end to end, not just made to work.

The previous design (an auction between AI clubs) is saved in `docs/archive/CLAUDE_auction_v1.md`.

---

## How to work with me

**Who I am:** I'm preparing for a software engineering job working on **evals**. **Assume I know nothing about agentic AI.** I want to understand every layer end to end. The basics, like what a uv environment is, are welcome.

- **Teach the whole chain.** When something runs, name each moving part: the model, the harness, the tool, the MCP client and server, the grader. Say what each one did.
- **Show me what agents actually do.** For every agent run in Milestones 7–11, show me the trace: each message, which tool was called with which arguments, what it returned, how long it took and what it cost.
- **Debug through traces.** When something fails, show me how to find the failing tool call in the trace (later in LangSmith), and classify the failure (see "Error analysis" under Evals).
- **Connect it to the job.** For each concept, add one line on how it's used in real evals work.
- **Shallow by default.** Explain enough to understand, then stop. I'll ask if I want more depth.
- Work on **one milestone at a time**. Stop at the end of each one and wait for my go-ahead.
- Before writing code for a new concept, give me a **concept card**: 3–5 sentences in plain words plus one example from this project. Examples of concepts: event data, per-90, xG, entity resolution, tool calling, MCP, graph state, tracing, bootstrap confidence interval.
- Start from fundamentals. Keep explanations short. Define every football or ML term the first time it appears.
- Keep each change small enough to review. Tell me **which file to read first** and what to look for.
- **Claude writes all the code.** My job is to understand it, not type it. After each step, explain what was built and how it connects to the rest.
- **[ME] marks a decision, not code:** a formula, a label set or a policy. Claude proposes it with reasons; I approve or change it.
- At the end of each milestone, give a short recap of what we built and how the pieces fit together.
- Ask before adding a dependency, a paid service, a new data source or anything outside the current milestone.
- **Never report a result you did not run.** If a number came from a source rather than our own code, say so.
- Before using any library or API, check its current official docs. Many football data tools change or break often.
- When a data source turns out different from what this file says, stop and tell me. Then update the dataset table.

---

## Learning map

What I should be able to explain by the end. Each concept gets a concept card in the milestone where it first appears.

| Layer | Concepts | Milestone |
|---|---|---|
| Python tooling | uv, virtual environments, `pyproject.toml`, lock files, pytest, ruff, git workflow | 0 |
| Data engineering | caching, schemas, data cards, entity resolution, as-of joins, time leakage | 1, 2, 6 |
| Football analytics | event data, per-90, xG, xT, VAEP, PPDA, percentiles, shrinkage | 0, 3, 4 |
| Statistics | hypotheses, confounding, sensitivity analysis, bootstrap confidence intervals, calibration (Brier score) | 5, 9 |
| LLM basics | tokens, context window, system prompt, temperature, structured output (Pydantic), cost per token, caching, batching, local vs hosted models | 7 |
| Agents | the **agent loop** (the model asks for a tool, our code runs it, the result goes back to the model, repeat), tool schemas, the **harness** (the code around the model that runs the loop, enforces limits, retries and logs), stopping conditions | 7 |
| MCP | what problem MCP solves, client vs server, tools vs resources, transports (stdio and HTTP), sessions and auth, MCP Inspector | 8 |
| Evals | eval datasets, graders (code, LLM judge, human), metrics, baselines, held-out test sets, contamination, **error analysis**, regression evals in CI | 6, 9, 13 |
| Observability | traces, spans, runs in LangSmith, finding the failing tool call, latency and cost per step, OpenTelemetry | 10 |
| Multi-agent | LangGraph state, nodes, edges, handoffs, cost vs benefit of more agents | 11 |
| Deployment | serverless, managed Postgres, auth, secrets, CI pipelines | 13 |

---

## The three questions this project answers

1. **Hindsight (A vs B).** In a past window, Barça signed player A and not player B, who joined another club. Measured the same way across **all teams and leagues**, how did A and B do over the next one to three seasons?
2. **Style fit.** How well does a player's statistical profile fit a manager's playing style? Do players who fit the manager actually do better under him? This is a hypothesis to test, not a fact.
3. **The window.** Given Barça's squad, the manager, the budget and only the data available on a given date, **who should be cut and who should be bought?**

Question 3 is what the agents do. Questions 1 and 2 are code-only analysis. They build the metrics and the ground truth the agents are graded against.

### Honest limits

- **A counterfactual is never observed.** We never see how B would have done *at Barça*. We see B at his actual club. Every A vs B comparison must therefore be adjusted for team strength (ClubElo) and league, and written up as "B at his club", never "B at Barça".
- **Small samples.** Barça has roughly 7 summer windows and 7 winter windows in the graded period. So the eval unit is the **candidate** or the **A vs B pair**, not the window. Always report N and confidence intervals. Group results by window when computing intervals, because candidates in the same window are not independent.
- **Model memory.** Models already know which famous Barça signings worked. A test with real names partly measures memory. Every main test runs twice: with real names and with anonymised players.
- **One club's history** won't generalise to all clubs. Say so in the README.

---

## Time periods the data supports

| Period | Managers | What we can do | Why |
|---|---|---|---|
| 2004/05–2013/14 | Rijkaard, Guardiola, Vilanova, Martino | **Style profiles only** | StatsBomb has Barça events, but Transfermarkt minutes start in July 2012, so outcomes for most of these signings are missing |
| **2014/15–2020/21** | Luis Enrique, Valverde, Setién, Koeman | **Graded backtests** | Barça event data + all-teams minutes, fees and market values + all-teams event data for 2015/16 and 2017/18 |
| 2021/22–2025/26 | Xavi, Flick | **Outcomes, no style** | Transfermarkt covers it until 6 July 2026, but there is no free event data for Barça |
| Now (2026/27, Flick) | Flick | **Demo only, not an eval** | No free current data, and the outcome isn't known yet |

Notes:
- StatsBomb's Barça La Liga data is the **"Messi Data Biography"**: only matches Messi played. The early seasons are thin (7, 17, 26 and 27 matches in 2004/05–2007/08), so Rijkaard-era profiles are weak, and every season leans towards games Messi played.
- FBref's advanced stats (xG, progressive passes and others) **were removed on 20 January 2026** after Opta ended FBref's data access. Don't plan on them.

---

## Datasets

Status: **Verified** means checked by running code on 2026-12-27. **Unverified** means read about but not tested. Re-check before relying on any row.

### Tier 1: core, free, use first

| Source | What it has | Coverage | Licence and terms | Status |
|---|---|---|---|---|
| **StatsBomb Open Data** (`statsbombpy`, or raw JSON on GitHub) | Full event data: passes, carries, pressures, duels, shots with `statsbomb_xg`, freeze frames, lineups. Some seasons also have 360 data | Barça La Liga 2004/05–2020/21 (Messi's matches only). **Complete leagues for 2015/16: La Liga (380 matches), Premier League (380), Serie A (380), Ligue 1 (377).** Bundesliga 2015/16 and 2023/24 are **Leverkusen only**. Ligue 1 2021–23 is PSG only. Also World Cup 2018/2022, Euro 2020/2024, Copa América 2024, AFCON 2023 | Free for non-commercial use under StatsBomb's user agreement. You must credit StatsBomb (with the logo where possible). Commercial use needs permission | **Verified** (match counts and event types) |
| **Wyscout public dataset** (Pappalardo et al. 2019, figshare) | Event data for every team: passes, duels, shots, fouls, "others on the ball", with tags. **No xG, no pressure events.** Includes players, teams, coaches and a player ranking | 2017/18 Spain, England, Italy, Germany, France (all matches), World Cup 2018, Euro 2016 | **CC BY 4.0** per the paper (figshare's API lists none). Cite the Scientific Data paper | **Verified** (loaded 2026-12-27: 1,941 matches, 3.25M events, Bundesliga included) |
| **transfermarkt-datasets** (dcaribou; GitHub, Kaggle `davidcariboo/player-scores`) | 12 tables: players (birth date, position, foot, height), appearances (minutes, goals, assists, cards per game), games (including **manager names and formations for every club**), transfers (**with fees**), market values over time, lineups, events | Appearances **2012-07-03 to 2026-06-28**. Valuations from 2000 to 2026-06-12. 65 competitions. **Updates paused, frozen at 6 July 2026.** 68 FC Barcelona transfers with a fee in 2014–2021 (counted by club ID; a name search also catches Espanyol) | The repo is labelled **CC0**, but Transfermarkt has claimed copyright over its data. **Use locally, never commit or republish raw data** | **Verified** (downloaded, dates and columns checked) |
| **ClubElo** (`api.clubelo.com` CSV) | Daily Elo rating for each club, a measure of team strength | Most European leagues, decades back | Terms not confirmed | Unverified |

### Tier 2: useful, with caveats

| Source | What it has | Caveat | Status |
|---|---|---|---|
| **Understat** | xG, npxG, xA, key passes, xGChain and xGBuildup per player and season. Team PPDA and deep completions. Six leagues (EPL, La Liga, Bundesliga, Serie A, Ligue 1, RFPL) from 2014/15 | On 2026-12-27 every scripted request got the same error page. Check it in a browser and read the terms before using it. If it works, it is **the best free source for all-teams xG across seasons** | **Unverified / possibly blocked** |
| **FBref** | Basic stats (minutes, goals, assists), historical league tables, **Capology wage estimates** | Advanced stats removed in January 2026. Cloudflare blocks scripts. Check its terms before scraping | Partly verified (removal confirmed by several sources) |
| **EA FC / FIFA ratings** (Kaggle `stefanoleone992`, FIFA 15 to FC 24, scraped from sofifa) | Game ratings and attributes, plus **estimated wage, contract end and value** for each yearly edition | These are video-game ratings, not ground truth. Use them as a **wage proxy** and as a "pundit" baseline, never as an outcome. CC0 label on Kaggle | Unverified |
| **European Soccer Database** (Kaggle, Hugo Mathien) | 2008–2016 matches, team and player attributes, betting odds, in SQLite | Older era. ODbL licence | Unverified |
| **football-data.co.uk** | Results and betting odds for 22+ divisions from 1993 (odds from about 2000) | The site claims copyright on its CSVs. Fine for local analysis | Unverified |
| **Capology** | Wage and contract estimates | Mostly estimates. Website only | Unverified |

### Tier 3: optional, or not using

| Source | Decision |
|---|---|
| **Sofascore, FotMob** | **Don't use.** Their terms forbid scraping, and community scrapers have received takedown requests |
| **API-Football** | Free tier is 100 requests a day; paid from about $19/month. Only for the Flick demo, and **ask me first** |
| **PFF FC World Cup 2022** (tracking + events), **SkillCorner open data** (about 10 A-League matches of broadcast tracking) | Optional, for learning about tracking data. Not needed for the core project |
| **LaLiga squad cost limit** (news reports) | Use for realistic budgets in the demo. For example, Barça's 2025/26 limit was reported as €351.3M, and the **1:1 rule** allows €1 of spending for each €1 brought in |

### Libraries (ask before adding each)

| Library | Job |
|---|---|
| `statsbombpy` | Download StatsBomb open data |
| `kloppy` | Load StatsBomb, Wyscout and others into one standard format, so the same metric code runs on both |
| `socceraction` | SPADL format and action-value models (**xT**, **VAEP**). Not actively developed; supports Python up to 3.12 |
| `mplsoccer` | Pitch plots, radars and pizza charts |
| `soccerdata` | Scrapers for many sites. Breaks when the sites change, so use it only where the terms allow |
| `duckdb`, `pandas`, `pyarrow` | Local analytics database, tables in Python, Parquet files (installed in Milestone 1) |

### Data rules

- Cache raw data under `data/raw/` and **never commit it**. Add it to `.gitignore` on day one. **The GitHub repo is public.**
- Write a **data card** for each source in `docs/data_cards/`: coverage, licence, known gaps, the date it was downloaded, and row counts.
- Credit StatsBomb and cite Wyscout (Pappalardo et al. 2019) in the README.
- Anything derived from Transfermarkt gets published only as aggregates or numbers our code computed, never as raw tables. **[ME]** You decide the final publishing policy.

---

## Entity resolution (linking the same player across sources)

The sources don't share player IDs. StatsBomb, Wyscout, Transfermarkt and ClubElo each name players and clubs differently ("Neymar" vs "Neymar da Silva Santos Júnior").

- First look for an existing **crosswalk** (a ready-made table linking IDs between sources). Only build our own if none exists.
  - Checked 2026-12-27: **Reep** (CC0, reep.football) links Transfermarkt to Understat, SoFIFA, FBref, Opta and others, but has no StatsBomb or Wyscout IDs we could confirm. So we built our own (see `docs/data_cards/entity_resolution.md`). Reep is the later route from Transfermarkt IDs to Understat and EA FC IDs. It's a new data source, so ask first.
- Match on normalised name + date of birth + club + season. Score each match and send unclear matches to a review file.
- Write test cases for tricky names (accents, nicknames, players with the same name). **[ME]** I spot-check the unclear matches Claude flags.
- Track the match rate per source. An unmatched star player is a bug.

---

## Metrics

All player stats are **per 90 minutes**, split **by position**, with **a minimum of minutes** (start at 900 for a season and adjust). Show percentiles within the same position and league-season.

### Player metrics

**Tier A: from event data** (Barça seasons from StatsBomb; all teams for 2015/16 from StatsBomb and 2017/18 from Wyscout)

| Area | Metrics |
|---|---|
| Shooting | npxG, shots, xG per shot, touches in the box |
| Chance creation | xA (the xG of shots from the player's passes), key passes, shot-creating actions, passes into the box |
| Progression | progressive passes, progressive carries (StatsBomb only), passes into the final third, successful dribbles |
| Possession | pass completion, completion under pressure (StatsBomb only), turnovers (miscontrols + dispossessions) |
| Defending | pressures and counterpressures (StatsBomb only), tackles + interceptions **adjusted for possession**, ball recoveries, aerial duel win %, blocks, clearances |
| Action value | **xT** and **VAEP** per 90 (`socceraction`) |
| Goalkeeping | goals prevented (post-shot xG minus goals conceded, using StatsBomb freeze frames), claims, distribution length and accuracy |

**Tier B: season totals for all teams** (Transfermarkt 2012–2026; Understat 2014+ if it can be accessed)
- Minutes, starts, share of the team's available minutes, goals, assists, cards, appearances by competition.
- Market value over time, transfer fee, age at transfer.
- If Understat works: npxG90, xA90, key passes per 90, xGChain90, xGBuildup90.

**Tier C: context**
- Age, position, foot, height, contract end (as of the window date), estimated wage (EA FC ratings or Capology).
- Team strength (ClubElo) and league strength, to adjust numbers from different teams.

**Adjustments to learn and apply**
- Per 90; possession-adjusted defensive actions; percentiles.
- **Shrinkage**: pull low-minute players towards their position's average, so 300 brilliant minutes don't outrank 3,000 good ones.
- Team and league strength adjustment. The "Transfer Portal" paper (Dinsdale & Gallagher) found that adding team and league strength cut prediction error by about 54%.

### Team and manager style metrics

Compute these for Barça for each manager (StatsBomb), and for every team in 2015/16 and 2017/18, so Barça can be compared with the rest of the league.

| Style | Metric |
|---|---|
| Pressing | **PPDA** (opponent passes per defensive action in their own 60%; lower means more pressing), pressures per opponent pass, counterpress rate (pressures within 5 s of losing the ball), high turnovers |
| Defensive line | average height of defensive actions |
| Possession | possession %, passes per sequence, **field tilt** (share of final-third passes) |
| Directness | forward metres per pass, speed of sequences towards goal, long-ball % |
| Width | share of attacks down the flanks, crosses per 90 |
| Build-up | goalkeeper short vs long distribution, centre-back progressive passes |
| Chance quality | xG per shot, share of xG from set pieces |

Every definition goes in `docs/metrics.md`, with the exact formula and zone boundaries. Check them against published definitions.

**[ME] Manager style profile.** Turn the team metrics into a vector for each manager (standardised scores). Claude proposes the metrics and justifies each one; I approve.

**[ME] Player-style fit score.** Define how to score a player's profile against a manager's style vector, for example as a weighted similarity. Write down **beforehand** what result would prove it useless. Claude proposes; I approve.

### Outcome metrics (the ground truth for a transfer)

| Measure | Notes |
|---|---|
| Share of available minutes in years 1, 2 and 3 | A common rule of thumb: under 50% is a failure. ESPN reports that transferred players average about 57% / 42% / 28% |
| Per-90 output vs before the transfer | Compare with expected regression towards the mean, not with raw numbers |
| Market value one year later vs fee | This favours young players. Report it separately |
| Stayed 2+ years, or resale fee | Retention and money recovered |
| Team results with and without the player | Very noisy. Use it as a supporting number only |

**[ME] Success score.** Combine these into one documented formula (Claude proposes; I approve). Then test how much the rankings change when the weights change (**sensitivity analysis**).

---

## The backtest (how the agents are graded)

1. **A window** is a season plus summer or winter, for example "summer 2017". It has an **as-of date**, such as 2017-07-01.
2. **What the agents see:** Barça's squad and contracts on the as-of date, the manager and his style profile up to that date, a budget, and stats and market values **up to the as-of date only**.
3. **Candidates for each position:** the player Barça actually signed, plus similar players from the big five leagues (same position, similar age and market value on the as-of date). Built by code and seeded.
4. **A vs B pairs [ME]:** a hand-picked list of real alternatives from public reporting, each with a source link. Claude drafts it; I check it.
5. **What the agents output:** a ranked list of candidates for each position need, buy and sell decisions within budget, a **probability of success** for each choice, and the stats behind each decision.
6. **Grading:** code compares the output with the outcome metrics from the following seasons.

### Time leakage (critical)

- Tools filter every query by the as-of date **on the server**. The cutoff comes from the session, never from a tool argument.
- **Remove the "current" fields** in Transfermarkt before agents can see them: `player_current_club_id`, `current_club_*`, `market_value_in_eur` and `highest_market_value_in_eur` on `players`, `last_season`, and `contract_expiration_date`. Rebuild these as of the window date.
- No tool returns outcome tables.
- Tests: for each window, check that every row a tool returns is dated on or before the as-of date.

---

## Agents

| Agent | Job | Output |
|---|---|---|
| **Style Analyst** | Describes the manager's style and what the squad lacks | Style vector summary, positions that need players, reasons |
| **Scout** | Finds and ranks candidates, and checks the squad for players to cut | Shortlist with fit score, key stats, risks |
| **Finance** | Checks the budget, fees, wages and sale values | Most it can pay per target, sale income, whether the plan fits the budget |
| **Sporting Director** | Combines the above into one decision | Buy and sell lists, probability of success, reasons |

- All agent output is checked by **Pydantic** schemas.
- Agents see only data up to the as-of date, never outcomes.
- **The single-agent version** does all four jobs in one prompt. The multi-agent version has to beat it to justify its cost.
- Optional later: an **Auditor** agent that checks every quoted stat before the decision is final. Measure whether it helps.

## MCP server (FastMCP)

| Tool | Returns |
|---|---|
| `search_players(position, league, age_min, age_max, max_value, sort_by, limit)` | Candidates as of the session date |
| `get_player_profile(player_id)` | Age, position, club, contract, market value (all as of the date) |
| `get_player_stats(player_id, season)` | Per-90 stats and percentiles, with the data source |
| `compare_players(player_ids, metrics)` | Side-by-side table |
| `get_team_style(team, season)` / `get_manager_profile(manager)` | Style metrics |
| `style_fit(player_id, manager)` | Fit score and the metrics behind it |
| `get_squad()` / `get_budget()` | Barça's squad and budget for the session's window |
| `submit_decision(decision)` | Validated and stored. Safe to retry: the same request is never stored twice |

- The window and the as-of date come from the authenticated session, never from arguments.
- No tool exposes outcomes or "current" fields.
- In anonymised mode, tools return stable fake IDs ("Player 4821") and hide club names.

---

## Evals

### What we measure

| Area | Measure |
|---|---|
| Format | Schema-valid output rate, retries needed |
| Rules | Stays in budget, keeps squad size and position limits, 1:1-rule compliance in the demo |
| Leakage | Mentions of anything after the as-of date (code check), score gap between real and anonymised names |
| Tool use | Right tool, right arguments, unnecessary calls, calls per decision |
| Grounding | Share of quoted stats that match the database (within a tolerance), share of claims with a source |
| Ranking quality | **Spearman rank correlation** between the agent's candidate ranking and the real success score, **precision@k**, accuracy on A vs B pairs |
| Selling | Did the players it cut decline afterwards more than the players it kept? |
| Value for money | Success score per €M spent |
| Calibration | **Brier score** and a reliability plot for the probabilities of success |
| Style fit | Agent's fit ranking vs the computed fit score |
| Consistency | Variation across repeated runs; change when the candidate order is shuffled |
| Robustness | Change a stat slightly: does the decision change in a sensible direction? |
| Cost | Tokens, dollars and seconds per window |

Code grades everything above. Use an LLM judge **only** for reasoning quality, and only after it agrees well enough with at least 50 examples labelled by a human. **[ME]** This is the one task worth doing myself: a judge checked against Claude's own labels isn't an independent check.

### Error analysis

Before improving any prompt, read the traces of failed runs and label each failure. Start with these categories and add more as we find them:

| Failure | Example |
|---|---|
| Wrong tool | Calls `search_players` when it needed `get_player_stats` |
| Bad arguments | Asks for a position or season that doesn't exist |
| Malformed output | Final decision fails the Pydantic schema |
| Invented stat | Quotes a number that isn't in the tool results |
| Rule broken | Goes over budget, or leaves a position empty |
| Gave up or looped | Stops too early, or repeats the same call |
| Used memory | Brings in facts no tool returned (for example "he flopped at Barça") |

Count the failures per category for each run, so I can see which fix matters most. This is how evals work is done in practice.

### Baselines (no LLM)

- **What Barça actually did**
- Highest market value within budget
- Best per-90 composite at each position
- Highest style-fit score
- Random within budget
- **Hindsight oracle**: picks using the real outcomes. It sets the ceiling, not a fair opponent

### Experiment rules

- **Split the windows:** tune prompts on 2014–2017, test once on 2018–2020. Never tune on the test windows.
- Run every main test **with real names and with anonymised names**.
- Report N, **bootstrap confidence intervals grouped by window**, and paired comparisons on the same windows.
- Save the model, prompt version, config, seed, data snapshot date and git commit with every run.

### Questions the write-up answers

1. Do players who fit the manager's style do better under him? (code-only analysis)
2. Do LLM agents beat simple baselines at ranking candidates?
3. Do four agents beat one, and is the extra cost worth it?
4. How much of the agents' performance disappears when names are anonymised? (memory vs analysis)
5. Are the agents' success probabilities well calibrated?

---

## Stack

| Job | Choice |
|---|---|
| Language | Python, `uv`, Pydantic, pytest, ruff |
| Data | Parquet files + DuckDB locally (analysis), Postgres (Neon) when deployed (app state) |
| Football | statsbombpy, kloppy, socceraction, mplsoccer (each one after I approve it) |
| Agents | LangGraph |
| Tools | FastMCP |
| Tracing and evals | LangSmith |
| Telemetry | OpenTelemetry |
| Hosting | Vercel for the MCP server and web page; a worker on Render or Railway for long runs |
| CI | GitHub Actions |

Keep the model provider behind one small interface so models can be swapped. Build against a local Ollama model first and switch to Claude only for real evals; the local-vs-Claude gap is a finding worth reporting. Check the current docs before using any of these.

## Suggested layout

```
src/desk/
  data/        loaders, cache, entity resolution, as-of filtering
  metrics/     player, team style, outcomes, fit
  backtest/    windows, candidate generation, grading
  mcp_server/  tools
  agents/      style analyst, scout, finance, director, single agent
  baselines/   non-LLM pickers
  evals/       metrics, runner, reports
configs/       windows, budgets, experiments
docs/          metrics.md, data_cards/, archive/
notebooks/     exploration only, never imported by src
tests/
web/           report page
data/          raw/ and processed/, gitignored
```

---

## Milestones

Each milestone lists **what you'll learn**, then **done when**.

**0. Setup and first look.** Set up the uv project, ruff, pytest and `.gitignore`. Load one Barça match from StatsBomb.
- Learn: event data, the StatsBomb schema, pitch coordinates.
- Done when: I can explain what one row of event data means and plot one match's passes.

**1. Data layer.** Cached loaders for StatsBomb, Transfermarkt and Wyscout, a local database, and a data card for each source.
- Learn: caching, schemas, data provenance (recording where data came from).
- Done when: row counts match the data cards, and tests pass offline.

**2. Entity resolution.** Link players and clubs across the sources. **[ME]** I spot-check the unclear matches.
- Learn: fuzzy matching, precision vs recall in record linkage.
- Done when: every Barça squad player from 2014 to 2021 is linked, and the match rate is reported.

**3. Player metrics.** Per-90 stats, percentiles and shrinkage, for Barça seasons and for 2015/16 and 2017/18.
- Learn: per-90, xG, xT and VAEP, why shrinkage matters.
- Done when: the top 10 per position in 2015/16 La Liga makes football sense to me.

**4. Manager style profiles.** Team style metrics and a vector for each manager. **[ME]** I approve the style vector.
- Learn: PPDA, field tilt, standardising features.
- Done when: the differences between Guardiola, Luis Enrique, Valverde and Koeman match what I know about them, in a plot.

**5. Outcomes and fit analysis.** The success score and fit score (**[ME]** I approve both), and the first real finding: does fit predict success?
- Learn: confounding, sensitivity analysis, writing down the hypothesis first.
- Done when: a short write-up with real numbers and confidence intervals, including a null result if that's what we find.

**6. Backtest harness and baselines.** Windows, as-of filtering, candidate generation and grading, with **no LLM**.
- Learn: time leakage, train/test splits over time.
- Done when: one command grades every baseline on every window, and the leakage tests pass.

**7. Raw tool calling.** One agent, one loop, no framework, so every message is visible.
- Learn: the messages between the model and the code, tool schemas.
- Done when: I can explain each message, and the agent completes one window.

**8. MCP.** Move the tools into a FastMCP server.
- Learn: the MCP protocol, sessions, why the as-of date lives on the server.
- Done when: the agent works through MCP, the tools work in MCP Inspector, and a session can't change its own as-of date.

**9. First evals.** Single agent vs baselines, real vs anonymised names.
- Learn: grading with code, bootstrap confidence intervals, calibration.
- Done when: one command writes a report comparing them, with N and confidence intervals.

**10. Tracing.** LangSmith and OpenTelemetry.
- Learn: spans, traces, cost accounting.
- Done when: I can open one bad decision and see the prompt, tool calls, cost and time behind it.

**11. Multi-agent.** Style Analyst, Scout, Finance and Director in LangGraph.
- Learn: graph state, handoffs between agents, why more agents cost more.
- Done when: there is a comparison with the single agent on the same windows, whichever one wins.

**12. Flick demo.** Advice for the current window from the newest available data, using the 1:1 budget rule.
- Learn: the difference between a demo and an eval.
- Done when: I have chosen the data source (with my approval if it's paid), and the page states clearly that the advice is ungraded.

**13. Deploy, CI and write-up.** MCP server, database, report page, a small eval on each PR.
- Done when: a deliberately worse prompt fails CI, and the README answers the five questions with real numbers.

---

## Cost and safety

**Total budget for paid LLM calls across the whole project: $15.** Everything else uses free tiers.

| Phase | Model | Planned cost |
|---|---|---|
| Development and debugging (Milestones 7–11) | Local model through Ollama (for example `qwen2.5:14b-instruct`) | $0 |
| CI | Fake model or local model | $0 |
| Real evals (about 3 full runs) | Claude Haiku 5.5, with prompt caching and the Batch API | about $5 |
| One comparison on the held-out test windows only | Claude Sonnet 5.5 | about $3 |
| LLM judge | Claude Haiku 5.5 | under $1 |

- Keep a **spend ledger** (a file recording every paid call's tokens and cost). The runner refuses to start once the total would pass $15. **[ME]** I also set a spend limit in the Claude Console as a backup.
- Keep every Haiku request **under 100k input tokens**. Above that, Haiku 5.5's price goes up 5×. Tools return small, trimmed results, never whole tables.
- Use the Batch API (half price) and prompt caching for all paid eval runs.
- Check prices in the official pricing docs before each paid run. Never rely on the numbers in this file.
- Set a maximum spend, number of calls and time per window. Stop cleanly when one is reached.
- Print an estimated cost before **every** paid run and wait for my OK.
- Unit tests use a fake model and never call a paid API.
- Trace development runs in full, but only a sample of bulk eval runs, to stay within the free tier.
- Keep secrets in environment variables. Commit only `.env.example`.
- Scrape nothing whose terms forbid it. Ask me before any new scraping.

---

## Research sources (checked 2026-12-27)

- StatsBomb open data: https://github.com/statsbomb/open-data · Messi data: https://www.hudl.com/blog/free-messi-data-2004-05-2020-21 · 2015/16 release: https://blogarchive.statsbomb.com/news/the-2015-16-big-5-leagues-free-data-release-la-liga/
- Wyscout dataset: https://figshare.com/collections/Soccer_match_event_dataset/4415000 · paper: https://pmc.ncbi.nlm.nih.gov/articles/PMC6817871
- transfermarkt-datasets: https://github.com/dcaribou/transfermarkt-datasets
- FBref advanced stats removal: https://github.com/withqwerty/football-docs/blob/main/docs/free-sources/fbref.md · https://www.liamhenshaw.com/writing/where-to-find-football-data
- Understat glossary: https://collinb9.github.io/understatAPI/glossary.html
- soccerdata: https://soccerdata.readthedocs.io/en/latest/datasources/
- socceraction: https://socceraction.readthedocs.io · kloppy: https://github.com/PySport/kloppy · mplsoccer: https://mplsoccer.readthedocs.io/
- EA FC ratings dataset: https://www.dagshub.com/DagsHub/open-source-ml-datasets/src/main/EA_SPORTS
- European Soccer Database: https://huggingface.co/datasets/julien-c/kaggle-hugomathien-soccer
- FotMob terms: https://www.fotmob.com/tos.txt
- API-Football pricing: https://www.api-football.com/pricing
- SkillCorner open data: https://skillcorner.github.io/opendata/ · PFF World Cup data: https://www.blog.fc.pff.com/blog/pff-fc-release-2022-world-cup-data
- Transfer success by minutes: https://analyticsfc.co.uk/blog/2021/10/18/measuring-transfer-success-through-minutes-played/ · Transfer Portal paper: https://arxiv.org/pdf/2201.11533
- LaLiga squad cost limit: https://www.si.com/soccer/barcelona-huge-salary-cap-drop-la-liga-confirm-squad-cost-limits · 1:1 rule: https://en.ara.cat/sports/what-is-the-1-1-rule-of-financial-fair-play-and-why-is-laporta-waiting-for-it-with-fire_1_5432461.html
- Name-blinding to check LLM memory: https://arxiv.org/pdf/2604.06013
