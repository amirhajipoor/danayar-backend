import os
from dotenv import load_dotenv

load_dotenv()

config = {
    "app": {
        "name": os.getenv("APP_NAME", "API Service"),
        "key": os.getenv("APP_KEY", ""),
        "version": os.getenv("APP_VERSION", "1.0.0"),
    },
    "database": {"url": os.getenv("DATABASE_URL", "sqlite:///./app.db")},
    "services": {
        "bale": {
            "bot_api": {
                "token": os.getenv("BOT_TOKEN"),
                "base_url": os.getenv("BALE_API_BASE_URL") or os.getenv("TG_BASE_URL"),
            },
            "safir": {
                "endpoint": os.getenv("BALE_ENDPOINT"),
                "username": os.getenv("BALE_USERNAME"),
                "password": os.getenv("BALE_PASSWORD"),
            },
        }
    },
}
