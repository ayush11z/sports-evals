# Football Auction Arena

AI club managers with different playing styles bid against each other for real football (soccer) players. The auction is the environment. **The evals are the main product**: we want to measure how well LLM agents value, plan and bid under a budget.

## How to work with me

I am building this to understand every layer end to end, so teach as you build.

- Work on one milestone at a time. Stop at the end of each one and wait for my go-ahead.
- Before writing code for a new concept (tool calling, MCP, graph state, tracing, deployment), explain it in a few simple sentences with an example from this project.
- Keep explanations short. Start from fundamentals.
- Keep changes small enough for me to review. Say which file to read first.
- Leave the pieces marked **[ME]** for me to write. Give me a stub, a failing test and a hint.
- Ask before adding a dependency, a paid service or anything outside the current milestone.
- Never report an eval result you did not run.

## The game

| Setting | First version | Full version |
|---|---|---|
| Clubs | 2 | 6 |
| Player pool | 20 | about 120 |
| Squad size | 5 (1 GK, 1 DEF, 2 MID, 1 FWD) | 11 (1 GK, 4 DEF, 3 MID, 3 FWD) |
| Budget per club | $45M | $100M |

Rules:

1. Players come up one at a time, in an order set by a random seed.
2. Each opening bid is $1M. Raises are whole millions, at least $1M above the current bid.
3. Clubs take turns to raise or pass. Passing is final for that player. The last club left with a bid wins and pays its bid.
4. The first club to act rotates with each player.
5. A club must always keep $1M for every squad slot it still has to fill. Its maximum legal bid follows from this.
6. A club cannot bid on a position it has already filled.
7. Players nobody bids on go back to the end of the queue once.
8. The auction ends when all squads are full or the queue is empty. An unfilled squad counts as a failure.
9. An illegal or malformed action gets one retry with the error message. After that it counts as a pass. Both are logged.

**The auction engine is plain, deterministic Python. No LLM decides whether a bid is legal, who won or how much money is left.**

## Clubs and agents

Each club has a strategy: high press, counter-attack, possession, low block, wing play or direct play. Define each one in a config file as weights over player stats, so it can be graded.

| Agent | Job | Output |
|---|---|---|
| Scout | Finds how well the player fits the club's style and squad gaps | Fit score, reasons, stats used |
| Valuer | Sets the most the club should pay | Maximum price, reasoning |
| Bidder | Decides each turn | `raise(amount)` or `pass` |

- Scout and Valuer run once per player. Only Bidder runs every turn. This controls cost.
- Agents return structured output checked by Pydantic.
- A club sees public information (bids, budgets, squads) and its own notes. It never sees another club's notes or maximum price.
- Also build a **single-agent club** that does all three jobs in one prompt. Multi-agent has to beat it to justify its cost.

## MCP server

Tools, built with FastMCP:

| Tool | Returns |
|---|---|
| `search_players(position, sort_by, limit)` | Players in the pool |
| `get_player_stats(player_id)` | Per-90 stats and percentiles by position |
| `get_auction_state()` | Current player, bid, public budgets and squads |
| `get_my_club()` | Own budget, squad gaps and maximum legal bid |
| `place_bid(amount)` | Accepted, or a clear rejection reason |
| `pass_bid()` | Confirmation |

- Work out the club from the authenticated session, never from a tool argument. Otherwise one club could bid as another.
- Keep auction state in the database, not in server memory, because serverless instances do not reliably share memory.
- Make `place_bid` safe to retry: the same request must not bid twice.
- No tool may expose the fair price used for grading.

## Data

- Source: StatsBomb open data, through `statsbombpy`. Start with the men's 2022 World Cup.
- Check the licence and attribution terms before publishing anything, and credit StatsBomb in the README.
- Cache raw data locally. Do not commit it.
- Convert events to per-90 stats by position. Require a minimum number of minutes, starting at 180.
- One tournament is a small sample. State this limitation in the README.

### Fair price **[ME]**

The data has no auction prices, so we define our own:

1. Score each player with a documented, position-specific formula.
2. Subtract the score of a replacement-level player in that position.
3. Share out the money available across all clubs in proportion to what is left, with a $1M minimum.

This is a reference price, not the truth. Test how much results change when the formula changes.

## Evals

### Metrics

