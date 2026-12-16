from datetime import datetime

from sqlalchemy import delete, update
from sqlmodel import Session, select

from app.auth.models import OTP


class OTPRepository:
    MAX_FAILED_ATTEMPTS = 5

    def __init__(self, session: Session):
        self.session = session

    def get_challenge(self, phone_number: str, request_id: str) -> OTP | None:
        statement = (
            select(OTP)
            .where(OTP.phone_number == phone_number)
            .where(OTP.request_id == request_id)
        )
        return self.session.exec(statement).first()

    def replace_for_phone(self, otp: OTP) -> None:
        self.session.exec(delete(OTP).where(OTP.phone_number == otp.phone_number))
        self.session.add(otp)
        self.session.commit()

    def consume(self, otp: OTP, now: datetime) -> bool:
        statement = delete(OTP).where(
            OTP.id == otp.id,
            OTP.hashed_code == otp.hashed_code,
            OTP.expires_at > now,
        )
        result = self.session.exec(statement)
        self.session.commit()
        return result.rowcount == 1

    def record_failure(self, otp: OTP) -> None:
        next_attempt = otp.failed_attempts + 1
        statement = (
            update(OTP)
            .where(OTP.id == otp.id)
            .values(failed_attempts=OTP.failed_attempts + 1)
        )
        self.session.exec(statement)
        self.session.commit()
        if next_attempt >= self.MAX_FAILED_ATTEMPTS:
            self.session.exec(delete(OTP).where(OTP.id == otp.id))
            self.session.commit()

    def remove_for_phone(self, phone_number: str) -> None:
        self.session.exec(delete(OTP).where(OTP.phone_number == phone_number))
        self.session.commit()
