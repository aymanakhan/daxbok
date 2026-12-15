"""SM-2 scheduling: turns a 0-5 grade into a card's next review date.

Follows the SM-2 description on Wikipedia, which updates the ease after every
review, including failed ones. Wozniak's original 1987 text can be read as
leaving the ease alone after a failure; daxbok lowers it, so cards you keep
forgetting come back more often.
"""

from dataclasses import replace
from datetime import date, timedelta

from daxbok.card import Card

MIN_EASE = 1.3
PASSING_GRADE = 3  # grades 3 to 5 mean you remembered the card


def review(card: Card, grade: int, today: date) -> Card:
    """Return the card as it is after being reviewed today with this grade.

    Grades: 0 blackout, 1-2 wrong, 3 right but hard, 4 right with hesitation,
    5 perfect. The card passed in is not changed: a new Card is returned.
    """
    check_grade(grade)

    if grade >= PASSING_GRADE:
        if card.repetitions == 0:
            interval = 1
        elif card.repetitions == 1:
            interval = 6
        else:
            interval = round_half_up(card.interval_days * card.ease)
        repetitions = card.repetitions + 1
    else:
        # Forgotten: start the gaps over.
        interval = 1
        repetitions = 0

    return replace(
        card,
        ease=new_ease(card.ease, grade),
        repetitions=repetitions,
        interval_days=interval,
        due=today + timedelta(days=interval),
    )


def new_ease(ease: float, grade: int) -> float:
    """Raise the ease after an easy answer, lower it after a hard one (never below 1.3)."""
    miss = 5 - grade  # how far the answer was from perfect
    return max(MIN_EASE, ease + 0.1 - miss * (0.08 + miss * 0.02))


def round_half_up(x: float) -> int:
    """Round to the nearest whole day, with .5 going up.

    Python's round() sends halves to the nearest even number (round(12.5) is 12).
    """
    return int(x + 0.5)


def check_grade(grade: int) -> None:
    # bool is a subclass of int in Python, so True would otherwise count as grade 1.
    if isinstance(grade, bool) or not isinstance(grade, int) or not 0 <= grade <= 5:
        raise ValueError(f"Grade must be a whole number from 0 to 5, got {grade!r}")
