def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_docs_page_exists(client):
    assert client.get("/docs").status_code == 200
    assert "/cards/{card_id}/review" in client.get("/openapi.json").json()["paths"]
