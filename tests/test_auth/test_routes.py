import asyncio
import pytest
import requests
from fastapi import HTTPException
from sqlmodel import col, select
from app.auth.models import OTP
from app.auth.routes import send_otp, verify_otp
from app.auth.schemas import SendOTPRequest, VerifyOTPRequest
from app.auth.security import decode_access_token, hash_otp
from app.auth.services import (
    AuthService,
    BaleSafirService,
    BaleUserNotFoundException,
)


def test_send_otp(session, monkeypatch):
    sent = []

    def mock_send_otp(self, phone_number, otp):
        sent.append((phone_number, otp))
        return {}

    monkeypatch.setattr(BaleSafirService, "send_otp", mock_send_otp)
    payload = SendOTPRequest(phone_number="09118320936")
    result = asyncio.run(send_otp(payload, session))
    assert "request_id" in result

    statement = (
        select(OTP)
        .where(
            OTP.request_id == result["request_id"],
            OTP.phone_number == payload.phone_number,
        )
        .order_by(col(OTP.id).desc())
        .limit(1)
    )
    otp = session.exec(statement).first()

    assert otp is not None
    assert otp.hashed_code
    assert len(sent) == 1
    assert sent[0][0] == payload.phone_number
    assert 10_000 <= sent[0][1] <= 99_999


def test_verify_otp_returns_signed_access_token(session):
    challenge = OTP(
        phone_number="09118320936",
        hashed_code=hash_otp("12345", "09118320936"),
    )
    session.add(challenge)
    session.commit()

    response = asyncio.run(
        verify_otp(
            VerifyOTPRequest(
                phone_number=challenge.phone_number,
                request_id=challenge.request_id,
                code="12345",
            ),
            session,
        )
    )

    assert response["token_type"] == "bearer"
    assert decode_access_token(response["access_token"])["sub"] == challenge.phone_number
    assert session.get(OTP, challenge.id) is None


def test_send_otp_maps_bale_user_not_found(monkeypatch, session):
    def fail_send_otp(self, phone_number):
        raise BaleUserNotFoundException

    monkeypatch.setattr(AuthService, "send_otp", fail_send_otp)
    payload = SendOTPRequest(phone_number="09118320936")

    with pytest.raises(HTTPException) as error:
        asyncio.run(send_otp(payload, session))

    assert error.value.status_code == 404


def test_send_otp_maps_upstream_rate_limit(monkeypatch, session):
    response = requests.Response()
    response.status_code = 429

    def fail_send_otp(self, phone_number):
        raise requests.HTTPError(response=response)

    monkeypatch.setattr(AuthService, "send_otp", fail_send_otp)
    payload = SendOTPRequest(phone_number="09118320936")

    with pytest.raises(HTTPException) as error:
        asyncio.run(send_otp(payload, session))

    assert error.value.status_code == 429
