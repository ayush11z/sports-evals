"""Wyscout public dataset (Pappalardo et al. 2019): every match of 2017/18 in the five big
European leagues, plus World Cup 2018 and Euro 2016.

Source: https://figshare.com/collections/Soccer_match_event_dataset/4415000
Licence: CC BY 4.0 according to the Scientific Data paper (figshare's API lists none).
Cite: Pappalardo et al., "A public data set of spatio-temporal match events in soccer
competitions", Scientific Data 6, 236 (2019).

Things that differ from StatsBomb:
- Coordinates are percentages of the pitch (0-100), not 120 x 80 units. Each team's
  events are drawn as if it attacks towards x = 100.
- Outcomes are numeric tags (e.g. 1801 = accurate). tags2name.csv maps them to names.
- Names are double-escaped in the JSON ("Konat\\u00e9"), so we decode them on load.
- No xG and no pressure events.
"""

import csv
import json
import re
import zipfile

import pyarrow as pa
import pyarrow.parquet as pq

from desk.data.download import download
from desk.data.paths import PROCESSED_DIR, RAW_DIR

RAW = RAW_DIR / "wyscout"
OUT = PROCESSED_DIR / "wyscout"
FIGSHARE = "https://ndownloader.figshare.com/files/{}"
FILES = {  # file name -> figshare file id
    "competitions.json": 15073685,
    "teams.json": 15073697,
    "players.json": 15073721,
    "coaches.json": 15073868,
    "matches.zip": 14464622,
    "events.zip": 14464685,
    "eventid2name.csv": 21385245,
    "tags2name.csv": 21385239,
}
AREAS = ["England", "European_Championship", "France", "Germany", "Italy", "Spain", "World_Cup"]

_ESCAPED = re.compile(r"\\u([0-9a-fA-F]{4})")


def fix_text(value):
    """Turn literal '\\u00e9' sequences back into real characters ('é')."""
    if isinstance(value, str):
        return _ESCAPED.sub(lambda m: chr(int(m.group(1), 16)), value)
    return value


def to_int(value) -> int | None:
    """Wyscout sometimes writes missing numbers as the text "null" (or 0 for "none")."""
    if value in (None, "", "null", 0):
        return None
    return int(value)


def fetch() -> None:
    for name, file_id in FILES.items():
        download(FIGSHARE.format(file_id), RAW / name, timeout=900)


def _read_json(name: str) -> list:
    return json.loads((RAW / name).read_text(encoding="utf-8"))


# ---------- flatten ----------


def flatten_player(p: dict) -> dict:
    return {
        "player_id": p["wyId"],
        "short_name": fix_text(p["shortName"]),
        "first_name": fix_text(p["firstName"]),
        "last_name": fix_text(p["lastName"]),
        "birth_date": p.get("birthDate"),
        "birth_country": (p.get("birthArea") or {}).get("name"),
        "passport_country": (p.get("passportArea") or {}).get("name"),
        "role": (p.get("role") or {}).get("name"),  # Goalkeeper / Defender / Midfielder / Forward
        "foot": p.get("foot"),
        "height": to_int(p.get("height")),
        "current_team_id": to_int(
            p.get("currentTeamId")
        ),  # as of data collection (2019), not 2017/18
    }


def flatten_team(t: dict) -> dict:
    return {
        "team_id": t["wyId"],
        "name": fix_text(t["name"]),
        "official_name": fix_text(t.get("officialName")),
        "city": fix_text(t.get("city")),
        "country": (t.get("area") or {}).get("name"),
        "type": t.get("type"),  # club / national
    }


def flatten_coach(c: dict) -> dict:
    return {
        "coach_id": c["wyId"],
        "short_name": fix_text(c["shortName"]),
        "first_name": fix_text(c["firstName"]),
        "last_name": fix_text(c["lastName"]),
        "birth_date": c.get("birthDate"),
        "current_team_id": to_int(c.get("currentTeamId")),
    }


