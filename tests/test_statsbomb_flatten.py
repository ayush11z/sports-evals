"""Flattening StatsBomb JSON into fixed-schema rows. Uses hand-made events, runs offline."""

import json

import pyarrow as pa

from desk.data.statsbomb import EVENT_SCHEMA, flatten_event, flatten_lineups

BASE = {
    "id": "e1",
    "index": 5,
    "period": 1,
    "timestamp": "00:01:02.000",
    "minute": 1,
    "second": 2,
    "possession": 3,
    "possession_team": {"id": 217, "name": "Barcelona"},
    "play_pattern": {"id": 1, "name": "Regular Play"},
    "team": {"id": 217, "name": "Barcelona"},
    "player": {"id": 5203, "name": "Sergio Busquets i Burgos"},
    "position": {"id": 10, "name": "Center Defensive Midfield"},
    "location": [60.0, 40.0],
}


def test_completed_pass_has_no_outcome():
    e = BASE | {
        "type": {"id": 30, "name": "Pass"},
        "pass": {
            "recipient": {"id": 1, "name": "Xavi"},
            "length": 10.5,
            "end_location": [70.0, 40.0],
            "height": {"id": 1, "name": "Ground Pass"},
        },
    }
    row = flatten_event(266424, e)
    assert row["outcome"] is None
    assert (row["end_x"], row["end_y"]) == (70.0, 40.0)
    assert row["pass_recipient"] == "Xavi"
    assert json.loads(row["details"])["pass"]["length"] == 10.5  # nothing lost


def test_failed_pass_outcome():
    e = BASE | {
        "type": {"id": 30, "name": "Pass"},
        "pass": {"end_location": [90, 10], "outcome": {"id": 9, "name": "Incomplete"}},
    }
    assert flatten_event(1, e)["outcome"] == "Incomplete"


def test_shot_xg_and_3d_end_location():
    e = BASE | {
        "type": {"id": 16, "name": "Shot"},
        "shot": {
            "statsbomb_xg": 0.31,
            "end_location": [120.0, 38.0, 1.2],  # shots also have a height
            "outcome": {"id": 97, "name": "Goal"},
        },
    }
    row = flatten_event(1, e)
    assert row["shot_xg"] == 0.31
    assert row["outcome"] == "Goal"
    assert row["end_x"] == 120.0


def test_event_without_player_or_location():
    e = {k: v for k, v in BASE.items() if k not in ("player", "position", "location")}
    row = flatten_event(1, e | {"type": {"id": 18, "name": "Half Start"}})
    assert row["player"] is None and row["x"] is None and row["details"] is None


def test_rows_fit_the_schema():
    """Every flattened row must convert to the fixed Arrow schema without errors."""
    e = BASE | {"type": {"id": 43, "name": "Carry"}, "carry": {"end_location": [65.0, 41.0]}}
    table = pa.Table.from_pylist([flatten_event(1, e)], schema=EVENT_SCHEMA)
    assert table.num_rows == 1


def test_lineups_one_row_per_position_spell():
    lineups = [
        {
            "team_name": "Barcelona",
            "lineup": [
                {
                    "player_id": 1,
                    "player_name": "Player One",
                    "jersey_number": 3,
                    "positions": [
                        {"position": "Left Back", "from": "00:00", "to": "60:00"},
                        {"position": "Left Wing", "from": "60:00", "to": None},
                    ],
                },
                {"player_id": 2, "player_name": "Unused Sub", "positions": []},
            ],
        }
    ]
    rows = flatten_lineups(99, lineups)
    assert len(rows) == 3
    assert rows[2]["position"] is None  # unused sub still listed, with no position
    assert rows[0]["jersey_number"] == 3
