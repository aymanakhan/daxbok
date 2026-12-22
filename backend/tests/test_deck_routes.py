import pytest


def add_deck(client, name="Spanish"):
    return client.post("/decks", json={"name": name}).json()


def test_no_decks_at_first(client):
    response = client.get("/decks")

    assert response.status_code == 200
    assert response.json() == []


def test_create_a_deck(client):
    response = client.post("/decks", json={"name": "  Spanish "})

    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "Spanish"}  # spaces trimmed
    assert client.get("/decks/1").json() == {"id": 1, "name": "Spanish"}


def test_list_decks_oldest_first(client):
    spanish, french = add_deck(client, "Spanish"), add_deck(client, "French")

    assert client.get("/decks").json() == [spanish, french]


def test_rename_a_deck(client):
    deck = add_deck(client)

    response = client.patch(f"/decks/{deck['id']}", json={"name": "Spanish verbs"})

    assert response.status_code == 200
    assert client.get("/decks").json() == [{"id": deck["id"], "name": "Spanish verbs"}]


@pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": "   "}, {"name": None}])
def test_deck_needs_a_name(client, body):
    deck = add_deck(client)

    assert client.post("/decks", json=body).status_code == 422
    assert client.patch(f"/decks/{deck['id']}", json=body).status_code == 422
    assert client.get("/decks").json() == [deck]  # nothing added or changed


def test_delete_a_deck(client):
    spanish, french = add_deck(client, "Spanish"), add_deck(client, "French")

    response = client.delete(f"/decks/{spanish['id']}")

    assert response.status_code == 204
    assert client.get("/decks").json() == [french]


@pytest.mark.parametrize("method, body", [("GET", None), ("PATCH", {"name": "New"}), ("DELETE", None)])
def test_missing_deck_is_404(client, method, body):
    response = client.request(method, "/decks/999", json=body)

    assert response.status_code == 404
    assert response.json() == {"detail": "Deck not found"}
