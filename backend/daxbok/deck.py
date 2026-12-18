"""A named group of cards, like "Spanish verbs"."""

from dataclasses import dataclass, field
from datetime import date

from daxbok.card import Card
from daxbok.queue import DEFAULT_NEW_LIMIT, due_cards


@dataclass
class Deck:
    """A deck of cards.

    Not frozen, unlike Card: a deck is a container that changes as you add
    cards and study them. Each card inside it still never changes.
    """

    name: str
    cards: list[Card] = field(default_factory=list)  # a new empty list for every deck

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("A deck needs a name")

    def add(self, card: Card) -> None:
        self.cards.append(card)

    def study_queue(self, today: date, new_limit: int = DEFAULT_NEW_LIMIT) -> list[Card]:
        """The cards to study today, in order (see due_cards)."""
        return due_cards(self.cards, today, new_limit)
