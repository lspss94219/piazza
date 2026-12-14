from collections.abc import Iterable
from datetime import datetime

from app.models import Post, Reaction


def post_status(expires_at: datetime, now: datetime) -> str:
    return "Expired" if now >= expires_at else "Live"


def count_reactions(post: Post) -> tuple[int, int]:
    values = [reaction.value for reaction in post.reactions]
    return values.count("like"), values.count("dislike")


def set_reaction(post: Post, user_id: int, value: str) -> None:
    """One reaction per user: replace the old one instead of adding."""
    for reaction in post.reactions:
        if reaction.user_id == user_id:
            reaction.value = value
            return
    post.reactions.append(Reaction(user_id=user_id, value=value))


def most_active(posts: Iterable[Post], now: datetime) -> Post | None:
    """Most reactions, then newest, then lowest id. Only live posts count."""
    live = [p for p in posts if post_status(p.expires_at, now) == "Live"]
    return max(
        live,
        key=lambda p: (sum(count_reactions(p)), p.created_at, -p.id),
        default=None,
    )