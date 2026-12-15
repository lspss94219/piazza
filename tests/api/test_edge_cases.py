"""Invalid input, missing resources, boundaries, ties and persistence."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db, make_engine
from app.main import app


def post_data(clock, **changes):
    data = {
        "title": "Title",
        "body": "Body",
        "topics": ["Tech"],
        "expires_at": (clock.now + timedelta(hours=1)).isoformat(),
    }
    return {**data, **changes}


@pytest.fixture
def author(login):
    return login("olga")


@pytest.fixture
def reader(login):
    return login("nick")


@pytest.fixture
def post_id(client, clock, author):
    response = client.post("/posts", json=post_data(clock), headers=author)
    return response.json()["id"]


@pytest.mark.parametrize(
    "changes",
    [
        {"title": "   "},
        {"body": ""},
        {"topics": []},
        {"topics": ["Music"]},
        {"expires_at": "2027-06-01T12:00:00"},
        {"expires_at": "2027-01-01T12:00:00Z"},
        {"expires_at": "2020-01-01T00:00:00Z"},
    ],
    ids=[
        "blank_title",
        "empty_body",
        "no_topic",
        "unknown_topic",
        "no_timezone",
        "expires_at_creation_time",
        "expires_in_past",
    ],
)
def test_invalid_post_is_rejected(client, clock, author, changes):
    data = post_data(clock, **changes)
    assert client.post("/posts", json=data, headers=author).status_code == 422
    assert client.get("/posts", headers=author).json() == []


@pytest.mark.parametrize(
    "url", ["/posts?topic=Music", "/posts?status=live", "/topics/Music/most-active"]
)
def test_invalid_filter_or_topic_is_rejected(client, author, url):
    assert client.get(url, headers=author).status_code == 422


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("get", "/posts/99", None),
        ("put", "/posts/99/reaction", {"value": "like"}),
        ("post", "/posts/99/comments", {"body": "Hello"}),
    ],
    ids=["read", "react", "comment"],
)
def test_missing_post_gives_404(client, author, method, path, body):
    response = client.request(method, path, json=body, headers=author)
    assert response.status_code == 404


def test_repeated_and_switched_reactions(client, reader, post_id):
    url = f"/posts/{post_id}/reaction"
    results = []
    for value in ["like", "like", "dislike"]:
        body = client.put(url, json={"value": value}, headers=reader).json()
        results.append((body["likes"], body["dislikes"]))
    assert results == [(1, 0), (1, 0), (0, 1)]


def test_invalid_reaction_value_is_rejected(client, reader, post_id):
    url = f"/posts/{post_id}/reaction"
    response = client.put(url, json={"value": "love"}, headers=reader)
    assert response.status_code == 422


@pytest.mark.parametrize("body", ["", "   ", "\n\t"], ids=["empty", "spaces", "tabs"])
def test_empty_comment_is_rejected(client, reader, post_id, body):
    url = f"/posts/{post_id}/comments"
    response = client.post(url, json={"body": body}, headers=reader)
    assert response.status_code == 422


def test_author_can_comment_on_own_post(client, author, post_id):
    url = f"/posts/{post_id}/comments"
    response = client.post(url, json={"body": "My own"}, headers=author)
    assert response.status_code == 201


def test_post_appears_under_each_of_its_topics(client, clock, author):
    data = post_data(clock, topics=["Tech", "Health"])
    created = client.post("/posts", json=data, headers=author).json()
    for topic in ["Tech", "Health"]:
        posts = client.get(f"/posts?topic={topic}", headers=author).json()
        assert [p["id"] for p in posts] == [created["id"]]


@pytest.mark.parametrize(
    "seconds, status, code",
    [(-1, "Live", 201), (0, "Expired", 409), (1, "Expired", 409)],
    ids=["before", "exactly_at", "after"],
)
def test_expiry_boundary(client, clock, reader, post_id, seconds, status, code):
    clock.now += timedelta(hours=1, seconds=seconds)
    post = client.get(f"/posts/{post_id}", headers=reader).json()
    assert post["status"] == status
    url = f"/posts/{post_id}/comments"
    response = client.post(url, json={"body": "Hi"}, headers=reader)
    assert response.status_code == code


def test_repeating_a_reaction_after_expiry_is_rejected(
    client, clock, reader, post_id
):
    url = f"/posts/{post_id}/reaction"
    client.put(url, json={"value": "like"}, headers=reader)
    clock.now += timedelta(hours=1)
    response = client.put(url, json={"value": "like"}, headers=reader)
    assert response.status_code == 409


def test_ranking_tie_goes_to_newest_post(client, clock, author):
    client.post("/posts", json=post_data(clock), headers=author)
    clock.now += timedelta(seconds=1)
    newer = client.post("/posts", json=post_data(clock), headers=author).json()
    result = client.get("/topics/Tech/most-active", headers=author).json()
    assert [p["id"] for p in result] == [newer["id"]]


def test_ranking_tie_with_equal_time_goes_to_lowest_id(client, clock, author):
    first = client.post("/posts", json=post_data(clock), headers=author).json()
    client.post("/posts", json=post_data(clock), headers=author)
    result = client.get("/topics/Tech/most-active", headers=author).json()
    assert [p["id"] for p in result] == [first["id"]]


def test_most_active_is_empty_without_live_posts(client, clock, author, post_id):
    assert client.get("/topics/Sport/most-active", headers=author).json() == []
    clock.now += timedelta(hours=1)
    assert client.get("/topics/Tech/most-active", headers=author).json() == []


def test_data_survives_reopening_the_database(tmp_path, client, clock, login):
    url = f"sqlite:///{tmp_path / 'persist.db'}"

    def open_database():
        engine = make_engine(url)
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)

        def override_get_db():
            with factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        return engine

    first = open_database()
    headers = login("olga")
    created = client.post("/posts", json=post_data(clock), headers=headers).json()
    comment_url = f"/posts/{created['id']}/comments"
    client.post(comment_url, json={"body": "Kept"}, headers=headers)
    client.close()
    first.dispose()  # close the application's database

    second = open_database()
    with TestClient(app) as reopened:
        response = reopened.get(f"/posts/{created['id']}", headers=headers)
    second.dispose()

    assert response.status_code == 200
    assert response.json()["title"] == "Title"
    assert [c["body"] for c in response.json()["comments"]] == ["Kept"]