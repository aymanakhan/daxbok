import pytest
from sqlmodel import Session, select

from daxbok import study_routes
from daxbok.tables import CardRow, ReviewRow

TODAY, TOMORROW = "2026-12-23", "2026-12-24"


@pytest.fixture
def deck_id(client):
    return add_deck(client, "Spanish")


def add_deck(client, name):
    return client.post("/decks", json={"name": name}).json()["id"]


def add_cards(client, deck_id, count):
    """Add cards Q1, Q2, ... and return their ids."""
    return [
        client.post(f"/decks/{deck_id}/cards", json={"front": f"Q{n}", "back": "A"}).json()["id"]
        for n in range(1, count + 1)
    ]


def grade(client, card_id, grade=4, today=TODAY):
    return client.post(f"/cards/{card_id}/review", json={"grade": grade, "today": today})


def due_ids(client, deck_id, today=TODAY):
    response = client.get(f"/decks/{deck_id}/due", params={"today": today})
    assert response.status_code == 200
    return [card["id"] for card in response.json()]


def saved_reviews(engine):
    with Session(engine) as session:
        return [(row.card_id, row.grade, str(row.reviewed_on)) for row in session.exec(select(ReviewRow))]


def test_grading_saves_the_schedule_and_the_review(client, engine, deck_id):
    [card_id] = add_cards(client, deck_id, 1)

    response = grade(client, card_id, 5)

    assert response.status_code == 200
    card = response.json()
    assert (card["ease"], card["repetitions"], card["interval_days"], card["due"]) == (2.6, 1, 1, TOMORROW)
    assert client.get(f"/decks/{deck_id}/cards").json() == [card]
    assert saved_reviews(engine) == [(card_id, 5, TODAY)]


def test_schedule_builds_on_the_last_review(client, engine, deck_id):
    [card_id] = add_cards(client, deck_id, 1)

    due_dates = [grade(client, card_id, today=day).json()["due"] for day in (TODAY, TOMORROW, "2026-12-30")]

    assert due_dates == [TOMORROW, "2026-12-30", "2027-01-14"]  # gaps of 1, 6 and 15 days
    assert len(saved_reviews(engine)) == 3


def test_grading_twice_is_refused(client, engine, deck_id):
    [card_id] = add_cards(client, deck_id, 1)
    first = grade(client, card_id).json()

    again = grade(client, card_id)

    assert again.status_code == 409
    assert again.json() == {"detail": f"This card isn't due until {TOMORROW}"}
    assert client.get(f"/decks/{deck_id}/cards").json() == [first]
    assert len(saved_reviews(engine)) == 1


def test_a_failed_save_changes_nothing(client, engine, deck_id, monkeypatch):
    [card_id] = add_cards(client, deck_id, 1)
    # Grade 9 breaks the reviews table's own rule, so saving the review fails.
    monkeypatch.setattr(study_routes, "ReviewRow", lambda **row: ReviewRow(**{**row, "grade": 9}))

    with pytest.raises(Exception, match="grade_0_to_5"):
        grade(client, card_id)

    with Session(engine) as session:
        assert session.get(CardRow, card_id).due is None  # the new schedule wasn't saved either
    assert saved_reviews(engine) == []


@pytest.mark.parametrize("bad", [-1, 6, 4.5, "4", True, None])
def test_bad_grades_are_rejected(client, engine, deck_id, bad):
    [card_id] = add_cards(client, deck_id, 1)

    assert grade(client, card_id, bad).status_code == 422
    assert saved_reviews(engine) == []


def test_today_is_required(client, deck_id):
    [card_id] = add_cards(client, deck_id, 1)

    assert client.post(f"/cards/{card_id}/review", json={"grade": 4}).status_code == 422
    assert client.get(f"/decks/{deck_id}/due").status_code == 422


def test_graded_cards_leave_the_queue_until_they_are_due(client, deck_id):
    first, second = add_cards(client, deck_id, 2)
    grade(client, first)

    assert due_ids(client, deck_id) == [second]
    assert due_ids(client, deck_id, TOMORROW) == [first, second]  # reviews before new cards


def test_queue_only_has_this_decks_cards(client, deck_id):
    add_cards(client, add_deck(client, "French"), 1)

    assert due_ids(client, deck_id) == []


def test_new_card_limit_is_per_day(client, deck_id):
    cards = add_cards(client, deck_id, 25)
    assert due_ids(client, deck_id) == cards[:20]

    for card_id in cards[:20]:
        grade(client, card_id)

    assert due_ids(client, deck_id) == []  # today's 20 are used up
    assert due_ids(client, deck_id, TOMORROW) == cards  # 20 reviews, then the last 5 new cards


def test_new_card_limit_ignores_old_reviews_and_other_decks(client, deck_id):
    [old] = add_cards(client, deck_id, 1)
    grade(client, old, today="2026-12-20")
    grade(client, old)  # studied today, but not new today
    [french] = add_cards(client, add_deck(client, "French"), 1)
    grade(client, french)
    new = add_cards(client, deck_id, 25)

    assert due_ids(client, deck_id) == new[:20]


def test_missing_deck_or_card_is_404(client):
    assert client.get("/decks/999/due", params={"today": TODAY}).json() == {"detail": "Deck not found"}
    assert grade(client, 999).json() == {"detail": "Card not found"}
    assert grade(client, 999).status_code == 404
