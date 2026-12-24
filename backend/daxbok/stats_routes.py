"""Endpoint for study stats, across all decks."""

from datetime import date

from fastapi import APIRouter
from sqlmodel import func, select

from daxbok.database import SessionDep
from daxbok.scheduler import PASSING_GRADE
from daxbok.schemas import DayStats, StatsOut
from daxbok.stats import percent_correct, study_streak
from daxbok.tables import ReviewRow

router = APIRouter(tags=["stats"])


@router.get("/stats")
def get_stats(today: date, session: SessionDep) -> StatsOut:
    """Reviews per day, study streak and percent correct, up to and including today."""
    per_day = (
        select(
            ReviewRow.reviewed_on,
            func.count(),
            func.count().filter(ReviewRow.grade >= PASSING_GRADE),
        )
        .where(ReviewRow.reviewed_on <= today)
        .group_by(ReviewRow.reviewed_on)
        .order_by(ReviewRow.reviewed_on)
    )
    days = [
        DayStats(day=day, reviews=reviews, correct=correct)
        for day, reviews, correct in session.exec(per_day)
    ]

    total = sum(day.reviews for day in days)
    correct = sum(day.correct for day in days)
    return StatsOut(
        total_reviews=total,
        percent_correct=percent_correct(correct, total),
        streak=study_streak([day.day for day in days], today),
        days=days,
    )
