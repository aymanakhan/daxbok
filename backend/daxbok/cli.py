"""Study a CSV deck in the terminal: python -m daxbok my-deck.csv"""

import argparse
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path

from daxbok.csv_io import CsvError, read_cards, write_cards
from daxbok.deck import Deck
from daxbok.scheduler import review

GRADES = {"0", "1", "2", "3", "4", "5"}


def load_deck(path: Path) -> Deck:
    """Load a deck from a CSV file. The file name becomes the deck's name."""
    # utf-8-sig also accepts the invisible marker Excel puts at the start of "CSV UTF-8" files.
    with path.open(encoding="utf-8-sig", newline="") as file:
        return Deck(path.stem, read_cards(file))


def save_deck(deck: Deck, path: Path) -> None:
    """Save a deck to a CSV file, all at once or not at all.

    It writes a temporary file first, then swaps it in with one rename,
    so a crash halfway through can't leave a half-written deck.
    """
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as file:
        write_cards(deck.cards, file)
    temp.replace(path)


def study(
    deck: Deck,
    today: date,
    save: Callable[[Deck], None],
    ask: Callable[[str], str] = input,
    say: Callable[[str], None] = print,
) -> int:
    """Study today's queue, saving after every review. Returns how many cards were reviewed.

    `ask` and `say` default to input and print; tests pass their own
    so they can type answers and read the output.
    """
    queue = deck.study_queue(today)
    if not queue:
        say(f"Nothing to study in {deck.name} today. Come back tomorrow!")
        return 0

    say(f"{deck.name}: {len(queue)} card(s) to study. Type q at any prompt to stop.")
    reviewed = 0
    for card in queue:
        say(f"\nQ: {card.front}")
        if ask("Press Enter to see the answer: ").strip().lower() == "q":
            break
        say(f"A: {card.back}")
        grade = ask_grade(ask, say)
        if grade is None:
            break

        updated = review(card, grade, today)
        deck.cards[deck.cards.index(card)] = updated
        save(deck)  # after every answer, so stopping early loses nothing
        reviewed += 1
        say(f"Next review in {updated.interval_days} day(s).")

    say(f"\nReviewed {reviewed} card(s). Progress saved.")
    return reviewed


def ask_grade(ask: Callable[[str], str], say: Callable[[str], None]) -> int | None:
    """Ask until the answer is a grade from 0 to 5. None means the user typed q."""
    while True:
        answer = ask("How well did you know it? 0 (not at all) to 5 (perfectly): ").strip().lower()
        if answer == "q":
            return None
        if answer in GRADES:
            return int(answer)
        say("Please type a number from 0 to 5.")


def main(argv: list[str] | None = None) -> int:
    """Run the command line. Returns the exit code: 0 for success, 1 for an error."""
    parser = argparse.ArgumentParser(prog="python -m daxbok", description="Study a CSV deck in the terminal.")
    parser.add_argument("deck", type=Path, help="a CSV file with front and back columns")
    args = parser.parse_args(argv)

    try:
        deck = load_deck(args.deck)
    except FileNotFoundError:
        print(f"Can't find {args.deck}", file=sys.stderr)
        return 1
    except CsvError as error:
        print(f"{args.deck}: {error}", file=sys.stderr)
        return 1

    try:
        study(deck, date.today(), save=lambda d: save_deck(d, args.deck))
    except (KeyboardInterrupt, EOFError):  # Ctrl+C, or the input ran out
        print("\nStopped. Everything you answered is saved.")
    return 0
