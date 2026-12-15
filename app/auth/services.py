import os
from dotenv import load_dotenv
import requests
from typing import Optional, Any, Dict
import threading
import logging
from datetime import datetime, timedelta, timezone
from secrets import randbelow
from app.auth.models import OTP
from app.auth.repositories import OTPRepository
from app.auth.tokens import create_access_token
from app.core.database import SessionFactory

load_dotenv()

class BaleUserNotFoundException(Exception):
    pass


class InvalidOTPError(Exception):
    pass

class BaleService:
    CACHE_TTL = 60 * 12

    def __init__(
        self,
        endpoint: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ):
        self.endpoint = endpoint or os.getenv("BALE_ENDPOINT", "").strip()
        self.username = username or os.getenv("BALE_USERNAME", "").strip()
        self.password = password or os.getenv("BALE_PASSWORD", "").strip()

        self._token_cache: Dict[str, Any] = {}
        self._cache_time: Optional[datetime] = None
        self._lock = threading.Lock()
        self.logger = logging.getLogger(__name__)

        self._ensure_credentials_exist()

    def _ensure_credentials_exist(self) -> None:
        if not all([self.endpoint, self.username, self.password]):
            raise ValueError("missing bale service credentials in config")

    def _authenticate(self) -> str:
        with self._lock:
            if self._token_cache and self._cache_time:
                elapsed = (datetime.now() - self._cache_time).total_seconds()
                if elapsed < self.CACHE_TTL:
                    return self._token_cache.get("access_token", "")

        token = self._get_token()

        with self._lock:
            self._token_cache = {"access_token": token}
            self._cache_time = datetime.now()

        return token

    def send_otp(self, phone_number: str, otp: int) -> Dict[str, Any]:
        token = self._authenticate()

        payload = {
            "phone": self._convert_phone_number(phone_number),
            "otp": otp,
        }

        try:
            response = requests.post(
                f"{self.endpoint}/send_otp",
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json",
                },
                timeout=10,
            )
            response.raise_for_status()
            # A successful send can legitimately have an empty/non-JSON body.
            try:
                result = response.json()
            except requests.exceptions.JSONDecodeError:
                result = {}
            self.logger.info("Bale accepted OTP request status=%s", response.status_code)
            return result

        except requests.exceptions.RequestException as error:
            if hasattr(error, "response") and error.response is not None:
                try:
                    result = error.response.json()
                    if result.get("type") == 3 and result.get("code") == 17:
                        raise BaleUserNotFoundException("User not found") from error
                except (ValueError, KeyError):
                    pass

            self.logger.error(f"Bale send otp failed: {error}")
            raise

    @staticmethod
    def _convert_phone_number(phone_number: str) -> str:
        return "98" + phone_number.lstrip("0")

    def _get_token(self) -> str:
        payload = {
            "grant_type": "client_credentials",
            "client_id": self.username,
            "client_secret": self.password,
            "scope": "read",
        }

        try:
            response = requests.post(
                f"{self.endpoint}/auth/token",
                data=payload,
                headers={"Accept": "application/json"},
                timeout=10,
            )
            response.raise_for_status()
            return response.json()["access_token"]

        except requests.exceptions.RequestException as error:
            response_data = None
            if hasattr(error, "response") and error.response is not None:
                try:
                    response_data = error.response.json()
                except (ValueError, KeyError):
                    pass

            self.logger.error(
                f"Bale get token failed: {error}", extra={"response": response_data}
            )
            raise


class AuthService:
    OTP_TTL = timedelta(minutes=2)

    def __init__(self, bale_service: Optional[BaleService] = None):
        self.bale_service = bale_service or BaleService()

    def send_otp(self, phone_number: str):
        otp = str(100_000 + randbelow(900_000))
        result = self.bale_service.send_otp(phone_number, int(otp))
        expires_at = datetime.now(timezone.utc) + self.OTP_TTL
        challenge = OTP(phone_number=phone_number, code=otp, expires_at=expires_at)
        with SessionFactory() as session:
            OTPRepository(session).replace_for_phone(challenge)
        return {
            "provider_result": result,
            "request_id": challenge.request_id,
            "expires_at": expires_at.isoformat(),
        }

    def verify_otp(self, phone_number: str, request_id: str, code: str):
        now = datetime.now(timezone.utc)
        with SessionFactory() as session:
            repository = OTPRepository(session)
            otp = repository.get_challenge(phone_number, request_id)
            if otp is None:
                raise InvalidOTPError

            expires_at = otp.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if expires_at <= now:
                repository.remove_for_phone(phone_number)
                raise InvalidOTPError

            if otp.code != code:
                repository.record_failure(otp)
                raise InvalidOTPError

            token = create_access_token(phone_number)
            if not repository.consume(otp, now):
                raise InvalidOTPError
            return token
