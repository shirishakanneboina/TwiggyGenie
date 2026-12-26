
import os
import json
import time
import hmac
import hashlib
import base64

from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("TOKEN_SECRET")

if not SECRET_KEY:
    raise RuntimeError(
        "TOKEN_SECRET is missing. Add it to your .env file."
    )

TOKEN_EXPIRE_HOURS = 12


def encode_data(data: dict) -> str:
    json_data = json.dumps(data, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(json_data).decode().rstrip("=")


def decode_data(value: str) -> dict:
    padding = "=" * (-len(value) % 4)
    decoded = base64.urlsafe_b64decode(value + padding)
    return json.loads(decoded)


def create_access_token(user_id: int) -> str:
    payload = {
        "sub": user_id,
        "exp": int(time.time()) + TOKEN_EXPIRE_HOURS * 3600
    }

    encoded_payload = encode_data(payload)

    signature = hmac.new(
        SECRET_KEY.encode(),
        encoded_payload.encode(),
        hashlib.sha256
    ).digest()

    encoded_signature = base64.urlsafe_b64encode(
        signature
    ).decode().rstrip("=")

    return encoded_payload + "." + encoded_signature


def verify_access_token(token: str):
    try:
        encoded_payload, supplied_signature = token.split(".")

        expected_signature = hmac.new(
            SECRET_KEY.encode(),
            encoded_payload.encode(),
            hashlib.sha256
        ).digest()

        expected_signature = base64.urlsafe_b64encode(
            expected_signature
        ).decode().rstrip("=")

        if not hmac.compare_digest(
            supplied_signature,
            expected_signature
        ):
            return None

        payload = decode_data(encoded_payload)

        if int(payload["exp"]) <= int(time.time()):
            return None

        return int(payload["sub"])

    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None
