"""The linker's decision rules, on small made-up vote tables. Runs offline."""

import pandas as pd

from desk.link.build import decide


def votes(rows: list[tuple]) -> pd.DataFrame:
    """rows: (source_player_id, player, tm_player_id, tm_name, match_id)."""
    return pd.DataFrame(
        [
            {"source_player_id": s, "player": p, "nickname": None, "tm_player_id": t,
             "tm_name": n, "match_id": m, "started_agrees": True}
            for s, p, t, n, m in rows
        ]
    )  # fmt: skip


def apps(counts: dict[int, int]) -> pd.DataFrame:
    return pd.DataFrame(
        [{"source": "statsbomb", "source_player_id": s, "source_name": f"p{s}",
          "shared_matches": n} for s, n in counts.items()]
    )  # fmt: skip


def status_of(result: pd.DataFrame, source_player_id: int) -> str:
    return result.set_index("source_player_id").loc[source_player_id, "status"]


def test_consistent_votes_and_similar_name_are_linked():
    v = votes([(1, "Jordi Alba Ramos", 10, "Jordi Alba", m) for m in range(5)])
    assert status_of(decide(v, "statsbomb", apps({1: 5})), 1) == "linked"


def test_low_vote_share_goes_to_review():
    v = votes([(1, "Jordi Alba Ramos", 10, "Jordi Alba", 0)])  # 1 vote out of 5 matches
    assert status_of(decide(v, "statsbomb", apps({1: 5})), 1) == "review"


def test_strong_structure_links_even_with_different_names():
    v = votes([(1, "Mathias Jørgensen", 10, "Zanka", m) for m in range(10)])
    assert status_of(decide(v, "statsbomb", apps({1: 10})), 1) == "linked"


def test_player_with_no_votes_has_no_candidate():
    v = votes([(1, "Jordi Alba", 10, "Jordi Alba", 0)])
    assert status_of(decide(v, "statsbomb", apps({1: 1, 2: 4})), 2) == "no_candidate"


def test_duplicate_claim_keeps_the_clear_winner():
    v = votes(
        [(1, "D. Williams", 10, "Danny Williams", m) for m in range(25)]
        + [(2, "J. Williams", 10, "Danny Williams", 99)]
    )
    result = decide(v, "statsbomb", apps({1: 25, 2: 1}))
    assert status_of(result, 1) == "linked"
    assert status_of(result, 2) == "review"


def test_duplicate_claim_without_clear_winner_sends_both_to_review():
    v = votes(
        [(1, "A. Silva", 10, "André Silva", m) for m in range(3)]
        + [(2, "A. Silva", 10, "André Silva", m) for m in range(10, 12)]
    )
    result = decide(v, "statsbomb", apps({1: 3, 2: 2}))
    assert {status_of(result, 1), status_of(result, 2)} == {"review"}
