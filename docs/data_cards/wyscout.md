# Data card: Wyscout public dataset

| | |
|---|---|
| Source | https://figshare.com/collections/Soccer_match_event_dataset/4415000 (v5) |
| Downloaded | 2026-12-27 |
| Licence | **CC BY 4.0 according to the Scientific Data paper.** The figshare API shows no licence for the collection or its files |
| Cite | Pappalardo, L., Cintia, P., Rossi, A. et al. "A public data set of spatio-temporal match events in soccer competitions." *Scientific Data* 6, 236 (2019) |
| Loader | `src/desk/data/wyscout.py` |
| Views | `wy_competitions`, `wy_teams`, `wy_players`, `wy_coaches`, `wy_matches`, `wy_lineups`, `wy_substitutions`, `wy_events` |

## What it covers

| Competition | Matches |
|---|---|
| England 2017/18 | 380 |
| France 2017/18 | 380 |
| Germany 2017/18 | 306 |
| Italy 2017/18 | 380 |
| Spain 2017/18 | 380 |
| World Cup 2018 | 64 |
| Euro 2016 | 51 |

**Every team, every match**: this is the main event data source for comparing players across teams in one season.

## Differences from StatsBomb

- **Coordinates are percentages (0–100)**, not 120 × 80. Each team attacks towards x = 100. A few values are slightly out of range (x from -1, y up to 101).
- **Outcomes are tags** ("accurate", "key pass", "assist"…), stored in `wy_events.tags` as a list of names.
- **No xG, no pressure events, no carries.**
- Lineups list starters and bench, and substitutions give the minute, so minutes played can be computed from them.

## Known gaps and traps

- **Names were double-escaped** in the raw JSON ("Konat\u00e9"). The loader decodes them. Test: `tests/test_wyscout_flatten.py`.
- Missing numbers are sometimes written as the text `"null"` or as `0` (team, coach, height); the loader stores them as null. 6 teams' substitutions are the text `"null"`.
- `wy_players.current_team_id` is the player's club **when the data was collected (2019)**, not in 2017/18.
- 226,038 events have no player (stoppages and similar).
- One season only, so it can't show a player's development over time.

Row counts: see `manifest.json`.
