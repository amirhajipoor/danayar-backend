from datetime import datetime, timezone

from sqlmodel import Session, select

from app.chat.models import ChatMessage, ChatSession, MessageRole


class ChatRepository:
    def __init__(self, session: Session):
        self.session = session

    def find_active_for_user(self, user_id: int) -> ChatSession | None:
        statement = select(ChatSession).where(
            ChatSession.user_id == user_id,
            ChatSession.is_active.is_(True),
        )
        return self.session.exec(statement).first()

    def create_session(self, user_id: int) -> ChatSession:
        chat_session = ChatSession(user_id=user_id)
        self.session.add(chat_session)
        self.session.commit()
        self.session.refresh(chat_session)
        return chat_session

    def add_message(
        self,
        *,
        session_id: int,
        role: MessageRole,
        content: str,
        bale_message_id: int | None = None,
    ) -> ChatMessage:
        chat_message = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            bale_message_id=bale_message_id,
        )
        self.session.add(chat_message)
        self.session.commit()
        self.session.refresh(chat_message)

        chat_session = self.session.get(ChatSession, session_id)
        if chat_session is not None:
            chat_session.updated_at = datetime.now(timezone.utc)
            self.session.add(chat_session)
            self.session.commit()

        return chat_message

    def end_session(self, user_id: int, session_id: int) -> ChatSession | None:
        statement = select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
            ChatSession.is_active.is_(True),
        )
        chat_session = self.session.exec(statement).first()
        if chat_session is None:
            return None

        chat_session.is_active = False
        chat_session.updated_at = datetime.now(timezone.utc)
        self.session.add(chat_session)
        self.session.commit()
        self.session.refresh(chat_session)
        return chat_session
