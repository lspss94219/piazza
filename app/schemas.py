from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


Topic = Literal["Politics", "Health", "Sport", "Tech"]
Status = Literal["Live", "Expired"]


class PostCreate(BaseModel):
    title: str = Field(max_length=200, pattern=r"\S")
    body: str = Field(max_length=5000, pattern=r"\S")
    topics: list[Topic] = Field(min_length=1)
    expires_at: AwareDatetime

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Cloud computing discussion",
                "body": "What are the advantages of containers?",
                "topics": ["Tech"],
                "expires_at": "2027-06-01T12:00:00Z",
            }
        }
    )


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_id: int
    body: str
    created_at: datetime


class PostOut(BaseModel):
    id: int
    author_id: int
    title: str
    body: str
    topics: list[Topic]
    created_at: datetime
    expires_at: datetime
    status: Status
    likes: int
    dislikes: int
    comments: list[CommentOut]


class ReactionRequest(BaseModel):
    value: Literal["like", "dislike"]


class ReactionOut(BaseModel):
    post_id: int
    likes: int
    dislikes: int


class CommentCreate(BaseModel):
    body: str = Field(max_length=2000, pattern=r"\S")