# Project guide

## Architecture

- `main.py` creates the FastAPI application, initializes database tables, registers middleware and exception handlers, and mounts API routers.
- `app/core/` contains shared configuration, SQLModel database setup, and request logging.
- `app/auth/` owns phone OTP flows, Bale delivery, OTP persistence, authentication messages, and access-token creation.
- `app/users/` owns Bale user data and user persistence.
- `app/chat/` owns chat sessions, messages, and their handlers/services/repositories.
- `app/bot.py` starts the Bale bot and wires chat handlers; it is separate from the HTTP application.
- `app/*/routes.py` defines HTTP endpoints, `services.py` holds use-case logic, `repositories.py` handles persistence, and `models.py` defines SQLModel tables.

## Working rules

- Keep code comments out of new or edited code unless the user already wrote those comments and they need to remain.
- Keep user-facing text in the relevant `messages.py` module and return stable message keys for localization.
- OTP verification is scoped by the `request_id` returned from `/auth/send-otp`; failed attempts are counted per challenge.
- Every `/users` route requires a valid bearer token mapped by `User.phone_number` to a user whose `is_super_admin` flag is true.
- Do not put secrets in source control. Authentication tokens require `JWT_SECRET_KEY` from the environment.
- Preserve the existing service and repository boundaries; keep HTTP concerns in routes and database operations in repositories where practical.
- Keep OTP values and credentials out of logs and error responses.
