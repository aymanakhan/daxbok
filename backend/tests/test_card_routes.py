from datetime import date

import pytest
from sqlmodel import Session

from daxbok.card import Card
from daxbok.tables import CardRow


@pytest.fixture
def deck_id(client):
    return client.post("/decks", json={"name": "Spanish"}).json()["id"]


def add_card(client, deck_id, front="hola", back="hello"):
    return client.post(f"/decks/{deck_id}/cards", json={"front": front, "back": back}).json()


def test_add_a_card(client, deck_id):
    response = client.post(f"/decks/{deck_id}/cards", json={"front": " hola ", "back": "hello"})

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "deck_id": deck_id,
        "front": "hola",
        "back": "hello",
        "ease": 2.5,
        "repetitions": 0,
        "interval_days": 0,
        "due": None,
    }


def test_list_only_this_decks_cards_in_order(client, deck_id):
    other_deck = client.post("/decks", json={"name": "French"}).json()["id"]
    first = add_card(client, deck_id, "hola", "hello")
    add_card(client, other_deck, "salut", "hi")
    second = add_card(client, deck_id, "adiós", "goodbye")

    assert client.get(f"/decks/{deck_id}/cards").json() == [first, second]


@pytest.mark.parametrize("body", [{"front": "hola"}, {"front": "hola", "back": "  "}, {"front": None, "back": "hello"}])
def test_card_needs_both_sides(client, deck_id, body):
    assert client.post(f"/decks/{deck_id}/cards", json=body).status_code == 422
    assert client.get(f"/decks/{deck_id}/cards").json() == []


@pytest.mark.parametrize("change", [{"front": "¡hola!"}, {"back": "hi"}, {"front": "¡hola!", "back": "hi"}])
def test_edit_changes_only_what_was_sent(client, deck_id, change):
    card = add_card(client, deck_id)

    response = client.patch(f"/cards/{card['id']}", json=change)

    assert response.status_code == 200
    assert response.json() == {**card, **change}
    assert client.get(f"/decks/{deck_id}/cards").json() == [{**card, **change}]


@pytest.mark.parametrize("change", [{}, {"front": None}])
def test_edit_with_nothing_to_change(client, deck_id, change):
    card = add_card(client, deck_id)

    assert client.patch(f"/cards/{card['id']}", json=change).json() == card


def test_edit_refuses_a_blank_side(client, deck_id):
    card = add_card(client, deck_id)

    assert client.patch(f"/cards/{card['id']}", json={"back": " "}).status_code == 422


def test_edit_keeps_the_schedule(client, engine, deck_id):
    studied = Card("hola", "helo", ease=2.6, repetitions=2, interval_days=6, due=date(2026, 12, 28))
    with Session(engine) as session:
        row = CardRow.from_card(studied, deck_id)
        session.add(row)
        session.commit()
        card_id = row.id

    # ease isn't something you can edit, so it's ignored
    edited = client.patch(f"/cards/{card_id}", json={"back": "hello", "ease": 1.3}).json()

    assert edited["back"] == "hello"
    assert (edited["ease"], edited["repetitions"], edited["interval_days"]) == (2.6, 2, 6)
    assert edited["due"] == "2026-12-28"


def test_delete_a_card(client, deck_id):
    first, second = add_card(client, deck_id, "hola", "hello"), add_card(client, deck_id, "adiós", "goodbye")

    response = client.delete(f"/cards/{first['id']}")

    assert response.status_code == 204
    assert client.get(f"/decks/{deck_id}/cards").json() == [second]


def test_deleting_a_deck_deletes_its_cards(client, deck_id):
    card = add_card(client, deck_id)

    client.delete(f"/decks/{deck_id}")

    assert client.patch(f"/cards/{card['id']}", json={"back": "hi"}).status_code == 404


@pytest.mark.parametrize("method, path, body, problem", [
    ("GET", "/decks/999/cards", None, "Deck not found"),
    ("POST", "/decks/999/cards", {"front": "hola", "back": "hello"}, "Deck not found"),
    ("PATCH", "/cards/999", {"back": "hi"}, "Card not found"),
    ("DELETE", "/cards/999", None, "Card not found"),
])
def test_missing_deck_or_card_is_404(client, method, path, body, problem):
    response = client.request(method, path, json=body)

    assert response.status_code == 404
    assert response.json() == {"detail": problem}
