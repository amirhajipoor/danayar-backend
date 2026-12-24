from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, create_engine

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
