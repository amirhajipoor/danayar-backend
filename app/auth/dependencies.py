from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from app.auth.security import decode_access_token
from app.core.database import get_session
from app.users.models import User
from app.auth.messages import message

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message("errors.unauthorized"),
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized
    try:
        phone_number = decode_access_token(credentials.credentials)["sub"]
    except ValueError:
        raise unauthorized

    user = session.exec(
        select(User).where(User.phone_number == phone_number)
    ).first()
    if user is None:
        raise unauthorized
    return user
