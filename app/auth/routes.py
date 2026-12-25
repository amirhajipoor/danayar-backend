import logging

from fastapi.routing import APIRouter
from fastapi import Depends, HTTPException, status
import requests
from app.core.database import get_session
from app.auth.schemas import (
    SendOTPRequest,
    SendOTPResponse,
    VerifyOTPRequest,
    VerifyOTPResponse,
)
from sqlmodel import Session
from app.auth.services import (
    AuthService,
    BaleUserNotFoundException,
    InvalidOTPError,
)
from app.auth.messages import message as auth_message
from app.core.message import message as core_message

auth_router = APIRouter(prefix="/auth", tags=["Auth"])
logger = logging.getLogger(__name__)


@auth_router.post("/send-otp", response_model=SendOTPResponse)
async def send_otp(data: SendOTPRequest, session: Session = Depends(get_session)):
    try:
        result = AuthService(session).send_otp(data.phone_number)
        return {"message": auth_message("otp.sent"), "request_id": result["request_id"]}
    except BaleUserNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=auth_message("otp.user_not_found"),
        )
    except requests.exceptions.RequestException as error:
        upstream_status = error.response.status_code if error.response is not None else None
        logger.warning(
            "Bale OTP request failed (upstream_status=%s, error_type=%s)",
            upstream_status,
            type(error).__name__,
        )
        raise HTTPException(
            status_code=(
                status.HTTP_429_TOO_MANY_REQUESTS
                if upstream_status == status.HTTP_429_TOO_MANY_REQUESTS
                else status.HTTP_502_BAD_GATEWAY
            ),
            detail=auth_message("otp.send_failed"),
        )
    except Exception:
        logger.exception("Unexpected failure while sending OTP")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=core_message("errors.server_error"),
        )


@auth_router.post("/verify", response_model=VerifyOTPResponse)
async def verify_otp(data: VerifyOTPRequest, session: Session = Depends(get_session)):
    try:
        access_token = AuthService(session).verify_otp(
            data.phone_number, data.request_id, data.code
        )
    except InvalidOTPError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="کد تایید نامعتبر یا منقضی شده است",
        )
    return {"access_token": access_token, "token_type": "bearer"}
