# Data card: entity resolution (linking sources)

| | |
|---|---|
| Code | `src/desk/link/build.py`, `src/desk/link/names.py` |
| Run | `uv run python -m desk.link.build` (about 1 second) |
| Views | `link_clubs`, `link_matches`, `link_players` |
| Hub | **Transfermarkt IDs.** Every linked club, match and player gets its Transfermarkt ID |
| Outputs | `data/processed/links/` (gitignored: holds Transfermarkt IDs and names), including `review_players.csv` |

## Method: blocking, then voting

Comparing every player's name with all 50,000 Transfermarkt players would be slow and error-prone. Instead, the candidate set is shrunk (**blocking**) before anything is compared:

1. **Clubs:** games in the same league on the same date (±1 day) with the same score are paired. Pairs that are unambiguous on both sides **vote** on which club name is which. A club is linked with ≥3 votes and ≥80% agreement. Names are never used, because "Barcelona" also matches "RCD Espanyol Barcelona".
2. **Matches:** same date (±1 day; Wyscout dates are UTC) plus the linked home and away clubs.
3. **Players**, only inside the same linked match and club:
   - StatsBomb: **same shirt number**.
   - Wyscout (no shirt numbers): **same birth date**. If birth dates disagree, a strong name match (≥0.75) inside the same match and club is used instead.
4. **Votes are summed over every shared match.** A player is linked if their best candidate wins
   - in ≥60% of shared matches **and** the names look similar (≥0.5), **or**
   - in ≥90% of shared matches with ≥3 votes, whatever the names say ("Zanka" = Mathias Jørgensen, "Chicharito" = Javier Hernández).
5. **One-to-one:** if two source players claim the same Transfermarkt player, the one with at least twice the votes keeps it. Otherwise both go to review.

## Results (2026-12-27)

| | StatsBomb | Wyscout |
|---|---|---|
| Clubs linked | 28 of 41 | 98 of 98 |
| Matches linked | 645 of 866 | 1,826 of 1,826 (league matches) |
| Players linked | 1,474 of 1,485 | 2,977 of 2,996 |
| In review | 4 | 10 |
| No candidate | 7 | 9 |
| **Appearances covered** | **99.94%** | **99.95%** |
| Median starter agreement of linked pairs | 1.0 | 1.0 |

**Done-when check:** all **68 of 68** players who played for Barça in StatsBomb's 2014/15–2020/21 data are linked.

**How we know the links are right:**
- **Starter flag agreement** (whether both sources say the player started) wasn't used to make links, so it's an independent check. The median is 1.0.
- No Transfermarkt player is linked twice.
- Every linked pair with a weak name score (below 0.5) was checked by hand. All 5 are correct.

## Known limits

- **StatsBomb before 2012/13 is unlinked by design.** Transfermarkt has no games before then, so those seasons are only used for style profiles. Their players still get linked if they also appear in later seasons.
- Transfermarkt has 2012/13 games but **no 2012/13 lineups**, so those matches don't count towards vote shares.
- StatsBomb's 13 unlinked clubs only appear in seasons before 2012/13.
- **Birth dates disagree between Wyscout and Transfermarkt** for some players (e.g. Gosens: 1994-06-05 vs 1994-07-05). Neither source is fully reliable.
- What's left in review and no-candidate is youth and one-off players (1–3 matches each).
- World Cup and Euro matches (national teams) aren't linked yet.

## Bugs found while building

1. **Denominator bug:** matches without Transfermarkt lineups counted as "shared". That pushed stars like Cesc Fàbregas into review (about 50% vote share). Fixed by counting only matches that have lineups.
2. **Duplicate rule too strict:** one stray vote from "J. Williams" demoted "D. Williams" (25 of 25 matches). Fixed with the 2× rule.
3. **Missing values:** pandas uses `NaN` (a float) for missing text, which crashed the name comparison.
