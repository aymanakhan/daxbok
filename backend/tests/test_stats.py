from datetime import date, timedelta

import pytest

from daxbok.stats import percent_correct, study_streak

TODAY = date(2026, 12, 24)


def days_ago(*counts):
    return [TODAY - timedelta(days=count) for count in counts]


@pytest.mark.parametrize(
    ("days", "streak"),
    [
        ([], 0),
        (days_ago(0), 1),
        (days_ago(0, 1, 2), 3),
        (days_ago(1, 2), 2),  # not studied yet today, so the streak is still alive
        (days_ago(2, 3), 0),  # missed all of yesterday
        (days_ago(0, 1, 3, 4), 2),  # stops at the gap
        (days_ago(2, 0, 1), 3),  # any order
    ],
)
def test_study_streak(days, streak):
    assert study_streak(days, TODAY) == streak


def test_streak_crosses_months_and_leap_days():
    days = [date(2028, 2, 28), date(2028, 2, 29), date(2028, 3, 1)]

    assert study_streak(days, date(2028, 3, 1)) == 3


@pytest.mark.parametrize(
    ("correct", "total", "percent"),
    [(0, 0, None), (0, 4, 0), (4, 4, 100), (2, 3, 67), (1, 8, 13)],  # 1 of 8 is 12.5
)
def test_percent_correct(correct, total, percent):
    assert percent_correct(correct, total) == percent
