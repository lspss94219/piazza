from datetime import datetime, timedelta, timezone

import pytest

from app.models import Post
from app.rules import count_reactions, most_active, post_status, set_reaction

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)
ONE_SECOND = timedelta(seconds=1)


def make_post(post_id, likes=0, dislikes=0, created=NOW, expires=NOW + ONE_SECOND):
    post = Post(id=post_id, created_at=created, expires_at=expires)
    for user_id in range(likes):
        set_reaction(post, user_id, "like")
    for user_id in range(likes, likes + dislikes):
        set_reaction(post, user_id, "dislike")
    return post


@pytest.mark.parametrize(
    "offset, expected",
    [(-ONE_SECOND, "Live"), (timedelta(0), "Expired"), (ONE_SECOND, "Expired")],
    ids=["before", "exactly_at", "after"],
)
def test_status_at_expiry_boundary(offset, expected):
    assert post_status(NOW, NOW + offset) == expected


def test_repeating_a_reaction_does_not_add_another():
    post = make_post(1)
    set_reaction(post, 7, "like")
    set_reaction(post, 7, "like")
    assert count_reactions(post) == (1, 0)


def test_switching_replaces_the_previous_reaction():
    post = make_post(1)
    set_reaction(post, 7, "like")
    set_reaction(post, 7, "dislike")
    assert count_reactions(post) == (0, 1)


def test_each_user_has_their_own_reaction():
    post = make_post(1, likes=2, dislikes=1)
    assert count_reactions(post) == (2, 1)


def test_most_active_counts_likes_and_dislikes():
    quiet = make_post(1, likes=2)
    busy = make_post(2, likes=1, dislikes=2)
    assert most_active([quiet, busy], NOW) is busy


def test_tie_goes_to_newest_post():
    older = make_post(1, likes=1, created=NOW - ONE_SECOND)
    newer = make_post(2, likes=1)
    assert most_active([older, newer], NOW) is newer


def test_equal_timestamps_go_to_lowest_id():
    first = make_post(1, likes=1)
    second = make_post(2, likes=1)
    assert most_active([second, first], NOW) is first


def test_expired_post_is_never_most_active():
    expired = make_post(1, likes=5, expires=NOW)
    live = make_post(2)
    assert most_active([expired, live], NOW) is live


@pytest.mark.parametrize(
    "posts",
    [[], [make_post(1, expires=NOW)]],
    ids=["no_posts", "only_expired"],
)
def test_no_live_posts_gives_no_result(posts):
    assert most_active(posts, NOW) is None