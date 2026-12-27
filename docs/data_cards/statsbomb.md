# Data card: StatsBomb Open Data

| | |
|---|---|
| Source | https://github.com/statsbomb/open-data (raw JSON) |
| Downloaded | 2026-12-27 |
| Licence | Free for non-commercial use under StatsBomb's user agreement. **Credit StatsBomb** (with logo where possible) in anything published |
| Loader | `src/desk/data/statsbomb.py` |
| Views | `sb_matches`, `sb_lineups`, `sb_events` |

## What we loaded

| Set | Matches | Why |
|---|---|---|
| Barça La Liga, 2004/05–2020/21 | 486 | Manager style profiles |
| La Liga 2015/16, every match | 380 (38 overlap with the above) | Comparing Barça with the rest of the league |
| **Total** | **866** | |

Not loaded yet: the Premier League, Serie A and Ligue 1 2015/16 (about 1,100 matches, about 4 GB). Load them with `uv run python -m desk.data.build --other-leagues`.

## Tables

- **sb_matches:** teams, score, date, competition and season, home and away managers, stadium, referee.
- **sb_lineups:** one row per player per **position spell** (a player who moves from left back to left wing has two rows), with from/to times. Minutes played are computed from these in Milestone 3. Unused substitutes appear with no position.
- **sb_events:** a **fixed schema** for every event type: who, what, where (`x`, `y`, `end_x`, `end_y` on a 120 × 80 pitch), `outcome`, `shot_xg` and pass fields. Everything type-specific is kept as JSON in `details`, so nothing is lost.

## Known gaps and traps

- **These are only the matches Messi played** ("Messi Data Biography"). Early seasons are thin: 7, 17, 26 and 27 matches from 2004/05 to 2007/08. Every season leans towards games Messi played.
- **A completed pass has no outcome** (`outcome IS NULL`). Failed passes say "Incomplete", "Out" and so on.
- Some matches have no manager name (NULL). For example, 3 of Barça's 17 matches in 2005/06.
- Each team's events are drawn as if it attacks left to right (towards x = 120).
- 360 data (where every player stood) is only available for 2020/21 and isn't loaded.
- Player names are full legal names ("Sergio Busquets i Burgos"), unlike other sources (Milestone 2).

## Sanity checks run

- Busquets in Real Madrid 0–4 Barcelona: 67 passes, 61 completed. Same as the raw JSON in Milestone 0.
- Barça managers by season match the real timeline, including Valverde to Setién in 2019/20.

Row counts: see `manifest.json`.
