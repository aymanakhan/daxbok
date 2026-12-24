"""Picks which cards to study today."""

from collections.abc import Sequence
from datetime import date
from typing import Protocol

DEFAULT_NEW_LIMIT = 20  # new cards per day, so a big import doesn't flood one day


class HasDue(Protocol):
    """Anything with a due date: a Card, or a card's row in the database."""

    @property
    def due(self) -> date | None: ...


def due_cards[C: HasDue](cards: Sequence[C], today: date, new_limit: int = DEFAULT_NEW_LIMIT) -> list[C]:
    """Return today's study queue.

    Reviews come first, most overdue first: those are the cards you're
    closest to forgetting. Then up to `new_limit` new cards, in the order
    they were added. Cards due in the future are left out.
    """
    if new_limit < 0:
        raise ValueError(f"new_limit can't be negative, got {new_limit}")

    reviews = [card for card in cards if card.due is not None and card.due <= today]
    reviews.sort(key=lambda card: card.due)  # stable: ties keep their order

    new_cards = [card for card in cards if card.due is None]

    return reviews + new_cards[:new_limit]
