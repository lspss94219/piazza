from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import get_now
from app.database import get_db
from app.models import Comment, Post, PostTopic, User
from app.rules import count_reactions, most_active, post_status, set_reaction
from app.schemas import (
    CommentCreate,
    CommentOut,
    PostCreate,
    PostOut,
    ReactionOut,
    ReactionRequest,
    Status,
    Topic,
)
from app.security import get_current_user

AUTH_ERROR = {401: {"description": "Missing, invalid or expired token"}}
NOT_FOUND = {404: {"description": "Post not found"}}
EXPIRED = {409: {"description": "Post has expired"}}

router = APIRouter(
    prefix="/posts",
    tags=["posts"],
    dependencies=[Depends(get_current_user)],
    responses=AUTH_ERROR,
)
topics_router = APIRouter(
    prefix="/topics",
    tags=["topics"],
    dependencies=[Depends(get_current_user)],
    responses=AUTH_ERROR,
)

PostId = Path(ge=1, le=2**63 - 1)


def to_post_out(post: Post, now: datetime) -> PostOut:
    likes, dislikes = count_reactions(post)
    return PostOut(
        id=post.id,
        author_id=post.author_id,
        title=post.title,
        body=post.body,
        topics=[t.topic for t in post.topics],
        created_at=post.created_at,
        expires_at=post.expires_at,
        status=post_status(post.expires_at, now),
        likes=likes,
        dislikes=dislikes,
        comments=post.comments,
    )


def find_post(db: Session, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(404, "Post not found")
    return post


def find_live_post(db: Session, post_id: int, now: datetime) -> Post:
    post = find_post(db, post_id)
    if post_status(post.expires_at, now) == "Expired":
        raise HTTPException(409, "Post has expired")
    return post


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


@router.get("/{post_id}", response_model=PostOut, responses=NOT_FOUND)
def get_post(
    post_id: int = PostId,
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    return to_post_out(find_post(db, post_id), now)


@router.put(
    "/{post_id}/reaction",
    response_model=ReactionOut,
    responses={
        403: {"description": "Authors cannot react to their own post"},
        **NOT_FOUND,
        **EXPIRED,
    },
)
def react(
    data: ReactionRequest,
    post_id: int = PostId,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    post = find_live_post(db, post_id, now)
    if post.author_id == user.id:
        raise HTTPException(403, "Authors cannot react to their own post")
    set_reaction(post, user.id, data.value)
    db.commit()
    likes, dislikes = count_reactions(post)
    return ReactionOut(post_id=post.id, likes=likes, dislikes=dislikes)


@router.post(
    "/{post_id}/comments",
    status_code=201,
    response_model=CommentOut,
    responses={**NOT_FOUND, **EXPIRED},
)
def add_comment(
    data: CommentCreate,
    post_id: int = PostId,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    post = find_live_post(db, post_id, now)
    comment = Comment(
        post_id=post.id, author_id=user.id, body=data.body, created_at=now
    )
    db.add(comment)
    db.commit()
    return comment


@topics_router.get("/{topic}/most-active", response_model=list[PostOut])
def get_most_active(
    topic: Topic,
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    query = select(Post).where(Post.topics.any(PostTopic.topic == topic))
    post = most_active(db.scalars(query), now)
    return [] if post is None else [to_post_out(post, now)]