def flatten_match(m: dict, area: str) -> tuple[dict, list[dict], list[dict]]:
    """Returns (match row, lineup rows, substitution rows)."""
    sides = {t["side"]: t for t in m["teamsData"].values()}
    home, away = sides["home"], sides["away"]
    match = {
        "match_id": m["wyId"],
        "area": area,
        "competition_id": m["competitionId"],
        "season_id": m["seasonId"],
        "gameweek": m.get("gameweek"),
        "date_utc": m["dateutc"],
        "label": fix_text(m["label"]),
        "home_team_id": home["teamId"],
        "away_team_id": away["teamId"],
        "home_score": home["score"],
        "away_score": away["score"],
        "home_coach_id": to_int(home.get("coachId")),
        "away_coach_id": to_int(away.get("coachId")),
        "duration": m.get("duration"),  # Regular / ExtraTime / Penalties
    }
    lineups, subs = [], []
    for t in (home, away):
        formation = t.get("formation") or {}
        for started, group in ((True, "lineup"), (False, "bench")):
            for p in formation.get(group) or []:
                lineups.append(
                    {
                        "match_id": m["wyId"],
                        "team_id": t["teamId"],
                        "player_id": p["playerId"],
                        "started": started,
                    }
                )
        subs_raw = formation.get("substitutions")
        for s in subs_raw if isinstance(subs_raw, list) else []:  # 6 teams have the text "null"
            subs.append(
                {
                    "match_id": m["wyId"],
                    "team_id": t["teamId"],
                    "player_in": s["playerIn"],
                    "player_out": s["playerOut"],
                    "minute": s["minute"],
                }
            )
    return match, lineups, subs


EVENT_SCHEMA = pa.schema(
    [
        ("match_id", pa.int64()),
        ("event_id", pa.int64()),
        ("event_name", pa.string()),
        ("sub_event_name", pa.string()),
        ("team_id", pa.int64()),
        ("player_id", pa.int64()),
        ("period", pa.string()),  # 1H, 2H, E1, E2, P
        ("event_sec", pa.float64()),  # seconds since the start of the period
        ("x", pa.float32()),  # 0-100
        ("y", pa.float32()),
        ("end_x", pa.float32()),
        ("end_y", pa.float32()),
        ("tags", pa.list_(pa.string())),  # tag names, e.g. ["accurate", "key pass"]
    ]
)


def flatten_event(e: dict, tag_names: dict[int, str]) -> dict:
    pos = e.get("positions") or []
    start = pos[0] if pos else {}
    end = pos[1] if len(pos) > 1 else {}
    return {
        "match_id": e["matchId"],
        "event_id": e["id"],
        "event_name": e["eventName"],
        "sub_event_name": e.get("subEventName") or None,
        "team_id": e["teamId"],
        "player_id": e.get("playerId") or None,  # 0 means no player
        "period": e["matchPeriod"],
        "event_sec": e["eventSec"],
        "x": start.get("x"),
        "y": start.get("y"),
        "end_x": end.get("x"),
        "end_y": end.get("y"),
        "tags": [tag_names.get(t["id"], str(t["id"])) for t in e.get("tags") or []],
    }


def load_tag_names() -> dict[int, str]:
    with (RAW / "tags2name.csv").open(encoding="utf-8") as f:
        return {int(row["Tag"]): row["Description"] for row in csv.DictReader(f)}


# ---------- build ----------


def build(log=print) -> dict[str, int]:
    fetch()
    OUT.mkdir(parents=True, exist_ok=True)
    counts = {}

    def write(name: str, rows: list[dict]) -> None:
        pq.write_table(pa.Table.from_pylist(rows), OUT / f"{name}.parquet")
        counts[name] = len(rows)

    write("competitions", [
        {"competition_id": c["wyId"], "name": c["name"], "area": c["area"]["name"],
         "type": c["type"]} for c in _read_json("competitions.json")
    ])  # fmt: skip
    write("teams", [flatten_team(t) for t in _read_json("teams.json")])
    write("players", [flatten_player(p) for p in _read_json("players.json")])
    write("coaches", [flatten_coach(c) for c in _read_json("coaches.json")])

    matches, lineups, subs = [], [], []
    with zipfile.ZipFile(RAW / "matches.zip") as z:
        for area in AREAS:
            for m in json.loads(z.read(f"matches_{area}.json")):
                match, lu, sb = flatten_match(m, area)
                matches.append(match)
                lineups += lu
                subs += sb
    write("matches", matches)
    write("lineups", lineups)
    write("substitutions", subs)

    tag_names = load_tag_names()
    n = 0
    with (
        zipfile.ZipFile(RAW / "events.zip") as z,
        pq.ParquetWriter(OUT / "events.parquet", EVENT_SCHEMA, compression="zstd") as writer,
    ):
        for area in AREAS:
            events = json.loads(z.read(f"events_{area}.json"))
            rows = [flatten_event(e, tag_names) for e in events]
            writer.write_table(pa.Table.from_pylist(rows, schema=EVENT_SCHEMA))
            n += len(rows)
            log(f"  wyscout events {area}: {len(rows):,}")
    counts["events"] = n
    return counts
