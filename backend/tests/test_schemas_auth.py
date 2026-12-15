import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.models.user import User
from app.schemas.auth import RegisterRequest, UserResponse


def test_user_response_never_contains_password_hash():
    user = User(
        id=uuid.uuid4(),
        email="test_user@test.com",
        hashed_password="$argon2id$v=19$fake",
        is_superuser=False,
        created_at=datetime.now(UTC),
    )

    data = UserResponse.model_validate(user).model_dump()

    assert "hashed_password" not in data
    assert "is_superuser" not in data


def test_register_request_rejects_extra_field():
    body = {"email": "test_user@test.com", "password": "12345678", "is_superuser": True}

    with pytest.raises(ValidationError) as exc:
        RegisterRequest.model_validate(body)

    assert exc.value.errors()[0]["loc"] == ("is_superuser",)


def test_register_request_accepts_valid_data():
    req = RegisterRequest(email="test_user@test.com", password="12345678")

    assert req.password == "12345678"
    assert req.email == "test_user@test.com"


def test_register_request_rejects_short_password():
    with pytest.raises(ValidationError):
        RegisterRequest(email="test_user@test.com", password="1234567")


def test_register_request_rejects_long_password():
    with pytest.raises(ValidationError):
        RegisterRequest(email="test_user@test.com", password="a" * 129)


def test_register_request_accepts_max_length_password():
    req = RegisterRequest(email="test_user@test.com", password="a" * 128)
    assert len(req.password) == 128
