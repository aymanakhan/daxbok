"""Endpoints for adding, listing, editing and deleting cards."""

from collections.abc import Sequence

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select

from daxbok.card import Card
from daxbok.database import SessionDep
from daxbok.deck_routes import find_deck
from daxbok.schemas import CardEdit, CardIn, CardOut
from daxbok.tables import CardRow

router = APIRouter(tags=["cards"])


def find_card(session: Session, card_id: int) -> CardRow:
    """Load a card, or answer 404 if it doesn't exist."""
    card = session.get(CardRow, card_id)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return card


@router.get("/decks/{deck_id}/cards", response_model=list[CardOut])
def list_cards(deck_id: int, session: SessionDep) -> Sequence[CardRow]:
    """A deck's cards, in the order they were added."""
    find_deck(session, deck_id)  # a missing deck is a 404, not an empty list
    return session.exec(select(CardRow).where(CardRow.deck_id == deck_id).order_by(CardRow.id)).all()


@router.post("/decks/{deck_id}/cards", response_model=CardOut, status_code=201)
def add_card(deck_id: int, data: CardIn, session: SessionDep) -> CardRow:
    find_deck(session, deck_id)
    card = CardRow.from_card(Card(data.front, data.back), deck_id)
    session.add(card)
    session.commit()
    session.refresh(card)
    return card


@router.patch("/cards/{card_id}", response_model=CardOut)
def edit_card(card_id: int, data: CardEdit, session: SessionDep) -> CardRow:
    """Change a card's front, back or both. Its schedule stays the same."""
    card = find_card(session, card_id)
    for side, text in data.model_dump(exclude_none=True).items():  # only the sides that were sent
        setattr(card, side, text)
    session.commit()
    session.refresh(card)
    return card


@router.delete("/cards/{card_id}", status_code=204)
def delete_card(card_id: int, session: SessionDep) -> None:
    """Delete a card. The database deletes its reviews too."""
    session.delete(find_card(session, card_id))
    session.commit()
