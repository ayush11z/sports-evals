"""StatsBomb open data: download (cached), flatten to fixed-schema tables, save as Parquet.

Source: https://github.com/statsbomb/open-data
Licence: free for non-commercial use under StatsBomb's user agreement. Credit StatsBomb.

Three tables:
- sb_matches: one row per match (teams, score, managers, date)
- sb_lineups: one row per player per position spell in a match
- sb_events:  one row per event, same columns for every event type
"""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from desk.data.download import download
from desk.data.paths import PROCESSED_DIR, RAW_DIR

BASE_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
CACHE_DIR = RAW_DIR / "statsbomb"
OUT = PROCESSED_DIR / "statsbomb"

LA_LIGA = 11
BARCELONA = "Barcelona"
# Full 2015/16 seasons, by (competition_id, season_id). Only La Liga by default:
# the other three leagues are about 1,100 more matches (about 4 GB of JSON).
FULL_SEASONS_DEFAULT = [(11, 27)]
FULL_SEASONS_OTHER_LEAGUES = [(2, 27), (12, 27), (7, 27)]  # Premier League, Serie A, Ligue 1

# ---------- download ----------


def fetch_json(relative_path: str, cache_dir: Path = CACHE_DIR) -> list | dict:
    """Return the parsed JSON for one StatsBomb file, downloading it only if needed."""
    path = download(f"{BASE_URL}/{relative_path}", cache_dir / relative_path)
    return json.loads(path.read_text(encoding="utf-8"))


def load_competitions() -> list[dict]:
    return fetch_json("competitions.json")


def load_matches(competition_id: int, season_id: int) -> list[dict]:
    return fetch_json(f"matches/{competition_id}/{season_id}.json")


def load_events(match_id: int) -> list[dict]:
    """Every event in one match, in the order they happened."""
    return fetch_json(f"events/{match_id}.json")


def load_lineups(match_id: int) -> list[dict]:
    """The two teams' squads for one match, with each player's positions."""
    return fetch_json(f"lineups/{match_id}.json")


def barca_la_liga_seasons() -> list[tuple[int, int]]:
    """(competition_id, season_id) for every La Liga season from 2004/05 on."""
    return [
        (c["competition_id"], c["season_id"])
        for c in load_competitions()
        if c["competition_id"] == LA_LIGA and c["season_name"] >= "2004/2005"
    ]


# ---------- flatten: matches ----------


def _manager(team: dict) -> str | None:
    managers = team.get("managers") or []
    return managers[0]["name"] if managers else None


def flatten_match(m: dict) -> dict:
    home, away = m["home_team"], m["away_team"]
    return {
        "match_id": m["match_id"],
        "match_date": m["match_date"],
        "competition_id": m["competition"]["competition_id"],
        "competition": m["competition"]["competition_name"],
        "season_id": m["season"]["season_id"],
        "season": m["season"]["season_name"],
        "match_week": m.get("match_week"),
        "home_team": home["home_team_name"],
        "away_team": away["away_team_name"],
        "home_score": m["home_score"],
        "away_score": m["away_score"],
        "home_manager": _manager(home),
        "away_manager": _manager(away),
        "stadium": (m.get("stadium") or {}).get("name"),
        "referee": (m.get("referee") or {}).get("name"),
    }


# ---------- flatten: lineups ----------


def flatten_lineups(match_id: int, lineups: list[dict]) -> list[dict]:
    """One row per player per position spell. Minutes played get computed from these later."""
    rows = []
    for team in lineups:
        for p in team["lineup"]:
            for pos in p.get("positions") or [{}]:  # unused subs have no positions
                rows.append(
                    {
                        "match_id": match_id,
                        "team": team["team_name"],
                        "player_id": p["player_id"],
                        "player": p["player_name"],
                        "nickname": p.get("player_nickname"),
                        "jersey_number": p.get("jersey_number"),
                        "country": (p.get("country") or {}).get("name"),
                        "position": pos.get("position"),
                        "from_time": pos.get("from"),
                        "to_time": pos.get("to"),
                        "from_period": pos.get("from_period"),
                        "to_period": pos.get("to_period"),
                        "start_reason": pos.get("start_reason"),
                        "end_reason": pos.get("end_reason"),
                    }
                )
    return rows


# ---------- flatten: events ----------

# Fields every event can have. Anything else is type-specific and goes into "details".
COMMON_KEYS = {
    "id", "index", "period", "timestamp", "minute", "second", "type", "possession",
    "possession_team", "play_pattern", "team", "player", "position", "location",
    "duration", "related_events", "under_pressure", "counterpress", "off_camera", "out",
}  # fmt: skip

