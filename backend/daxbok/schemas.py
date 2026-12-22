"""The JSON shapes the deck and card endpoints take in and send back."""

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
