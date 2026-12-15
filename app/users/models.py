from datetime import datetime, timezone
from typing import TYPE_CHECKING
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import BigInteger, Column

if TYPE_CHECKING:
    from app.chat.models import ChatSession


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    first_name: str | None = Field(default=None, max_length=512)
    last_name: str | None = Field(default=None, max_length=512)
    username: str | None = Field(default=None, max_length=512, index=True)
    phone_number: str | None = Field(
        default=None, max_length=11, index=True, unique=True
    )
    language_code: str | None = Field(default=None, max_length=10)
    bale_user_id: int = Field(
        sa_column=Column(
            "bale_chat_id", BigInteger, index=True, unique=True, nullable=False
        )
    )
    is_admin: bool = Field(default=False)
    is_super_admin: bool = Field(default=False)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    chat_sessions: list["ChatSession"] = Relationship(back_populates="user")
