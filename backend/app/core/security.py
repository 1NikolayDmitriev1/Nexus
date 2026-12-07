from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.config import settings

_hasher = PasswordHasher()
ALGORITHM = "HS256"


def hash_password(plain: str) -> str:
    return _hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, plain)
    except VerifyMismatchError, InvalidHashError:
        return False


def create_access_token(
    user_id: str,
    expires_delta: timedelta = timedelta(minutes=15),
) -> str:

    expire = datetime.now(UTC) + expires_delta
    payload = {"sub": user_id, "exp": expire}
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)
    return token


def decode_access_token(token: str) -> str:
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[ALGORITHM],
        options={"require": ["exp", "sub"]},
    )
    return payload["sub"]
