def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_logged_in_user_sees_empty_list(client, login):
    response = client.get("/posts", headers=login("olga"))
    assert response.status_code == 200
    assert response.json() == []