"""The database tables: decks, cards and reviews.

Each class is one table and each object is one row. They're named ...Row to keep
them apart from the core Card and Deck, which know nothing about databases.
"""

from datetime import date

from sqlmodel import CheckConstraint, Field, SQLModel

from daxbok.card import STARTING_EASE, Card


class DeckRow(SQLModel, table=True):
    __tablename__ = "decks"

    id: int | None = Field(default=None, primary_key=True)  # the database picks it on insert
    name: str


class CardRow(SQLModel, table=True):
    """A card and its current scheduling state."""

    __tablename__ = "cards"

    id: int | None = Field(default=None, primary_key=True)
    deck_id: int = Field(foreign_key="decks.id", ondelete="CASCADE", index=True)
    front: str
    back: str
    ease: float = STARTING_EASE
    repetitions: int = 0
    interval_days: int = 0
    due: date | None = None

    @classmethod
    def from_card(cls, card: Card, deck_id: int) -> "CardRow":
        """Make a new row, ready to be added to a deck."""
        return cls(
            deck_id=deck_id,
            front=card.front,
            back=card.back,
            ease=card.ease,
            repetitions=card.repetitions,
            interval_days=card.interval_days,
            due=card.due,
        )

    def to_card(self) -> Card:
        """The plain Card that the scheduler and queue work with."""
        return Card(
            front=self.front,
            back=self.back,
            ease=self.ease,
            repetitions=self.repetitions,
            interval_days=self.interval_days,
            due=self.due,
        )

    def update_schedule(self, card: Card) -> None:
        """Copy the scheduling state from a card that was just reviewed."""
        self.ease = card.ease
        self.repetitions = card.repetitions
        self.interval_days = card.interval_days
        self.due = card.due


class ReviewRow(SQLModel, table=True):
    """One answer to one card. Rows are only added, never changed, so this is the full history."""

    __tablename__ = "reviews"
    # SQLModel doesn't validate table classes, so the database checks the grade itself.
    __table_args__ = (CheckConstraint("grade BETWEEN 0 AND 5", name="grade_0_to_5"),)

    id: int | None = Field(default=None, primary_key=True)
    card_id: int = Field(foreign_key="cards.id", ondelete="CASCADE", index=True)
    grade: int
    reviewed_on: date  # the user's own date, like `today` in the API
