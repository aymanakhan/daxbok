from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from daxbok import api
from daxbok.card import Card
from daxbok.database import create_tables, make_engine
from daxbok.scheduler import review
from daxbok.tables import CardRow, DeckRow, ReviewRow

TODAY = date(2026, 12, 21)


@pytest.fixture
def engine(tmp_path):
    """A new, empty database file for each test."""
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    create_tables(engine)
    yield engine
    engine.dispose()  # close the file


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session


def save(session, row):
    """Save a row and return it with the id the database gave it."""
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@pytest.fixture
def deck(session):
    return save(session, DeckRow(name="Spanish"))


@pytest.fixture
def card(session, deck):
    return save(session, CardRow.from_card(Card("hola", "hello"), deck.id))


def test_database_picks_the_ids(session):
    first = save(session, DeckRow(name="Spanish"))
    second = save(session, DeckRow(name="French"))

    assert (first.id, second.id) == (1, 2)


@pytest.mark.parametrize("original", [
    Card("hola", "hello"),
    Card("adiós", "goodbye", ease=1.96, repetitions=3, interval_days=15, due=date(2027, 1, 5)),
])
def test_card_comes_back_the_same(engine, session, deck, original):
    card_id = save(session, CardRow.from_card(original, deck.id)).id

    with Session(engine) as later:  # a new session has to read from the file
        assert later.get(CardRow, card_id).to_card() == original


def test_saved_card_can_be_reviewed(card):
    assert review(card.to_card(), 4, TODAY).due == date(2026, 12, 22)


def test_every_review_is_its_own_row(session, card):
    save(session, ReviewRow(card_id=card.id, grade=2, reviewed_on=TODAY))
    save(session, ReviewRow(card_id=card.id, grade=5, reviewed_on=TODAY))

    history = session.exec(select(ReviewRow).where(ReviewRow.card_id == card.id).order_by(ReviewRow.id)).all()

    assert [row.grade for row in history] == [2, 5]


@pytest.mark.parametrize("grade", [-1, 6])
def test_database_rejects_bad_grades(session, card, grade):
    with pytest.raises(IntegrityError):
        save(session, ReviewRow(card_id=card.id, grade=grade, reviewed_on=TODAY))


def test_card_needs_a_real_deck(session):
    with pytest.raises(IntegrityError):
        save(session, CardRow.from_card(Card("hola", "hello"), deck_id=999))


def test_deleting_a_deck_deletes_its_cards_and_reviews(session, deck, card):
    save(session, ReviewRow(card_id=card.id, grade=4, reviewed_on=TODAY))
    french = save(session, DeckRow(name="French"))
    kept = save(session, CardRow.from_card(Card("salut", "hi"), french.id))

    session.delete(deck)
    session.commit()

    assert session.exec(select(CardRow.id)).all() == [kept.id]
    assert session.exec(select(ReviewRow)).all() == []


def test_creating_tables_again_keeps_the_data(engine, session, deck):
    create_tables(engine)

    assert session.exec(select(DeckRow.name)).all() == ["Spanish"]


def test_starting_the_server_creates_the_tables(tmp_path, monkeypatch):
    empty = make_engine(f"sqlite:///{tmp_path / 'server.db'}")
    monkeypatch.setattr(api, "engine", empty)

    with TestClient(api.app):  # "with" runs the startup and shutdown code too
        assert inspect(empty).get_table_names() == ["cards", "decks", "reviews"]
