"""Picks which cards to study today."""

from datetime import date

from daxbok.card import Card

DEFAULT_NEW_LIMIT = 20  # new cards per day, so a big import doesn't flood one day


def due_cards(cards: list[Card], today: date, new_limit: int = DEFAULT_NEW_LIMIT) -> list[Card]:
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
