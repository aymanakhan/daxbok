from dataclasses import FrozenInstanceError, replace
from datetime import date

import pytest

from daxbok.card import STARTING_EASE, Card

TODAY = date(2026, 12, 13)


def test_new_card_starts_with_sm2_defaults():
    card = Card("What year did Ebbinghaus publish?", "1885")

    assert card.ease == STARTING_EASE
    assert card.repetitions == 0
    assert card.interval_days == 0
    assert card.due is None


@pytest.mark.parametrize(
    "front, back",
    [("", "1885"), ("   ", "1885"), ("Question?", ""), ("Question?", "\n")],
)
def test_card_rejects_blank_sides(front, back):
    with pytest.raises(ValueError):
        Card(front, back)


def test_card_cannot_be_changed_in_place():
    card = Card("Q", "A")

    with pytest.raises(FrozenInstanceError):
        card.ease = 3.0


def test_replace_makes_an_updated_copy():
    card = Card("Q", "A")
    reviewed = replace(card, repetitions=1, interval_days=1)

    assert reviewed.repetitions == 1
    assert card.repetitions == 0  # the original is untouched


def test_new_card_is_due():
    assert Card("Q", "A").is_due(TODAY)


@pytest.mark.parametrize(
    "due, expected",
    [(date(2026, 12, 12), True), (TODAY, True), (date(2026, 12, 14), False)],
)
def test_card_is_due_on_or_after_its_due_date(due, expected):
    assert Card("Q", "A", due=due).is_due(TODAY) is expected
