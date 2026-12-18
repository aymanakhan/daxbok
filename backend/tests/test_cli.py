import io
from datetime import date, timedelta

import pytest

from daxbok.card import Card
from daxbok.cli import load_deck, main, save_deck, study
from daxbok.deck import Deck

TODAY = date(2026, 12, 18)


class Terminal:
    """Stands in for the keyboard and screen: answers prompts from a script and records output."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.output: list[str] = []

    def ask(self, prompt: str) -> str:
        if not self.answers:
            raise EOFError  # like input() when there's nothing left to read
        return self.answers.pop(0)

    def say(self, text: str) -> None:
        self.output.append(text)


def run(deck: Deck, *answers: str) -> tuple[int, list[Deck], Terminal]:
    """Study `deck` with scripted answers. Returns the count, each saved copy, and the terminal."""
    saves: list[Deck] = []
    terminal = Terminal(*answers)
    count = study(deck, TODAY, save=lambda d: saves.append(Deck(d.name, list(d.cards))), ask=terminal.ask, say=terminal.say)
    return count, saves, terminal


def test_studying_a_card_schedules_it_and_saves():
    deck = Deck("Spanish", [Card("hola", "hello")])

    count, saves, terminal = run(deck, "", "4")  # Enter to flip, then grade 4

    assert count == 1
    assert deck.cards[0].due == TODAY + timedelta(days=1)
    assert saves == [deck]
    assert "Q: hola" in "\n".join(terminal.output)
    assert "A: hello" in terminal.output


def test_saves_after_every_review():
    deck = Deck("Spanish", [Card("hola", "hello"), Card("adiós", "goodbye")])

    count, saves, _ = run(deck, "", "5", "", "2")

    assert count == 2
    assert len(saves) == 2
    assert saves[0].cards[1] == Card("adiós", "goodbye")  # first save: second card not studied yet


def test_q_stops_and_keeps_what_was_answered():
    deck = Deck("Spanish", [Card("hola", "hello"), Card("adiós", "goodbye")])

    count, saves, _ = run(deck, "", "4", "q")  # answer one card, quit before the second

    assert count == 1
    assert deck.cards[0].repetitions == 1
    assert deck.cards[1] == Card("adiós", "goodbye")
    assert len(saves) == 1


def test_q_at_the_grade_prompt_also_stops():
    deck = Deck("Spanish", [Card("hola", "hello")])

    count, saves, _ = run(deck, "", "q")

    assert count == 0
    assert saves == []


def test_bad_grades_are_asked_again():
    deck = Deck("Spanish", [Card("hola", "hello")])

    count, _, terminal = run(deck, "", "great", "7", " 3 ")

    assert count == 1
    assert terminal.output.count("Please type a number from 0 to 5.") == 2


def test_nothing_due_says_so():
    later = Card("Q", "A", repetitions=1, interval_days=5, due=TODAY + timedelta(days=5))

    count, saves, terminal = run(Deck("Done", [later]), "")

    assert count == 0
    assert saves == []
    assert "Nothing to study" in terminal.output[0]


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "spanish.csv"
    deck = Deck("spanish", [Card("hola", "hello", repetitions=1, interval_days=1, due=TODAY)])

    save_deck(deck, path)

    assert load_deck(path) == deck
    assert not (tmp_path / "spanish.csv.tmp").exists()


def test_load_accepts_excels_utf8_marker(tmp_path):
    path = tmp_path / "excel.csv"
    path.write_text("front,back\nhola,hello\n", encoding="utf-8-sig")  # starts with a BOM

    assert load_deck(path).cards == [Card("hola", "hello")]


def test_main_reports_a_missing_file(tmp_path, capsys):
    assert main([str(tmp_path / "nope.csv")]) == 1
    assert "Can't find" in capsys.readouterr().err


def test_main_reports_a_bad_row(tmp_path, capsys):
    path = tmp_path / "bad.csv"
    path.write_text("front,back\nQ,\n", encoding="utf-8")

    assert main([str(path)]) == 1
    assert "Line 2" in capsys.readouterr().err


def test_main_studies_and_saves_the_file(tmp_path, monkeypatch):
    path = tmp_path / "deck.csv"
    path.write_text("front,back\nhola,hello\n", encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO("\n5\n"))  # Enter, then grade 5

    assert main([str(path)]) == 0
    assert load_deck(path).cards[0].repetitions == 1


def test_main_stops_cleanly_when_input_runs_out(tmp_path, monkeypatch, capsys):
    path = tmp_path / "deck.csv"
    path.write_text("front,back\nhola,hello\n", encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO(""))  # nothing to read: input() raises EOFError

    assert main([str(path)]) == 0
    assert "Stopped" in capsys.readouterr().out
