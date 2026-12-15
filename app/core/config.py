import os
from dotenv import load_dotenv

load_dotenv()

config = {
    "app": {
        "name": os.getenv("APP_NAME", "API Service"),
        "env": os.getenv("APP_ENV", "local"),
        "version": os.getenv("APP_VERSION", "1.0.0")
    },

    "database": {
        "url": os.getenv("DATABASE_URL", "sqlite:///./app.db")
    },

    "services": {
        "bale": {
            "token": os.getenv("BOT_TOKEN"),
            "base_url": os.getenv("BALE_API_BASE_URL") or os.getenv("TG_BASE_URL")
        }
    }
}