EVENT_SCHEMA = pa.schema(
    [
        ("match_id", pa.int64()),
        ("event_id", pa.string()),
        ("index", pa.int32()),
        ("period", pa.int8()),
        ("timestamp", pa.string()),
        ("minute", pa.int16()),
        ("second", pa.int8()),
        ("type", pa.string()),
        ("possession", pa.int32()),
        ("possession_team", pa.string()),
        ("play_pattern", pa.string()),
        ("team", pa.string()),
        ("player_id", pa.int64()),
        ("player", pa.string()),
        ("position", pa.string()),
        ("x", pa.float32()),
        ("y", pa.float32()),
        ("end_x", pa.float32()),
        ("end_y", pa.float32()),
        ("outcome", pa.string()),  # None for completed passes (StatsBomb leaves it out)
        ("under_pressure", pa.bool_()),
        ("counterpress", pa.bool_()),
        ("duration", pa.float32()),
        ("pass_recipient", pa.string()),
        ("pass_length", pa.float32()),
        ("pass_height", pa.string()),
        ("pass_type", pa.string()),
        ("body_part", pa.string()),
        ("shot_xg", pa.float32()),
        ("details", pa.string()),  # JSON of all type-specific fields, so nothing is lost
    ]
)


def _name(d: dict | None) -> str | None:
    return d.get("name") if d else None


def flatten_event(match_id: int, e: dict) -> dict:
    """Turn one raw event into a row with EVENT_SCHEMA's columns."""
    extra = {k: v for k, v in e.items() if k not in COMMON_KEYS}
    # The type-specific dict, e.g. e["pass"] for passes, e["shot"] for shots.
    specific = next((v for v in extra.values() if isinstance(v, dict) and _is_type_dict(v)), {})
    location = e.get("location") or [None, None]
    end = specific.get("end_location") or [None, None]
    pass_info = e.get("pass") or {}
    return {
        "match_id": match_id,
        "event_id": e["id"],
        "index": e["index"],
        "period": e["period"],
        "timestamp": e["timestamp"],
        "minute": e["minute"],
        "second": e["second"],
        "type": e["type"]["name"],
        "possession": e.get("possession"),
        "possession_team": _name(e.get("possession_team")),
        "play_pattern": _name(e.get("play_pattern")),
        "team": _name(e.get("team")),
        "player_id": (e.get("player") or {}).get("id"),
        "player": _name(e.get("player")),
        "position": _name(e.get("position")),
        "x": location[0],
        "y": location[1],
        "end_x": end[0],
        "end_y": end[1],
        "outcome": _name(specific.get("outcome")),
        "under_pressure": e.get("under_pressure", False),
        "counterpress": e.get("counterpress", False),
        "duration": e.get("duration"),
        "pass_recipient": _name(pass_info.get("recipient")),
        "pass_length": pass_info.get("length"),
        "pass_height": _name(pass_info.get("height")),
        "pass_type": _name(pass_info.get("type")),
        "body_part": _name(specific.get("body_part")),
        "shot_xg": (e.get("shot") or {}).get("statsbomb_xg"),
        "details": json.dumps(extra, ensure_ascii=False) if extra else None,
    }


def _is_type_dict(value: dict) -> bool:
    """A type-specific dict is any dict that isn't a plain {id, name} reference."""
    return set(value) - {"id", "name"} != set()


# ---------- build ----------


def match_list(full_seasons: list[tuple[int, int]]) -> list[dict]:
    """Barça's La Liga matches in every season, plus every match in the full seasons."""
    wanted: dict[int, dict] = {}
    for comp, season in barca_la_liga_seasons():
        for m in load_matches(comp, season):
            if BARCELONA in (m["home_team"]["home_team_name"], m["away_team"]["away_team_name"]):
                wanted[m["match_id"]] = m
    for comp, season in full_seasons:
        for m in load_matches(comp, season):
            wanted[m["match_id"]] = m
    return sorted(wanted.values(), key=lambda m: (m["match_date"], m["match_id"]))


def download_all(match_ids: list[int], workers: int = 8, log=print) -> None:
    """Fetch events and lineups for every match, a few at a time. Safe to re-run."""

    def one(mid: int) -> None:
        load_events(mid)
        load_lineups(mid)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, _ in enumerate(pool.map(one, match_ids), start=1):
            if i % 50 == 0 or i == len(match_ids):
                log(f"  downloaded {i}/{len(match_ids)} matches")


def build(full_seasons: list[tuple[int, int]] = FULL_SEASONS_DEFAULT, log=print) -> dict[str, int]:
    """Download what's missing, then write the three Parquet tables."""
    matches = match_list(full_seasons)
    ids = [m["match_id"] for m in matches]
    log(f"StatsBomb: {len(ids)} matches")
    download_all(ids, log=log)

    OUT.mkdir(parents=True, exist_ok=True)
    pq.write_table(
        pa.Table.from_pylist([flatten_match(m) for m in matches]), OUT / "matches.parquet"
    )

    lineup_rows = [row for mid in ids for row in flatten_lineups(mid, load_lineups(mid))]
    pq.write_table(pa.Table.from_pylist(lineup_rows), OUT / "lineups.parquet")

    # Events are big (millions of rows), so write them one match at a time.
    n_events = 0
    with pq.ParquetWriter(OUT / "events.parquet", EVENT_SCHEMA, compression="zstd") as writer:
        for mid in ids:
            rows = [flatten_event(mid, e) for e in load_events(mid)]
            writer.write_table(pa.Table.from_pylist(rows, schema=EVENT_SCHEMA))
            n_events += len(rows)

    return {"matches": len(matches), "lineups": len(lineup_rows), "events": n_events}
