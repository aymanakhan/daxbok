"""Endpoints for creating, listing, renaming and deleting decks."""

from collections.abc import Sequence

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select

from daxbok.database import SessionDep
from daxbok.schemas import DeckIn, DeckOut
from daxbok.tables import DeckRow

router = APIRouter(prefix="/decks", tags=["decks"])


def find_deck(session: Session, deck_id: int) -> DeckRow:
    """Load a deck, or answer 404 if it doesn't exist."""
    deck = session.get(DeckRow, deck_id)
    if deck is None:
        raise HTTPException(status_code=404, detail="Deck not found")
    return deck


@router.get("", response_model=list[DeckOut])
def list_decks(session: SessionDep) -> Sequence[DeckRow]:
    """All decks, oldest first."""
    return session.exec(select(DeckRow).order_by(DeckRow.id)).all()


@router.post("", response_model=DeckOut, status_code=201)
def create_deck(data: DeckIn, session: SessionDep) -> DeckRow:
    deck = DeckRow(name=data.name)
    session.add(deck)
    session.commit()
    session.refresh(deck)
    return deck


@router.get("/{deck_id}", response_model=DeckOut)
def get_deck(deck_id: int, session: SessionDep) -> DeckRow:
    return find_deck(session, deck_id)


@router.patch("/{deck_id}", response_model=DeckOut)
def rename_deck(deck_id: int, data: DeckIn, session: SessionDep) -> DeckRow:
    deck = find_deck(session, deck_id)
    deck.name = data.name
    session.commit()
    session.refresh(deck)
    return deck


@router.delete("/{deck_id}", status_code=204)
def delete_deck(deck_id: int, session: SessionDep) -> None:
    """Delete a deck. The database deletes its cards and their reviews too."""
    session.delete(find_deck(session, deck_id))
    session.commit()
