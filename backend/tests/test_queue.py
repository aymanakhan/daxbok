from datetime import date, timedelta

import pytest

from daxbok.card import Card
from daxbok.queue import DEFAULT_NEW_LIMIT, due_cards

TODAY = date(2026, 12, 16)


def due_in(days: int, front: str = "Q") -> Card:
    """A card that has been studied and is due `days` from today (negative = overdue)."""
    return Card(front, "A", repetitions=1, interval_days=1, due=TODAY + timedelta(days=days))


def new_card(front: str) -> Card:
    return Card(front, "A")


def test_empty_deck_gives_an_empty_queue():
    assert due_cards([], TODAY) == []


def test_cards_due_today_or_earlier_are_included():
    overdue, today, tomorrow = due_in(-3), due_in(0), due_in(1)

    queue = due_cards([overdue, today, tomorrow], TODAY)

    assert overdue in queue
    assert today in queue
    assert tomorrow not in queue


def test_most_overdue_cards_come_first():
    a, b, c = due_in(-1, "a"), due_in(-10, "b"), due_in(0, "c")

    assert due_cards([a, b, c], TODAY) == [b, a, c]


def test_cards_due_the_same_day_keep_their_order():
    first, second = due_in(-2, "first"), due_in(-2, "second")

    assert due_cards([first, second], TODAY) == [first, second]


def test_reviews_come_before_new_cards():
    fresh, review = new_card("new"), due_in(-1, "review")

    assert due_cards([fresh, review], TODAY) == [review, fresh]


def test_new_cards_are_limited_and_keep_the_order_they_were_added():
    cards = [new_card(str(n)) for n in range(5)]

    assert due_cards(cards, TODAY, new_limit=3) == cards[:3]


def test_the_new_card_limit_does_not_cut_reviews():
    reviews = [due_in(-1, str(n)) for n in range(5)]
    fresh = new_card("new")

    assert due_cards(reviews + [fresh], TODAY, new_limit=1) == reviews + [fresh]


def test_a_limit_of_zero_means_reviews_only():
    review = due_in(0)

    assert due_cards([new_card("new"), review], TODAY, new_limit=0) == [review]


def test_default_limit_is_twenty_new_cards():
    cards = [new_card(str(n)) for n in range(25)]

    assert DEFAULT_NEW_LIMIT == 20
    assert len(due_cards(cards, TODAY)) == 20


def test_negative_limit_is_rejected():
    with pytest.raises(ValueError):
        due_cards([], TODAY, new_limit=-1)


def test_the_input_list_is_not_changed():
    cards = [due_in(0, "a"), due_in(-5, "b")]
    before = list(cards)

    due_cards(cards, TODAY)

    assert cards == before
