"""Endpoints for studying: what's due today, and grading a card."""

from datetime import date

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, func, select

from daxbok.card_routes import find_card
from daxbok.database import SessionDep
from daxbok.deck_routes import find_deck
from daxbok.queue import DEFAULT_NEW_LIMIT, due_cards
from daxbok.scheduler import review
from daxbok.schemas import CardOut, ReviewIn
from daxbok.tables import CardRow, ReviewRow

router = APIRouter(tags=["study"])


@router.get("/decks/{deck_id}/due", response_model=list[CardOut])
def list_due_cards(deck_id: int, today: date, session: SessionDep) -> list[CardRow]:
    """Today's study queue. New cards already studied today count toward the daily limit."""
    find_deck(session, deck_id)
    cards = session.exec(select(CardRow).where(CardRow.deck_id == deck_id).order_by(CardRow.id)).all()
    new_left = max(0, DEFAULT_NEW_LIMIT - count_started(session, deck_id, today))
    return due_cards(cards, today, new_left)


def count_started(session: Session, deck_id: int, today: date) -> int:
    """How many of the deck's cards had their very first review today."""
    started_today = (
        select(ReviewRow.card_id)
        .join(CardRow)
        .where(CardRow.deck_id == deck_id)
        .group_by(ReviewRow.card_id)
        .having(func.min(ReviewRow.reviewed_on) == today)
    )
    return len(session.exec(started_today).all())


@router.post("/cards/{card_id}/review", response_model=CardOut)
def review_card(card_id: int, data: ReviewIn, session: SessionDep) -> CardRow:
    """Grade a card: save its new schedule and add the answer to its history."""
    row = find_card(session, card_id)
    card = row.to_card()
    if not card.is_due(data.today):  # for example, a double click sent the same grade twice
        raise HTTPException(status_code=409, detail=f"This card isn't due until {card.due}")

    row.update_schedule(review(card, data.grade, data.today))
    session.add(ReviewRow(card_id=card_id, grade=data.grade, reviewed_on=data.today))
    session.commit()  # saves both changes, or neither if something fails
    session.refresh(row)
    return row
