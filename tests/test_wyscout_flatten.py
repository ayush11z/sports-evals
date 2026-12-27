"""Flattening Wyscout JSON. Uses hand-made records, runs offline."""

from desk.data.wyscout import fix_text, flatten_event, flatten_match, flatten_player, to_int


def test_fix_text_decodes_double_escaped_names():
    assert fix_text("I. Konat\\u00e9") == "I. Konaté"
    assert fix_text("Sig\\u00fe\\u00f3rsson") == "Sigþórsson"
    assert fix_text("Messi") == "Messi"
    assert fix_text(None) is None


def test_to_int_treats_text_null_as_missing():
    assert to_int("null") is None
    assert to_int(0) is None
    assert to_int("185") == 185


def test_player_names_and_null_team():
    p = {"wyId": 7, "shortName": "C. Traor\\u00e9", "firstName": "Charles",
         "lastName": "Traor\\u00e9", "currentTeamId": "null"}  # fmt: skip
    row = flatten_player(p)
    assert row["last_name"] == "Traoré"
    assert row["current_team_id"] is None


def test_event_tags_become_names():
    e = {"id": 1, "matchId": 2, "eventName": "Pass", "subEventName": "Simple pass",
         "teamId": 3, "playerId": 4, "matchPeriod": "1H", "eventSec": 2.5,
         "positions": [{"x": 37, "y": 61}, {"x": 50, "y": 50}], "tags": [{"id": 1801}]}  # fmt: skip
    row = flatten_event(e, {1801: "accurate"})
    assert row["tags"] == ["accurate"]
    assert (row["x"], row["end_x"]) == (37, 50)


def test_match_with_text_null_substitutions():
    team = {"teamId": 1, "side": "home", "score": 2, "coachId": 0,
            "formation": {"lineup": [{"playerId": 10}], "bench": [{"playerId": 11}],
                          "substitutions": "null"}}  # fmt: skip
    away = team | {"teamId": 2, "side": "away", "score": 0,
                   "formation": {"lineup": [], "bench": [], "substitutions": [
                       {"playerIn": 21, "playerOut": 20, "minute": 60}]}}  # fmt: skip
    m = {"wyId": 5, "competitionId": 1, "seasonId": 1, "dateutc": "2018-01-01",
         "label": "A - B, 2 - 0", "teamsData": {"1": team, "2": away}}  # fmt: skip
    match, lineups, subs = flatten_match(m, "Spain")
    assert match["home_coach_id"] is None  # coachId 0 means unknown
    assert [r["started"] for r in lineups] == [True, False]
    assert subs == [{"match_id": 5, "team_id": 2, "player_in": 21, "player_out": 20, "minute": 60}]
