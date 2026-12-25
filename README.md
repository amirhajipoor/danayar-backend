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

## Document indexing worker

After applying migrations, set `OPENAI_API_KEY` and start the worker as a separate process
alongside the API:

```bash
python -m app.rag.worker
```

Run one worker per deployment with the same `DATABASE_URL` as the API. With SQLite,
both processes must use the same database file. For local Qdrant, keep `QDRANT_PATH` on persistent disk;
the worker holds the embedded Qdrant storage lock while running. Supervise the worker
so it restarts after unexpected exits. Pending jobs survive restarts, and the worker
requeues interrupted jobs on startup. Indexing errors mark the document as failed.
If another process needs to query vectors directly, switch to a shared Qdrant server.

`POST /rag/documents` validates and converts the upload, then returns `202 Accepted`
and the URL to poll in the `Location` header. `GET /rag/documents/{document_id}` returns
the current status and chunk count, plus an error key if indexing failed.

## Planned production deployment

Run the API and indexing worker as separate Docker Compose services built from the
same application image. Run `alembic upgrade head` once per release before starting
either service, and point both at the same PostgreSQL database via `DATABASE_URL`.

| Service | Role |
| --- | --- |
| API | Run `uvicorn main:app --host 0.0.0.0`. Accept uploads and report indexing status. Connect to Qdrant once retrieval is implemented. |
| Worker | Run `python -m app.rag.worker`. Read pending jobs from PostgreSQL and write embeddings to Qdrant. Keep one replica: startup recovery requeues jobs marked as processing. |
| Qdrant | Run a standalone server on a private network or use a managed Qdrant cluster with restricted access. The application connects over the network. |

For an initial deployment on one host, use a dedicated persistent volume mounted
at `/qdrant/storage` for the Qdrant service. The volume lives outside the Git checkout
and survives container replacement. Keep Qdrant ports off the public internet.
Use TLS and API keys supplied through runtime secrets. Schedule Qdrant snapshots,
store them off the host, and test restoring them. Choose managed Qdrant if the
team wants the provider to handle infrastructure operations and university data
hosting requirements allow it.

Set `QDRANT_URL` to the server's HTTPS endpoint and supply `QDRANT_API_KEY` through
runtime secrets. When the URL is set, the worker ignores `QDRANT_PATH`. Leave the
URL blank to use embedded Qdrant for local development. Switching servers does
not transfer existing vectors or enqueue documents already marked as indexed.
Reindex those documents from the application database before switching retrieval
to the new server. The embedded `data/qdrant/` directory stays local.

## Configuration

| Variable | Purpose |
| --- | --- |
| `APP_NAME` | API name; defaults to `API Service` |
| `APP_VERSION` | API version; defaults to `1.0.0` |
| `APP_KEY` | Secret key used to hash OTPs; required |
| `DATABASE_URL` | Database URL; defaults to `sqlite:///./app.db` |
| `QDRANT_URL` | Remote Qdrant endpoint; blank enables embedded storage |
| `QDRANT_API_KEY` | Runtime secret for authenticating to a remote Qdrant server, when required |
| `QDRANT_PATH` | Embedded storage path; defaults to `./data/qdrant` |
| `QDRANT_COLLECTION_NAME` | Collection name in either mode; defaults to `documents` |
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
