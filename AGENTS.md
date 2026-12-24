# Project guide

## Structure

- `main.py` creates the FastAPI app and initializes the database at startup.
- `app/bot.py` runs the Bale bot as a separate process.
- `app/core/` contains shared configuration and database setup.
- Each feature package owns its routes, services, repositories, models, and messages where needed.
- `tests/` contains pytest tests; external services should be mocked.

## Rules

- Keep comments out of new code unless needed to preserve existing comments.
- Keep user-facing messages in the relevant `messages.py` and return stable message keys where practical.
- Keep HTTP handling in routes and database access in repositories.
- Never log OTP values, credentials, or authentication tokens.
- Keep secrets out of source control.
- Write proper tests, or update them, after completing a task when testing needed.
- Create a new alembic revision after changing SQLModel models using `alembic revision --autogenerate -m "describe change"` and list new models in `migrations/env.py`