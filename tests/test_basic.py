"""Tests for count_passes. They use tiny hand-made events, so they run offline."""

from desk.metrics.basic import count_passes

BUSQUETS = "Sergio Busquets i Burgos"


def make_pass(player: str, outcome: str | None = None) -> dict:
    """A minimal StatsBomb-style pass event. outcome=None means completed."""
    pass_info = {"end_location": [60, 40]}
    if outcome is not None:
        pass_info["outcome"] = {"name": outcome}
    return {"type": {"name": "Pass"}, "player": {"name": player}, "pass": pass_info}


EVENTS = [
    {"type": {"name": "Half Start"}},  # no "player" key at all
    make_pass(BUSQUETS),  # completed
    make_pass(BUSQUETS),  # completed
    make_pass(BUSQUETS, outcome="Incomplete"),
    make_pass(BUSQUETS, outcome="Out"),
    make_pass("Andrés Iniesta Luján"),  # someone else
    {"type": {"name": "Carry"}, "player": {"name": BUSQUETS}},  # not a pass
]


def test_counts_all_passes_by_player():
    assert count_passes(EVENTS, BUSQUETS) == 4


def test_counts_only_completed_passes():
    assert count_passes(EVENTS, BUSQUETS, completed_only=True) == 2


def test_other_player_is_counted_separately():
    assert count_passes(EVENTS, "Andrés Iniesta Luján") == 1


def test_unknown_player_has_zero_passes():
    assert count_passes(EVENTS, "Nobody") == 0


def test_empty_events():
    assert count_passes([], BUSQUETS) == 0
