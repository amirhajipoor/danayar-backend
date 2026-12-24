# Danayar Backend

Danayar Backend includes a FastAPI service and a Bale bot. They are separate applications and can run independently.

## Requirements

- Python and `pip`
- A database supported by SQLAlchemy; SQLite is used by default
- Bale Safir credentials to send OTPs

## Install and run

Create a virtual environment and install the dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set configuration through environment variables or a local `.env` file, apply the database migrations, then start the API:

```bash
alembic upgrade head
uvicorn main:app --reload
```

The API no longer creates or alters tables on startup. Run the tests with:

```bash
pytest
```

Tests should mock external services so they do not send real requests.

## Configuration

| Variable | Purpose |
| --- | --- |
| `APP_NAME` | API name; defaults to `API Service` |
| `APP_VERSION` | API version; defaults to `1.0.0` |
| `APP_KEY` | Secret key used to hash OTPs; required |
| `DATABASE_URL` | Database URL; defaults to `sqlite:///./app.db` |
| `FRONTEND_ORIGIN` | Allowed CORS origin; optional |
| `BALE_ENDPOINT` | Bale Safir API endpoint |
| `BALE_USERNAME` | Bale Safir username |
| `BALE_PASSWORD` | Bale Safir password |
| `BOT_TOKEN` | Bale bot token |
| `BALE_API_BASE_URL` | Bot API base URL; optional |
| `TG_BASE_URL` | Fallback for `BALE_API_BASE_URL`; optional |

Do not commit secrets to Git. Set `APP_KEY` and Bale credentials securely in the runtime environment.

OTPs contain five digits, are stored with a `request_id` for each phone number, and expire after two minutes. The stored OTP is an HMAC derived from the phone number and `APP_KEY`. Verify a code with `POST /auth/verify`; the response includes a 24-hour HS256 bearer token signed with `APP_KEY`. Protected routes can use `get_current_user` from `app.auth.dependencies` to validate the token and load its user by phone number. The user must already exist in the `users` table with that phone number.

## Database

Alembic manages the schema. `alembic/env.py` reads `DATABASE_URL` (falling back to `app.core.config`) and uses `SQLModel.metadata` as the target for autogenerate. Migrations live in `migrations/versions/`.

Apply migrations as a separate deployment step before starting the API or the bot:

```bash
alembic upgrade head
```

Create a new revision after changing SQLModel models:

```bash
alembic revision --autogenerate -m "describe change"
```
also list new models in `migrations/env.py`

Review the generated migration before committing it. For an existing database created by the old startup `create_db()` path, make sure its schema matches the models and then mark it as current once with `alembic stamp head` instead of running the initial migration.

## Project structure

- `main.py`: creates the FastAPI app, configures CORS, and registers API routes
- `alembic.ini`, `migrations/`: Alembic configuration and versioned schema migrations
- `app/bot.py`: bot entry point and chat handler registration
- `app/core/`: shared configuration, database engine, and session setup
- `app/auth/`: OTP delivery, security, and challenge persistence
- `app/chat/`: chat logic, models, and handlers
- `app/users/`: Bale user models and services
- `tests/`: pytest tests

## Bot startup status

The intended bot entry point is `app/bot.py`. Currently, it imports `BALE_API_BASE_URL` and `BALE_BOT_TOKEN` from `app.core.config`, but that module only defines a `config` dictionary. This configuration mismatch must be fixed before the bot can start.
