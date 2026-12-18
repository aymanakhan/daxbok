import io
from datetime import date

import pytest

from daxbok.card import Card
from daxbok.csv_io import CsvError, read_cards, write_cards


def read(text: str) -> list[Card]:
    return read_cards(io.StringIO(text))


def test_reads_a_simple_two_column_file():
    cards = read("front,back\nhola,hello\nadiós,goodbye\n")

    assert cards == [Card("hola", "hello"), Card("adiós", "goodbye")]


def test_quoted_fields_can_hold_commas_and_line_breaks():
    cards = read('front,back\n"Capital of France, in French","Paris\n(not Lyon)"\n')

    assert cards == [Card("Capital of France, in French", "Paris\n(not Lyon)")]


def test_reads_scheduling_columns_when_present():
    cards = read("front,back,ease,repetitions,interval_days,due\nQ,A,2.36,3,16,2026-12-30\n")

    assert cards == [Card("Q", "A", ease=2.36, repetitions=3, interval_days=16, due=date(2026, 12, 30))]


def test_blank_scheduling_values_mean_a_new_card():
    assert read("front,back,ease,repetitions,interval_days,due\nQ,A,,,,\n") == [Card("Q", "A")]


def test_empty_file_has_no_cards():
    assert read("") == []


def test_blank_lines_are_skipped():
    assert read("front,back\n\nQ,A\n\n") == [Card("Q", "A")]


def test_missing_column_is_reported():
    with pytest.raises(CsvError, match="Line 1: missing column.*back"):
        read("front,answer\nQ,A\n")


@pytest.mark.parametrize(
    ("row", "problem"),
    [
        ("Q,", "needs a back"),  # empty back
        ("Q", "needs a back"),  # back is missing entirely
        ("Paris, France,capital", "too many values"),  # unquoted comma
    ],
)
def test_bad_rows_are_reported_with_their_line(row, problem):
    with pytest.raises(CsvError, match=f"Line 3: .*{problem}"):
        read(f"front,back\nfine,row\n{row}\n")


def test_bad_number_or_date_is_reported():
    with pytest.raises(CsvError, match="Line 2: ease can't be 'easy'"):
        read("front,back,ease\nQ,A,easy\n")
    with pytest.raises(CsvError, match="Line 2: due can't be '30/12/2026'"):
        read("front,back,due\nQ,A,30/12/2026\n")


def test_csv_error_is_a_value_error_with_the_line():
    with pytest.raises(ValueError) as caught:
        read("front,back\nQ,\n")

    assert caught.value.line == 2


def test_writes_a_header_and_one_row_per_card():
    out = io.StringIO()

    write_cards([Card("Q", "A")], out)

    assert out.getvalue().splitlines() == ["front,back,ease,repetitions,interval_days,due", "Q,A,2.5,0,0,"]


def test_written_cards_read_back_the_same():
    cards = [
        Card("hola", "hello"),
        Card('Say "hi", twice', "hi\nhi", ease=1.3, repetitions=2, interval_days=6, due=date(2026, 12, 23)),
    ]
    out = io.StringIO()

    write_cards(cards, out)

    assert read(out.getvalue()) == cards
