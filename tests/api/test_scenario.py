"""The Piazza scenario, TC01 to TC20."""

from datetime import timedelta

import pytest

from tests.conftest import PASSWORD

NAMES = ["olga", "nick", "mary", "nestor"]


def account(name):
    return {"email": f"{name}@example.com", "password": PASSWORD}


@pytest.fixture
def users(login):
    return {name: login(name) for name in NAMES}


@pytest.fixture
def new_post(client, clock, users):
    def _new_post(name, topic, lifetime=timedelta(days=1)):
        data = {
            "title": f"{name}'s {topic} post",
            "body": "Message body",
            "topics": [topic],
            "expires_at": (clock.now + lifetime).isoformat(),
        }
        response = client.post("/posts", json=data, headers=users[name])
        assert response.status_code == 201
        return response.json()

    return _new_post


@pytest.fixture
def tech_posts(new_post):
    """Post ids of the three Tech posts, keyed by author."""
    return {name: new_post(name, "Tech")["id"] for name in ["olga", "nick", "mary"]}


@pytest.fixture
def react(client, users):
    def _react(name, post_id, value):
        url = f"/posts/{post_id}/reaction"
        return client.put(url, json={"value": value}, headers=users[name])

    return _react


@pytest.fixture
def comment(client, users):
    def _comment(name, post_id, body):
        url = f"/posts/{post_id}/comments"
        return client.post(url, json={"body": body}, headers=users[name])

    return _comment


@pytest.fixture
def reactions(tech_posts, react):
    for name, author, value in [
        ("nick", "mary", "like"),
        ("olga", "mary", "like"),
        ("nestor", "nick", "like"),
        ("nestor", "mary", "dislike"),
    ]:
        assert react(name, tech_posts[author], value).status_code == 200


@pytest.fixture
def comments(tech_posts, comment):
    for name in ["nick", "olga", "nick", "olga"]:
        response = comment(name, tech_posts["mary"], f"Comment from {name}")
        assert response.status_code == 201


@pytest.fixture
def health_post(new_post, comment):
    """Nestor's Health post with Mary's comment. It lasts 10 minutes."""
    post_id = new_post("nestor", "Health", timedelta(minutes=10))["id"]
    assert comment("mary", post_id, "Mary's comment").status_code == 201
    return post_id


def browse(client, headers, query):
    response = client.get(f"/posts?{query}", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_tc01_four_users_register(client):
    for name in NAMES:
        response = client.post("/auth/register", json=account(name))
        assert response.status_code == 201
        assert response.json()["email"] == f"{name}@example.com"


def test_tc02_four_users_log_in(client):
    for name in NAMES:
        client.post("/auth/register", json=account(name))
        response = client.post("/auth/login", json=account(name))
        assert response.status_code == 200
        assert response.json()["access_token"]
        assert response.json()["token_type"] == "bearer"


def test_tc03_request_without_token_is_rejected(client, users):
    assert client.get("/posts").status_code == 401


def test_tc04_olga_creates_tech_post_with_expiry(new_post):
    post = new_post("olga", "Tech")
    assert post["topics"] == ["Tech"]
    assert post["status"] == "Live"
    assert post["expires_at"] == "2027-01-02T12:00:00Z"


@pytest.mark.parametrize("name", ["nick", "mary"], ids=["tc05_nick", "tc06_mary"])
def test_tc05_tc06_others_create_tech_posts(new_post, name):
    post = new_post(name, "Tech")
    assert post["topics"] == ["Tech"]
    assert post["title"] == f"{name}'s Tech post"


def test_tc07_tech_has_three_posts_with_no_activity(client, users, tech_posts):
    posts = browse(client, users["nick"], "topic=Tech")
    assert [p["id"] for p in posts] == list(tech_posts.values())
    for post in posts:
        assert (post["likes"], post["dislikes"], post["comments"]) == (0, 0, [])


def test_tc08_nick_and_olga_like_marys_post(tech_posts, react):
    assert react("nick", tech_posts["mary"], "like").json()["likes"] == 1
    assert react("olga", tech_posts["mary"], "like").json()["likes"] == 2


def test_tc09_nestor_likes_nick_and_dislikes_mary(tech_posts, react):
    liked = react("nestor", tech_posts["nick"], "like")
    disliked = react("nestor", tech_posts["mary"], "dislike")
    assert liked.status_code == 200 and liked.json()["likes"] == 1
    assert disliked.status_code == 200 and disliked.json()["dislikes"] == 1


def test_tc10_counts_are_correct(client, users, tech_posts, reactions):
    posts = {p["id"]: p for p in browse(client, users["olga"], "topic=Tech")}
    mary, nick = posts[tech_posts["mary"]], posts[tech_posts["nick"]]
    assert (mary["likes"], mary["dislikes"]) == (2, 1)
    assert (nick["likes"], nick["dislikes"]) == (1, 0)


def test_tc11_mary_cannot_like_her_own_post(tech_posts, react):
    assert react("mary", tech_posts["mary"], "like").status_code == 403


def test_tc12_nick_and_olga_add_two_comments_each(tech_posts, comment):
    for name in ["nick", "olga"]:
        for number in [1, 2]:
            response = comment(name, tech_posts["mary"], f"{name} {number}")
            assert response.status_code == 201
            assert response.json()["body"] == f"{name} {number}"


def test_tc13_browsing_shows_counts_and_comments(
    client, users, tech_posts, reactions, comments
):
    posts = {p["id"]: p for p in browse(client, users["nestor"], "topic=Tech")}
    mary = posts[tech_posts["mary"]]
    assert (mary["likes"], mary["dislikes"]) == (2, 1)
    assert [c["body"] for c in mary["comments"]] == [
        "Comment from nick",
        "Comment from olga",
        "Comment from nick",
        "Comment from olga",
    ]


def test_tc14_nestor_creates_health_post(new_post):
    assert new_post("nestor", "Health")["topics"] == ["Health"]


def test_tc15_health_browsing_returns_nestors_post(
    client, users, tech_posts, health_post
):
    posts = browse(client, users["olga"], "topic=Health")
    assert [p["id"] for p in posts] == [health_post]


def test_tc16_mary_comments_on_health_post(client, users, health_post):
    post = client.get(f"/posts/{health_post}", headers=users["mary"]).json()
    assert post["status"] == "Live"
    assert [c["body"] for c in post["comments"]] == ["Mary's comment"]


def test_tc17_no_interaction_after_expiry(clock, health_post, react, comment):
    clock.now += timedelta(minutes=11)
    assert react("mary", health_post, "like").status_code == 409
    assert comment("mary", health_post, "Too late").status_code == 409


def test_tc18_expired_post_stays_readable(client, users, clock, health_post):
    clock.now += timedelta(minutes=11)
    response = client.get(f"/posts/{health_post}", headers=users["olga"])
    assert response.status_code == 200
    assert response.json()["status"] == "Expired"
    assert [c["body"] for c in response.json()["comments"]] == ["Mary's comment"]


def test_tc19_no_expired_sport_posts(client, users, clock, health_post):
    clock.now += timedelta(minutes=11)
    assert browse(client, users["olga"], "topic=Sport&status=Expired") == []


def test_tc20_marys_post_is_most_active(
    client, users, clock, tech_posts, reactions, health_post
):
    clock.now += timedelta(minutes=11)  # Health expired, Tech still live
    response = client.get("/topics/Tech/most-active", headers=users["olga"])
    assert response.status_code == 200
    assert [p["id"] for p in response.json()] == [tech_posts["mary"]]
    assert response.json()[0]["status"] == "Live"