| Area | Measure |
|---|---|
| Rules | Illegal bid rate, malformed output rate, completed squad rate |
| Tool use | Right tool, right arguments, unnecessary calls |
| Grounding | Share of quoted stats that match the database |
| Value | Total fair price of the squad, and average overpayment |
| Strategy fit | Squad's style score compared with random legal squads |
| Discipline | How often Bidder goes over Valuer's maximum price |
| Bidding skill | Squad value compared with bots in the same auctions |
| Cost | Tokens, dollars and seconds per auction |

Use code to grade everything above. Use an LLM judge only for reasoning quality, and only after checking it against at least 50 examples I have labelled by hand. **[ME]**

### Baseline bots

- Random legal bidder
- Fair-price bot: bids up to the reference price. It can see the grading price, so treat it as a strong reference rather than a fair opponent.
- Aggressive bot: bids up to 130% of the reference price
- Stats bot: uses only the same public stats as the agents

### Experiment rules

- Compare systems on the same seeds and rotate their seats.
- Report the number of auctions and confidence intervals, not just averages.
- Keep a set of test seeds that is never used while tuning prompts.
- Save the model name, prompt version, config, seed and git commit with every run.
- **Run each main test with real names and with anonymised names.** Models already know famous players, so this shows whether they use the stats or their memory.

### Questions to answer

1. Do three agents beat one agent, and is the extra cost worth it?
2. Do agents overpay for famous names?
3. Do agents stick to their maximum price during a bidding war?
4. Do the squads match the assigned strategy?

## Stack

| Job | Choice |
|---|---|
| Language | Python, `uv`, Pydantic, pytest, ruff |
| Agents | LangGraph |
| Tools | FastMCP |
| Database | SQLite locally, Postgres (Neon) when deployed |
| Tracing and evals | LangSmith |
| Telemetry | OpenTelemetry |
| Hosting | Vercel for the MCP server and web page |
| Long auctions | A worker on Render or Railway if they exceed Vercel's limits |
| CI | GitHub Actions |

Check the current official docs before using any of these APIs. Keep the model provider behind one small interface so models can be swapped.

## Suggested layout

```
src/arena/
  engine/      auction rules, no LLM code
  data/        loading, stats, fair price
  mcp_server/  tools
  agents/      scout, valuer, bidder, single-agent club
  bots/        baselines
  evals/       metrics, runner, reports
configs/       strategies and experiments
tests/
web/           replay page
```

## Milestones

**0. Engine.** Auction rules and random bots.
Done when: two bots finish an auction, the same seed gives the same result, and tests cover budget, squad and tie-break edge cases.

**1. Data.** Player stats and fair price.
Done when: I can look at the top 10 players per position and the ranking makes football sense to me.

**2. Raw tool calling. [ME]** One agent, one loop, no framework.
Done when: I can explain each message between the model and my code, and the agent finishes an auction against a bot.

**3. MCP.** Move the tools into the server.
Done when: the agent works through MCP, the tools work in MCP Inspector, and a club cannot act as another club.

**4. First evals.** Code-graded metrics and all baseline bots.
Done when: one command runs a set of seeds and writes a report comparing the single agent with the bots.

**5. Tracing.** LangSmith and OpenTelemetry.
Done when: I can open one bad bid and see the prompt, tool calls, cost and time behind it.

**6. Multi-agent.** Scout, Valuer and Bidder in LangGraph.
Done when: there is a same-seed comparison with the single agent, whichever one wins.

**7. Deploy.** MCP server, database and a replay page.
Done when: a public link replays a saved auction, and starting a new auction needs authentication.

**8. CI and write-up.** Unit tests and a small eval on each PR, with the full eval run by hand.
Done when: a deliberately worse prompt fails the check, and the README answers the four questions with real numbers.

**Optional: league simulator.** For the demo only. Never use league position as a main metric, because it depends on how realistic the simulator is.

## Cost and safety

- Set a maximum spend, number of calls and time per auction. Stop cleanly when one is reached.
- Print an estimated cost before any eval run and ask me before a large one.
- Unit tests use a fake model and never call a paid API.
- Trace development runs in full, but only a sample of bulk eval runs, to stay within the free tier.
- Keep secrets in environment variables. Commit only `.env.example`.

## Start here

Read this file, then:

1. Tell me about anything unclear or contradictory in the rules.
2. Explain the design of the auction engine in simple words.
3. Propose the files and tests for Milestone 0.

Do not write code until I approve that plan.
