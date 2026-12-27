# Data card: Transfermarkt (transfermarkt-datasets)

| | |
|---|---|
| Source | https://github.com/dcaribou/transfermarkt-datasets (zip from the project's R2 bucket) |
| Downloaded | 2026-12-27 |
| Snapshot | Frozen by the maintainer on **2026-07-06** (updates paused). Appearances end 2026-06-28, valuations 2026-06-12 |
| Licence | Repo is labelled CC0, but Transfermarkt claims copyright over the underlying data. **Local use only; never commit or republish raw rows** |
| Loader | `src/desk/data/transfermarkt.py` |
| Views | `tm_appearances`, `tm_club_games`, `tm_clubs`, `tm_competitions`, `tm_countries`, `tm_game_events`, `tm_game_lineups`, `tm_games`, `tm_national_teams`, `tm_player_valuations`, `tm_players`, `tm_transfers` |

## What it covers

- 65 competitions: domestic leagues, cups, European competitions and national-team tournaments.
- **Appearances** (one row per player per game: minutes, goals, assists, cards) from **2012-07-03**. The big-five leagues start in August 2012.
- La Liga: 380 games in every season from 2012/13 to 2025/26.
- **Games** include each club's manager name and formation.
- **Transfers** from 1993, with fees. FC Barcelona (`club_id` 131) has 68 transfers with a fee in 2014–2021.
- **Filter clubs by `club_id`, never by name:** searching "Barcelona" also matches RCD Espanyol Barcelona (`club_id` 714).

## Known gaps and traps

- **Future-dated rows:** 520 transfers are dated after the snapshot, up to 2030-06-30. Filter by date.
- **"Current" fields leak the future** in a backtest: `players.current_club_*`, `players.market_value_in_eur`, `players.highest_market_value_in_eur`, `players.contract_expiration_date`, `players.last_season`, `appearances.player_current_club_id`. Rebuild these as of the window date (Milestone 6).
- Only 17,554 of 175,165 transfers have a fee above 0. The rest are free transfers, loans or unknown, so a missing fee is not the same as a free transfer.
- 49 players have no birth date.
- No injuries, wages or event-level stats.
- Club and player names are in Transfermarkt's own spelling, and its IDs aren't shared with other sources (Milestone 2).

Row counts: see `manifest.json`.
