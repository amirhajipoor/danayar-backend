import hashlib
import hmac
import secrets
import base64
import json
import time
from app.core.config import config

app_key = config["app"]["key"].strip()

if not app_key:
    raise RuntimeError("App key must be set")


def generate_otp() -> str:
    return str(10_000 + secrets.randbelow(90_000))


def hash_otp(otp: str, phone_number: str) -> str:
    payload = f"{phone_number}:{otp}".encode("utf-8")
    return hmac.new(
        app_key.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()


def verify_otp(provided_otp: str, phone_number: str, stored_hash: str) -> bool:
    computed_hash = hash_otp(provided_otp, phone_number)
    return hmac.compare_digest(computed_hash, stored_hash)


def create_access_token(subject: str, expires_in: int = 60 * 60 * 24) -> str:
    def encode_segment(value: dict) -> str:
        encoded = base64.urlsafe_b64encode(
            json.dumps(value, separators=(",", ":")).encode("utf-8")
        ).rstrip(b"=")
        return encoded.decode("ascii")

    header = encode_segment({"alg": "HS256", "typ": "JWT"})
    payload = encode_segment({"sub": subject, "iat": int(time.time()), "exp": int(time.time()) + expires_in})
    signing_input = f"{header}.{payload}".encode("ascii")
    signature = hmac.new(app_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{base64.urlsafe_b64encode(signature).rstrip(b'=').decode('ascii')}"


def decode_access_token(token: str) -> dict:
    try:
        header, payload, signature = token.split(".")
        signing_input = f"{header}.{payload}".encode("ascii")
        expected = hmac.new(app_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
        provided = base64.urlsafe_b64decode(signature + "=" * (-len(signature) % 4))
        if not hmac.compare_digest(expected, provided):
            raise ValueError("Invalid token signature")

        def decode_segment(segment: str) -> dict:
            raw = base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))
            return json.loads(raw)

        token_header = decode_segment(header)
        claims = decode_segment(payload)
        if token_header != {"alg": "HS256", "typ": "JWT"}:
            raise ValueError("Unsupported token algorithm")
        if not isinstance(claims.get("sub"), str) or claims.get("exp", 0) <= int(time.time()):
            raise ValueError("Expired or invalid token")
        return claims
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as error:
        raise ValueError("Invalid access token") from error
