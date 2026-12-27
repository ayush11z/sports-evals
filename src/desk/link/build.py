"""Entity resolution: link StatsBomb and Wyscout clubs, matches and players to Transfermarkt.

Transfermarkt IDs are the hub: every linked player gets their Transfermarkt player_id.

The key idea is BLOCKING: shrink the set of possible matches before comparing anything.
  1. Clubs:   games on the same date (+-1 day) with the same score vote on which club is which.
  2. Matches: same date + the linked home and away clubs.
  3. Players: only players in the SAME linked match and club can be the same person.
     StatsBomb: same shirt number.  Wyscout (no shirt numbers): same birth date.
     Names are only a check. Votes are summed over every shared match.

    uv run python -m desk.link.build

Outputs (data/processed/links/, gitignored because they hold Transfermarkt IDs and names):
  clubs.parquet, matches.parquet, players.parquet, review_players.csv
"""

import duckdb
import pandas as pd

from desk.data import db
from desk.data.build import write_manifest
from desk.link.names import best_similarity

OUT = db.PROCESSED_DIR / "links"
WY_LEAGUES = {"Spain": "ES1", "England": "GB1", "Italy": "IT1", "Germany": "L1", "France": "FR1"}

# Decision thresholds (see docs/data_cards/entity_resolution.md)
MIN_CLUB_VOTES = 3
MIN_CLUB_SHARE = 0.8
MIN_PLAYER_SHARE = 0.6  # the winning candidate must appear in >= 60% of shared matches
MIN_NAME_SCORE = 0.5  # ...and its name must look at least somewhat similar
STRONG_SHARE = 0.9  # or: wins >= 90% of shared matches (3+ votes), whatever the names say
STRONG_VOTES = 3
WY_NAME_FALLBACK = 0.75  # Wyscout: if birth dates disagree, accept a strong name match instead


def source_matches_sql() -> str:
    """Both sources' league matches in one shape. Wyscout dates are UTC, hence the +-1 day."""
    wy_case = " ".join(f"WHEN '{a}' THEN '{c}'" for a, c in WY_LEAGUES.items())
    areas = ", ".join(f"'{a}'" for a in WY_LEAGUES)
    return f"""
        SELECT 'statsbomb' AS source, match_id, CAST(match_date AS DATE) AS date,
               home_team AS home, away_team AS away, home_score, away_score, 'ES1' AS comp
        FROM sb_matches WHERE competition_id = 11
        UNION ALL
        SELECT 'wyscout', match_id, CAST(CAST(date_utc AS TIMESTAMP) AS DATE),
               CAST(home_team_id AS VARCHAR), CAST(away_team_id AS VARCHAR),
               home_score, away_score, CASE area {wy_case} END
        FROM wy_matches WHERE area IN ({areas})
    """


