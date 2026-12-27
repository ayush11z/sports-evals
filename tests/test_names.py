"""Tricky name cases the linker has to handle."""

import pytest

from desk.link.names import best_similarity, name_similarity, normalize


def test_normalize_strips_accents_and_punctuation():
    assert normalize("Ivan Rakitić") == "ivan rakitic"
    assert normalize("N'Golo Kanté") == "n golo kante"
    assert normalize(None) == ""
    assert normalize(float("nan")) == ""  # pandas' missing value


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Sergio Busquets i Burgos", "Sergio Busquets"),  # legal name contains the short one
        ("Neymar da Silva Santos Junior", "Neymar"),  # mononym
        ("I. Rakitić", "Ivan Rakitic"),  # initial + accent
        ("Lionel Andrés Messi Cuccittini", "Lionel Messi"),
    ],
)
def test_same_player_scores_high(a, b):
    assert name_similarity(a, b) >= 0.9


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Sergio Busquets", "Sergio Ramos"),  # same first name
        ("Jordi Alba", "Luis Suárez"),
    ],
)
def test_different_players_score_low(a, b):
    assert name_similarity(a, b) < 0.6


def test_nickname_rescues_a_weak_legal_name():
    legal, nickname = "Daniel Alves da Silva", "Dani Alves"
    assert name_similarity(legal, "Dani Alves") < name_similarity(nickname, "Dani Alves")
    assert best_similarity([legal, nickname], "Dani Alves") == 1.0
