from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from app.chat.models import MessageRole
from app.chat.repositories import ChatRepository
from app.chat.services import ChatService
from app.core.database import SessionFactory
from app.users.repositories import UserRepository
from app.users.services import UserService

START_CONVERSATION_DATA = "chat:start"
END_CONVERSATION_PREFIX = "chat:end:"
START_MESSAGE = (
    "سلام {name}! 👋\n"
    "من دانایار هستم؛ دستیار هوشمند آموزش دانشگاه تربیت دبیر شهید رجایی 🎓🤖\n\n"
    "برای شروع، دکمه‌ی زیر را بزنید. 💬"
)
CONVERSATION_STARTED_MESSAGE = "گفت‌وگو شروع شد. 💬 سوالتان را بفرستید."
CONVERSATION_ENDED_MESSAGE = (
    "گفت‌وگوی شما پایان یافت. 🏁 برای شروع گفت‌وگوی تازه، دکمه را بزنید."
)
FIXED_ANSWER = "به سؤال شما پاسخ داده شد. ✅"


def _start_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("💬 شروع گفت‌وگو", callback_data=START_CONVERSATION_DATA)]]
    )


def _end_keyboard(session_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("🏁 پایان گفت‌وگو", callback_data=f"{END_CONVERSATION_PREFIX}{session_id}")]]
    )


def _get_chat_service(session) -> ChatService:
    return ChatService(ChatRepository(session))


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    bale_user = update.effective_user
    message = update.effective_message
    if bale_user is None or message is None:
        return

    with SessionFactory() as session:
        UserService(UserRepository(session)).find_or_create(bale_user)

    name = bale_user.first_name or "دوست عزیز"
    await message.reply_text(
        START_MESSAGE.format(name=name),
        reply_markup=_start_keyboard(),
    )


async def start_conversation_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    bale_user = update.effective_user
    message = update.effective_message
    if query is None or bale_user is None or message is None:
        return

    with SessionFactory() as session:
        user = UserService(UserRepository(session)).find_or_create(bale_user)
        chat_session, created = _get_chat_service(session).start_conversation(user.id)

    if not created:
        await query.answer("گفت‌وگوی فعالی دارید.", show_alert=True)
        return

    await query.answer()
    sent_message = await message.reply_text(
        CONVERSATION_STARTED_MESSAGE,
        reply_markup=_end_keyboard(chat_session.id),
    )
    with SessionFactory() as session:
        _get_chat_service(session).add_message(
            session_id=chat_session.id,
            role=MessageRole.ASSISTANT,
            content=CONVERSATION_STARTED_MESSAGE,
            bale_message_id=sent_message.message_id,
        )


async def user_message_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    bale_user = update.effective_user
    message = update.effective_message
    if bale_user is None or message is None or not message.text:
        return

    with SessionFactory() as session:
        user = UserService(UserRepository(session)).find_or_create(bale_user)
        chat_service = _get_chat_service(session)
        chat_session = chat_service.get_active_conversation(user.id)
        if chat_session is None:
            return
        chat_service.add_message(
            session_id=chat_session.id,
            role=MessageRole.USER,
            content=message.text,
            bale_message_id=message.message_id,
        )

    # TODO: Replace the fixed reply with the RAG response.
    response_text = FIXED_ANSWER
    sent_message = await message.reply_text(
        response_text,
        reply_markup=_end_keyboard(chat_session.id),
    )
    with SessionFactory() as session:
        _get_chat_service(session).add_message(
            session_id=chat_session.id,
            role=MessageRole.ASSISTANT,
            content=response_text,
            bale_message_id=sent_message.message_id,
        )


async def end_conversation_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    bale_user = update.effective_user
    message = update.effective_message
    if query is None or bale_user is None or message is None:
        return

    callback_data = query.data or ""
    try:
        session_id = int(callback_data.removeprefix(END_CONVERSATION_PREFIX))
    except ValueError:
        await query.answer("شناسه‌ی گفت‌وگو معتبر نیست.", show_alert=True)
        return

    with SessionFactory() as session:
        user = UserService(UserRepository(session)).find_or_create(bale_user)
        chat_session = _get_chat_service(session).end_conversation(user.id, session_id)

    if chat_session is None:
        await query.answer("این گفت‌وگو قبلاً پایان یافته است.", show_alert=True)
        return

    await query.answer()
    sent_message = await message.reply_text(
        CONVERSATION_ENDED_MESSAGE,
        reply_markup=_start_keyboard(),
    )
    with SessionFactory() as session:
        _get_chat_service(session).add_message(
            session_id=chat_session.id,
            role=MessageRole.ASSISTANT,
            content=CONVERSATION_ENDED_MESSAGE,
            bale_message_id=sent_message.message_id,
        )
