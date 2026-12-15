from datetime import datetime, timedelta, timezone
from sqlmodel import Field, SQLModel
from uuid import uuid4

class OTP(SQLModel, table=True):
    __tablename__ = "otps"

    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(min_length=4, max_length=6)
    phone_number: str = Field(min_length=10, max_length=11, index=True)
    request_id: str = Field(default_factory=lambda: str(uuid4()), index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(minutes=2)
    )
    failed_attempts: int = Field(default=0)
