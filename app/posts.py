from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import get_now
from app.database import get_db
from app.models import Post, PostTopic, User
from app.rules import post_status
from app.schemas import PostCreate, PostOut, Status, Topic
from app.security import get_current_user

router = APIRouter(
    prefix="/posts",
    tags=["posts"],
    dependencies=[Depends(get_current_user)],
    responses={401: {"description": "Missing, invalid or expired token"}},
)


def to_post_out(post: Post, now: datetime) -> PostOut:
    values = [reaction.value for reaction in post.reactions]
    return PostOut(
        id=post.id,
        author_id=post.author_id,
        title=post.title,
        body=post.body,
        topics=[t.topic for t in post.topics],
        created_at=post.created_at,
        expires_at=post.expires_at,
        status=post_status(post.expires_at, now),
        likes=values.count("like"),
        dislikes=values.count("dislike"),
        comments=post.comments,
    )


@router.post("", status_code=201, response_model=PostOut)
def create_post(
    data: PostCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    if data.expires_at <= now:
        raise HTTPException(422, "expires_at must be in the future")
    post = Post(
        author_id=user.id,
        title=data.title,
        body=data.body,
        created_at=now,
        expires_at=data.expires_at,
        topics=[PostTopic(topic=t) for t in dict.fromkeys(data.topics)],
    )
    db.add(post)
    db.commit()
    return to_post_out(post, now)


@router.get("", response_model=list[PostOut])
def list_posts(
    topic: Topic | None = None,
    status: Status | None = None,
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    query = select(Post).order_by(Post.id)
    if topic:
        query = query.where(Post.topics.any(PostTopic.topic == topic))
    posts = [to_post_out(post, now) for post in db.scalars(query)]
    return [p for p in posts if status is None or p.status == status]


@router.get(
    "/{post_id}",
    response_model=PostOut,
    responses={404: {"description": "Post not found"}},
)
def get_post(
    post_id: int = Path(ge=1, le=2**63 - 1),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(404, "Post not found")
    return to_post_out(post, now)