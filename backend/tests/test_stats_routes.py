from datetime import date

import pytest
from sqlmodel import Session

from daxbok.tables import CardRow, DeckRow, ReviewRow

TODAY = "2026-12-24"


@pytest.fixture
def add_reviews(engine):
    """Saves reviews of one new card straight to the database, so tests can pick any dates."""

    def add(grades_by_day):
        with Session(engine) as session:
            deck = DeckRow(name="Deck")
            session.add(deck)
            session.flush()  # sends the row now, so the database gives it an id
            card = CardRow(deck_id=deck.id, front="Q", back="A")
            session.add(card)
            session.flush()
            for day, grades in grades_by_day.items():
                for grade in grades:
                    session.add(ReviewRow(card_id=card.id, grade=grade, reviewed_on=date.fromisoformat(day)))
            session.commit()
            return deck.id

    return add


def get_stats(client, today=TODAY):
    response = client.get("/stats", params={"today": today})
    assert response.status_code == 200
    return response.json()


def test_no_reviews_yet(client):
    assert get_stats(client) == {"total_reviews": 0, "percent_correct": None, "streak": 0, "days": []}


def test_stats_add_up_the_history(client, add_reviews):
    # 3 is the lowest grade that counts as correct
    add_reviews({"2026-12-24": [5], "2026-12-23": [0, 2, 3], "2026-12-20": [4, 4]})

    assert get_stats(client) == {
        "total_reviews": 6,
        "percent_correct": 67,
        "streak": 2,
        "days": [
            {"day": "2026-12-20", "reviews": 2, "correct": 2},
            {"day": "2026-12-23", "reviews": 3, "correct": 1},
            {"day": "2026-12-24", "reviews": 1, "correct": 1},
        ],
    }


def test_stats_cover_all_decks(client, add_reviews):
    add_reviews({TODAY: [4]})
    add_reviews({TODAY: [1]})

    assert get_stats(client)["days"] == [{"day": TODAY, "reviews": 2, "correct": 1}]


def test_reviews_after_today_are_left_out(client, add_reviews):
    add_reviews({TODAY: [4], "2026-12-25": [1]})

    stats = get_stats(client)

    assert (stats["total_reviews"], stats["percent_correct"], stats["streak"]) == (1, 100, 1)


def test_deleting_a_deck_removes_its_reviews_from_the_stats(client, add_reviews):
    deck_id = add_reviews({TODAY: [4]})

    client.delete(f"/decks/{deck_id}")

    assert get_stats(client)["total_reviews"] == 0


def test_grading_a_card_shows_up_in_the_stats(client):
    deck_id = client.post("/decks", json={"name": "Spanish"}).json()["id"]
    card = client.post(f"/decks/{deck_id}/cards", json={"front": "hola", "back": "hello"}).json()
    client.post(f"/cards/{card['id']}/review", json={"grade": 4, "today": TODAY})

    assert get_stats(client) == {
        "total_reviews": 1,
        "percent_correct": 100,
        "streak": 1,
        "days": [{"day": TODAY, "reviews": 1, "correct": 1}],
    }


@pytest.mark.parametrize("params", [{}, {"today": "yesterday"}])
def test_today_must_be_a_date(client, params):
    assert client.get("/stats", params=params).status_code == 422
