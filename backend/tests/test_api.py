import pytest
from fastapi.testclient import TestClient

from daxbok.api import app

client = TestClient(app)  # calls the app directly, no real server needed


def review_body(**changes):
    """A valid /review request body, with some parts changed."""
    body = {"card": {"front": "hola", "back": "hello"}, "grade": 4, "today": "2026-12-20"}
    body.update(changes)
    return body


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_reviewing_a_new_card():
    response = client.post("/review", json=review_body())

    assert response.status_code == 200
    assert response.json() == {
        "front": "hola",
        "back": "hello",
        "ease": 2.5,
        "repetitions": 1,
        "interval_days": 1,
        "due": "2026-12-21",
    }


def test_reviewing_a_card_with_history():
    card = {"front": "Q", "back": "A", "ease": 2.5, "repetitions": 2, "interval_days": 6, "due": "2026-12-20"}

    response = client.post("/review", json=review_body(card=card, grade=5))

    assert response.json()["interval_days"] == 15  # 6 * 2.5
    assert response.json()["due"] == "2027-01-04"


@pytest.mark.parametrize("grade", [-1, 6, 4.5, "4", True, None])
def test_bad_grades_are_rejected(grade):
    assert client.post("/review", json=review_body(grade=grade)).status_code == 422


def test_today_is_required():
    body = review_body()
    del body["today"]

    assert client.post("/review", json=body).status_code == 422


@pytest.mark.parametrize("field, value", [("ease", 1.0), ("repetitions", -1), ("interval_days", -3), ("due", "soon")])
def test_bad_card_values_are_rejected(field, value):
    card = {"front": "Q", "back": "A", field: value}

    assert client.post("/review", json=review_body(card=card)).status_code == 422


def test_blank_card_side_gets_cards_own_message():
    response = client.post("/review", json=review_body(card={"front": "   ", "back": "A"}))

    assert response.status_code == 422
    assert response.json() == {"detail": "A card needs a front (the question)"}


def test_docs_page_exists():
    assert client.get("/docs").status_code == 200
    assert "/review" in client.get("/openapi.json").json()["paths"]
