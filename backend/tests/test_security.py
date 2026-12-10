from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_plain_password():
    hashed = hash_password("qwerty123")
    assert hashed != "qwerty123"


def test_verify_password():
    hashed = hash_password("qwerty123")
    assert verify_password("qwerty123", hashed) is True
    assert verify_password("wrong-pass", hashed) is False


def test_same_password_gives_different_hashes():
    hashed_one = hash_password("qwerty123")
    hashed_two = hash_password("qwerty123")
    assert hashed_one != hashed_two
    assert verify_password("qwerty123", hashed_one) is True
    assert verify_password("qwerty123", hashed_two) is True


def test_verify_returns_false_for_garbage_hash():
    assert verify_password("qwerty123", "abc") is False


def test_token_roundtrip():
    token = create_access_token("42")
    assert decode_access_token(token) == "42"


def test_token_with_wrong_signature_is_rejected():
    fake = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) + timedelta(minutes=5)},
        "attacker-key-that-is-at-least-32-bytes",
        algorithm="HS256",
    )
    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(fake)


def test_expired_token_is_rejected():
    token = create_access_token("42", expires_delta=timedelta(seconds=-1))
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_token_payload_contains_only_sub_and_exp():
    token = create_access_token("42")
    payload = jwt.decode(token, options={"verify_signature": False})
    assert set(payload) == {"sub", "exp"}


def test_token_without_exp_is_rejected():
    token = jwt.encode(payload={"sub": "42"}, key=settings.jwt_secret_key)
    with pytest.raises(jwt.MissingRequiredClaimError):
        decode_access_token(token)
