import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

from app.chat.models import ChatSession, ChatMessage
from app.users.models import User
from app.auth.models import OTP
from app.rag.models import Document, QueryLog

TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    SQLModel.metadata.create_all(test_engine)
    yield
    SQLModel.metadata.drop_all(test_engine)


@pytest.fixture(scope="function")
def session():
    connection = test_engine.connect()
    transaction = connection.begin()
    db_session = Session(bind=connection, expire_on_commit=False)

    try:
        yield db_session
    finally:
        db_session.close()
        transaction.rollback()
        connection.close()


