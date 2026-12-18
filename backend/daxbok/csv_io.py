"""Reads and writes cards as CSV, the format spreadsheets and other flashcard apps use.

The first row names the columns. Only `front` and `back` are required, so a
simple two-column file works. Export writes the scheduling columns too, so
a deck can be saved and loaded again without losing your progress.
"""

import csv
from collections.abc import Callable, Iterable
from datetime import date
from typing import Any, TextIO

from daxbok.card import Card

REQUIRED = ["front", "back"]
# Optional columns, and how to turn their text into Card values.
OPTIONAL: dict[str, Callable[[str], Any]] = {
    "ease": float,
    "repetitions": int,
    "interval_days": int,
    "due": date.fromisoformat,  # 2026-12-30
}
COLUMNS = REQUIRED + list(OPTIONAL)


class CsvError(ValueError):
    """A problem in a CSV file, with the line it's on."""

    def __init__(self, line: int, problem: str) -> None:
        super().__init__(f"Line {line}: {problem}")
        self.line = line


def read_cards(file: TextIO) -> list[Card]:
    """Read cards from an open CSV file.

    Open the file with newline="" so line breaks inside quoted fields
    are kept, as the csv module's docs ask.
    """
    reader = csv.DictReader(file)
    if reader.fieldnames is None:  # the file is empty
        return []

    missing = [name for name in REQUIRED if name not in reader.fieldnames]
    if missing:
        raise CsvError(1, f"missing column(s): {', '.join(missing)}")

    cards = []
    for row in reader:
        try:
            cards.append(card_from_row(row))
        except ValueError as error:
            raise CsvError(reader.line_num, str(error)) from error
    return cards


def card_from_row(row: dict[Any, Any]) -> Card:
    """Turn one CSV row into a Card. Blank optional columns keep Card's defaults."""
    if None in row:  # DictReader puts extra values under the key None
        raise ValueError("too many values; put quotes around text that has commas")

    settings: dict[str, Any] = {}
    for name, convert in OPTIONAL.items():
        text = row.get(name)
        if text:
            try:
                settings[name] = convert(text)
            except ValueError:
                raise ValueError(f"{name} can't be {text!r}") from None

    # A short row gives None for missing values; "or ''" turns that into a blank side.
    return Card(row["front"] or "", row["back"] or "", **settings)


def write_cards(cards: Iterable[Card], file: TextIO) -> None:
    """Write cards to an open CSV file (opened with newline="")."""
    writer = csv.DictWriter(file, fieldnames=COLUMNS)
    writer.writeheader()
    for card in cards:
        writer.writerow({
            "front": card.front,
            "back": card.back,
            "ease": card.ease,
            "repetitions": card.repetitions,
            "interval_days": card.interval_days,
            "due": card.due.isoformat() if card.due else "",
        })
