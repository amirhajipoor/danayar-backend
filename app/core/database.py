from sqlalchemy.engine import make_url
from sqlalchemy import inspect, text
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel, Session, create_engine

from app.core.config import config
from app.chat.models import ChatSession, ChatMessage
from app.users.models import User
from app.auth.models import OTP

database_url = make_url(config["database"]["url"])
connect_args = (
    {"check_same_thread": False}
    if database_url.get_backend_name() == "sqlite"
    else {}
)

engine = create_engine(config["database"]["url"], connect_args=connect_args)
SessionFactory = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


def get_session():
    with SessionFactory() as session:
        yield session


def create_db() -> None:
    SQLModel.metadata.create_all(engine)
    inspector = inspect(engine)
    otp_columns = {column["name"] for column in inspector.get_columns("otps")}
    user_columns = {column["name"] for column in inspector.get_columns("users")}
    user_indexes = {index["name"] for index in inspector.get_indexes("users")}
    with engine.begin() as connection:
        if "failed_attempts" not in otp_columns:
            connection.execute(
                text("ALTER TABLE otps ADD COLUMN failed_attempts INTEGER NOT NULL DEFAULT 0")
            )
        if "phone_number" not in user_columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN phone_number VARCHAR(11)"))
        if "ix_users_phone_number" not in user_indexes:
            connection.execute(
                text("CREATE UNIQUE INDEX ix_users_phone_number ON users (phone_number)")
            )
