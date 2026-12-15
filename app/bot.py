from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

from app.chat.handlers import (
    END_CONVERSATION_PREFIX,
    START_CONVERSATION_DATA,
    end_conversation_handler,
    start_conversation_handler,
    start_handler,
    user_message_handler,
)
from app.core.config import BALE_API_BASE_URL, BALE_BOT_TOKEN
from app.core.database import create_db
from app.users.services import BaleService


def create_application() -> Application:
    if not BALE_BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN must be set to start the Bale bot.")

    builder = ApplicationBuilder().token(BALE_BOT_TOKEN)
    if BALE_API_BASE_URL:
        builder = builder.base_url(BALE_API_BASE_URL)
    application = builder.build()
    application.add_handler(CommandHandler("start", start_handler))
    application.add_handler(
        CallbackQueryHandler(
            start_conversation_handler,
            pattern=f"^{START_CONVERSATION_DATA}$",
        )
    )
    application.add_handler(
        CallbackQueryHandler(
            end_conversation_handler,
            pattern=f"^{END_CONVERSATION_PREFIX}\\d+$",
        )
    )
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, user_message_handler)
    )
    return application


def start_bot() -> None:
    create_application().run_polling()


def main() -> None:
    create_db()
    start_bot()


if __name__ == "__main__":
    main()
