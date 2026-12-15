from datetime import date, timedelta

import pytest

from daxbok.card import Card
from daxbok.scheduler import review

TODAY = date(2026, 12, 14)


def test_first_correct_review_comes_back_tomorrow():
    card = review(Card("Q", "A"), grade=4, today=TODAY)

    assert card.repetitions == 1
    assert card.interval_days == 1
    assert card.due == TODAY + timedelta(days=1)


def test_second_correct_review_waits_six_days():
    card = review(Card("Q", "A", repetitions=1, interval_days=1), grade=4, today=TODAY)

    assert card.repetitions == 2
    assert card.interval_days == 6


def test_later_reviews_multiply_the_gap_by_the_ease():
    card = Card("Q", "A", ease=2.5, repetitions=2, interval_days=6)

    assert review(card, grade=4, today=TODAY).interval_days == 15  # 6 * 2.5


def test_forgetting_restarts_the_gaps_and_lowers_the_ease():
    card = Card("Q", "A", ease=2.5, repetitions=4, interval_days=40)
    forgotten = review(card, grade=1, today=TODAY)

    assert forgotten.repetitions == 0
    assert forgotten.interval_days == 1
    assert forgotten.due == TODAY + timedelta(days=1)
    assert forgotten.ease == pytest.approx(1.96)  # 2.5 - 0.54


def test_review_returns_a_new_card_and_leaves_the_old_one_alone():
    card = Card("Q", "A")
    reviewed = review(card, grade=5, today=TODAY)

    assert reviewed is not card
    assert card.repetitions == 0
    assert card.due is None


def test_worked_example_from_the_learning_guide():
    """Grades 4, 5, 3, 2, 4 on a new card, one review on each due date."""
    expected = [  # (repetitions, interval_days, ease) after each review
        (1, 1, 2.50),
        (2, 6, 2.60),
        (3, 16, 2.46),
        (0, 1, 2.14),
        (1, 1, 2.14),
    ]
    card = Card("Q", "A")
    day = TODAY

    for grade, (repetitions, interval, ease) in zip([4, 5, 3, 2, 4], expected):
        card = review(card, grade, day)
        assert (card.repetitions, card.interval_days) == (repetitions, interval)
        assert card.ease == pytest.approx(ease)
        day = card.due