def link_clubs(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Vote over games whose date and score agree and are unambiguous on both sides."""
    con.execute(f"CREATE OR REPLACE TEMP VIEW src_matches AS {source_matches_sql()}")
    con.execute("""
        CREATE OR REPLACE TEMP VIEW candidates AS
        SELECT s.source, s.match_id, s.home, s.away, g.game_id, g.home_club_id, g.away_club_id
        FROM src_matches s JOIN tm_games g
          ON g.competition_id = s.comp
         AND g.home_club_goals = s.home_score AND g.away_club_goals = s.away_score
         AND abs(date_diff('day', s.date, g.date)) <= 1
    """)
    return con.sql(f"""
        WITH unique_pairs AS (
            SELECT * FROM candidates
            QUALIFY count(*) OVER (PARTITION BY source, match_id) = 1
                AND count(*) OVER (PARTITION BY source, game_id) = 1
        ),
        votes AS (
            SELECT source, home AS team, home_club_id AS club_id FROM unique_pairs
            UNION ALL SELECT source, away, away_club_id FROM unique_pairs
        ),
        counted AS (
            SELECT source, team, club_id, count(*) AS votes
            FROM votes GROUP BY source, team, club_id
        ),
        tally AS (
            SELECT *, votes / sum(votes) OVER (PARTITION BY source, team) AS share FROM counted
        )
        SELECT t.source, t.team AS source_team, t.club_id AS tm_club_id, c.name AS tm_club_name,
               t.votes, round(t.share, 3) AS share
        FROM tally t LEFT JOIN tm_clubs c USING (club_id)
        WHERE t.votes >= {MIN_CLUB_VOTES} AND t.share >= {MIN_CLUB_SHARE}
        QUALIFY row_number() OVER (PARTITION BY t.source, t.team ORDER BY t.votes DESC) = 1
    """).df()


def link_matches(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.sql("""
        SELECT s.source, s.match_id AS source_match_id, g.game_id AS tm_game_id
        FROM src_matches s
        JOIN clubs h ON h.source = s.source AND h.source_team = s.home
        JOIN clubs a ON a.source = s.source AND a.source_team = s.away
        JOIN tm_games g ON g.home_club_id = h.tm_club_id AND g.away_club_id = a.tm_club_id
         AND abs(date_diff('day', s.date, g.date)) <= 1
    """).df()


def statsbomb_votes(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """One row per (StatsBomb player, Transfermarkt player, match) with the same shirt number."""
    return con.sql("""
        WITH sb AS (
            SELECT match_id, team, player_id, any_value(player) AS player,
                   any_value(nickname) AS nickname, any_value(jersey_number) AS number,
                   bool_or(start_reason = 'Starting XI') AS started
            FROM sb_lineups GROUP BY match_id, team, player_id
        )
        SELECT sb.player_id AS source_player_id, sb.player, sb.nickname,
               l.player_id AS tm_player_id, l.player_name AS tm_name,
               sb.match_id, sb.started = (l.type = 'starting_lineup') AS started_agrees
        FROM sb
        JOIN matches m ON m.source = 'statsbomb' AND m.source_match_id = sb.match_id
        JOIN clubs c ON c.source = 'statsbomb' AND c.source_team = sb.team
        JOIN tm_game_lineups l ON l.game_id = m.tm_game_id AND l.club_id = c.tm_club_id
         AND TRY_CAST(l.number AS INTEGER) = sb.number
    """).df()


def wyscout_votes(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """One row per (Wyscout player, Transfermarkt player, match) in the same match and club
    that has the same birth date, or (birth dates often disagree between sources) a
    strongly similar name."""
    pairs = con.sql("""
        SELECT wl.player_id AS source_player_id,
               p.first_name || ' ' || p.last_name AS player, p.short_name AS nickname,
               l.player_id AS tm_player_id, l.player_name AS tm_name,
               wl.match_id, wl.started = (l.type = 'starting_lineup') AS started_agrees,
               CAST(p.birth_date AS DATE) = CAST(tp.date_of_birth AS DATE) AS dob_agrees
        FROM wy_lineups wl
        JOIN wy_players p USING (player_id)
        JOIN matches m ON m.source = 'wyscout' AND m.source_match_id = wl.match_id
        JOIN clubs c ON c.source = 'wyscout' AND c.source_team = CAST(wl.team_id AS VARCHAR)
        JOIN tm_game_lineups l ON l.game_id = m.tm_game_id AND l.club_id = c.tm_club_id
        JOIN tm_players tp ON tp.player_id = l.player_id
    """).df()
    dob = pairs[pairs.dob_agrees.fillna(False).astype(bool)]
    # Name fallback only for Wyscout players with no birth-date candidate at all.
    rest = pairs[~pairs.source_player_id.isin(dob.source_player_id)]
    names = rest[["player", "nickname", "tm_name"]].drop_duplicates()
    names["name_score"] = [
        best_similarity([p, n], t)
        for p, n, t in zip(names.player, names.nickname, names.tm_name, strict=True)
    ]
    rest = rest.merge(names, on=["player", "nickname", "tm_name"])
    return pd.concat([dob, rest[rest.name_score >= WY_NAME_FALLBACK].drop(columns="name_score")])


def appearances_in_linked_matches(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """How many linked matches each source player was in: the denominator for vote share.
    Only matches where Transfermarkt has lineups count (it has none for 2012/13), otherwise
    players from that season could never reach the vote share they deserve."""
    return con.sql("""
        SELECT 'statsbomb' AS source, player_id AS source_player_id,
               any_value(coalesce(nickname, player)) AS source_name,
               count(DISTINCT match_id) AS shared_matches
        FROM sb_lineups JOIN matches m ON m.source = 'statsbomb' AND m.source_match_id = match_id
        WHERE m.tm_game_id IN (SELECT game_id FROM tm_game_lineups)
        GROUP BY player_id
        UNION ALL
        SELECT 'wyscout', wl.player_id, any_value(p.short_name), count(DISTINCT wl.match_id)
        FROM wy_lineups wl JOIN wy_players p USING (player_id)
        JOIN matches m ON m.source = 'wyscout' AND m.source_match_id = wl.match_id
        WHERE m.tm_game_id IN (SELECT game_id FROM tm_game_lineups)
        GROUP BY wl.player_id
    """).df()


def decide(votes: pd.DataFrame, source: str, appearances: pd.DataFrame) -> pd.DataFrame:
    """Pick each source player's best Transfermarkt candidate and decide linked vs review."""
    pairs = (
        votes.groupby(["source_player_id", "tm_player_id"])
        .agg(
            player=("player", "first"),
            nickname=("nickname", "first"),
            tm_name=("tm_name", "first"),
            votes=("match_id", "nunique"),
            started_agreement=("started_agrees", "mean"),
        )
        .reset_index()
    )
    pairs["name_score"] = [
        round(best_similarity([p, n], t), 3)
        for p, n, t in zip(pairs.player, pairs.nickname, pairs.tm_name, strict=True)
    ]
    pairs = pairs.sort_values(["source_player_id", "votes", "name_score"], ascending=False)
    best = pairs.groupby("source_player_id").head(1)

    apps = appearances[appearances.source == source]
    out = apps.merge(best, on="source_player_id", how="left")
    out["source"] = source
    out["vote_share"] = (out.votes / out.shared_matches).round(3)
    ok = ((out.vote_share >= MIN_PLAYER_SHARE) & (out.name_score >= MIN_NAME_SCORE)) | (
        (out.vote_share >= STRONG_SHARE) & (out.votes >= STRONG_VOTES)
    )
    out["status"] = "review"
    out.loc[ok, "status"] = "linked"
    out.loc[out.tm_player_id.isna(), "status"] = "no_candidate"

    # One-to-one: a Transfermarkt player may be linked to only one source player. If two
    # claim the same person, the one with at least twice the votes keeps it; else both go
    # to review.
    for _, group in out[out.status == "linked"].groupby("tm_player_id"):
        if len(group) < 2:
            continue
        ranked = group.sort_values("votes", ascending=False)
        top, runner_up = ranked.votes.iloc[0], ranked.votes.iloc[1]
        losers = ranked.index[1:] if top >= 2 * runner_up else ranked.index
        out.loc[losers, "status"] = "review"
    cols = ["source", "source_player_id", "source_name", "tm_player_id", "tm_name",
            "shared_matches", "votes", "vote_share", "name_score", "started_agreement",
            "status"]  # fmt: skip
    return out[cols]


def build() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    con = db.connect()
    clubs = link_clubs(con)
    con.register("clubs", clubs)
    matches = link_matches(con)
    con.register("matches", matches)
    apps = appearances_in_linked_matches(con)
    players = pd.concat(
        [
            decide(statsbomb_votes(con), "statsbomb", apps),
            decide(wyscout_votes(con), "wyscout", apps),
        ]
    )
    clubs.to_parquet(OUT / "clubs.parquet")
    matches.to_parquet(OUT / "matches.parquet")
    players.to_parquet(OUT / "players.parquet")
    review = players[players.status != "linked"].sort_values("shared_matches", ascending=False)
    review.to_csv(OUT / "review_players.csv", index=False)
    con.close()

    db.create_views()
    write_manifest()
    return report(clubs, matches, players)


def report(clubs: pd.DataFrame, matches: pd.DataFrame, players: pd.DataFrame) -> dict:
    with db.connect() as con:
        src = con.sql(source_matches_sql()).df()
    out = {}
    for source in ("statsbomb", "wyscout"):
        p = players[players.source == source]
        linked = p[p.status == "linked"]
        out[source] = {
            "clubs_linked": int((clubs.source == source).sum()),
            "clubs_total": int(pd.concat([src[src.source == source].home]).nunique()),
            "matches_linked": int((matches.source == source).sum()),
            "matches_total": int((src.source == source).sum()),
            "players_in_linked_matches": len(p),
            "players_linked": len(linked),
            "players_review": int((p.status == "review").sum()),
            "players_no_candidate": int((p.status == "no_candidate").sum()),
            "linked_appearance_share": round(
                linked.shared_matches.sum() / p.shared_matches.sum(), 4
            ),
            "median_started_agreement": round(float(linked.started_agreement.median()), 3),
        }
    return out


if __name__ == "__main__":
    import json

    print(json.dumps(build(), indent=2))
