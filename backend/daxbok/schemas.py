"""The JSON shapes the deck and card endpoints take in and send back."""

from datetime import date
from typing import Annotated

from pydantic import AfterValidator, BaseModel


def not_blank(text: str) -> str:
    """Trim spaces from the ends, and refuse text with nothing left."""
    text = text.strip()
    if not text:
        raise ValueError("can't be blank")
    return text


Text = Annotated[str, AfterValidator(not_blank)]  # a str that Pydantic also runs through not_blank


class DeckIn(BaseModel):
    name: Text


class DeckOut(BaseModel):
    id: int
    name: str


class CardIn(BaseModel):
    """A new card. The schedule isn't here because every new card starts with the same one."""

    front: Text
    back: Text


class CardEdit(BaseModel):
    """Changes to a card's text. A side that's left out stays as it is."""

    front: Text | None = None
    back: Text | None = None


class CardOut(BaseModel):
    id: int
    deck_id: int
    front: str
    back: str
    ease: float
    repetitions: int
    interval_days: int
    due: date | None
