from app.chat.models import ChatMessage, ChatSession, MessageRole
from app.chat.repositories import ChatRepository


class ChatService:
    def __init__(self, chat_repository: ChatRepository):
        self.chat_repository = chat_repository

    def start_conversation(self, user_id: int) -> tuple[ChatSession, bool]:
        active_session = self.chat_repository.find_active_for_user(user_id)
        if active_session is not None:
            return active_session, False
        return self.chat_repository.create_session(user_id), True

    def get_active_conversation(self, user_id: int) -> ChatSession | None:
        return self.chat_repository.find_active_for_user(user_id)

    def add_message(
        self,
        session_id: int,
        role: MessageRole,
        content: str,
        bale_message_id: int | None = None,
    ) -> ChatMessage:
        return self.chat_repository.add_message(
            session_id=session_id,
            role=role,
            content=content,
            bale_message_id=bale_message_id,
        )

    def end_conversation(self, user_id: int, session_id: int) -> ChatSession | None:
        return self.chat_repository.end_session(user_id, session_id)
