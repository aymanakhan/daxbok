"""Works out study stats from the review history."""

from collections.abc import Collection
from datetime import date, timedelta

from daxbok.scheduler import round_half_up


def study_streak(days: Collection[date], today: date) -> int:
    """How many days in a row have a review, up to today.

    A streak that reached yesterday still counts: today isn't over yet.
    """
    studied = set(days)  # checking a set is fast, however many days there are
    one_day = timedelta(days=1)

    day = today if today in studied else today - one_day
    streak = 0
    while day in studied:
        streak += 1
        day -= one_day
    return streak


def percent_correct(correct: int, total: int) -> int | None:
    """The share of answers that were right, as a whole percent. None if there are no answers."""
    if total == 0:
        return None
    return round_half_up(100 * correct / total)
