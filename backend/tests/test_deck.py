from datetime import date, timedelta

import pytest

from daxbok.card import Card
from daxbok.deck import Deck

TODAY = date(2026, 12, 17)


def test_new_deck_is_empty():
    assert Deck("Spanish").cards == []


def test_each_deck_gets_its_own_list():
    spanish, french = Deck("Spanish"), Deck("French")

    spanish.add(Card("hola", "hello"))

    assert french.cards == []


@pytest.mark.parametrize("name", ["", "   "])
def test_deck_needs_a_name(name):
    with pytest.raises(ValueError):
        Deck(name)


def test_add_keeps_cards_in_order():
    deck = Deck("Spanish")
    first, second = Card("hola", "hello"), Card("adiós", "goodbye")

    deck.add(first)
    deck.add(second)

    assert deck.cards == [first, second]


def test_study_queue_uses_the_due_card_rules():
    later = Card("Q1", "A", repetitions=1, interval_days=3, due=TODAY + timedelta(days=3))
    overdue = Card("Q2", "A", repetitions=1, interval_days=1, due=TODAY - timedelta(days=1))
    fresh = Card("Q3", "A")
    deck = Deck("Mixed", [fresh, later, overdue])

    assert deck.study_queue(TODAY) == [overdue, fresh]
    assert deck.study_queue(TODAY, new_limit=0) == [overdue]
