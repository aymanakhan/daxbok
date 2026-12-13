"""A flashcard and the scheduling state SM-2 keeps for it."""

from dataclasses import dataclass
from datetime import date

STARTING_EASE = 2.5


@dataclass(frozen=True)
class Card:
    """One flashcard.

    Frozen, so a card is never changed in place: a review makes a new Card
    with the updated values. That keeps old values safe and tests simple.
    """

    front: str
    back: str
    ease: float = STARTING_EASE  # how fast the gaps between reviews grow
    repetitions: int = 0  # correct reviews in a row
    interval_days: int = 0  # days between the last review and the next
    due: date | None = None  # None means the card hasn't been studied yet

    def __post_init__(self) -> None:
        if not self.front.strip():
            raise ValueError("A card needs a front (the question)")
        if not self.back.strip():
            raise ValueError("A card needs a back (the answer)")

    def is_due(self, today: date) -> bool:
        """New cards and cards whose due date has arrived are due."""
        return self.due is None or self.due <= today
