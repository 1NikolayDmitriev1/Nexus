import uuid
from datetime import timedelta

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.repositories.user import get_user_by_email

REGISTER_URL = "/api/auth/register"
ME_URL = "/api/auth/me"
EMAIL = "test_user@test.com"


async def register_user(client: httpx.AsyncClient) -> str:
    response = await client.post(
        REGISTER_URL, json={"email": EMAIL, "password": "12345678"}
    )
    assert response.status_code == 201
    return response.json()["id"]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_valid_token_returns_current_user(client: httpx.AsyncClient) -> None:
    user_id = await register_user(client)

    response = await client.get(ME_URL, headers=bearer(create_access_token(user_id)))

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == user_id
    assert data["email"] == EMAIL
    assert "hashed_password" not in data


async def test_missing_token_returns_401(client: httpx.AsyncClient) -> None:
    response = await client.get(ME_URL)

    assert response.status_code == 401


async def test_expired_token_returns_401(client: httpx.AsyncClient) -> None:
    user_id = await register_user(client)
    token = create_access_token(user_id, expires_delta=timedelta(minutes=-1))

    response = await client.get(ME_URL, headers=bearer(token))

    assert response.status_code == 401


async def test_garbage_token_returns_401(client: httpx.AsyncClient) -> None:
    response = await client.get(ME_URL, headers=bearer("not-a-jwt"))

    assert response.status_code == 401


async def test_non_uuid_subject_returns_401(client: httpx.AsyncClient) -> None:
    response = await client.get(ME_URL, headers=bearer(create_access_token("abc")))

    assert response.status_code == 401


async def test_deleted_user_returns_401(client: httpx.AsyncClient) -> None:
    token = create_access_token(str(uuid.uuid4()))

    response = await client.get(ME_URL, headers=bearer(token))

    assert response.status_code == 401


async def test_inactive_user_returns_403(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    user_id = await register_user(client)
    user = await get_user_by_email(db_session, EMAIL)
    assert user is not None
    user.is_active = False
    await db_session.flush()

    response = await client.get(ME_URL, headers=bearer(create_access_token(user_id)))

    assert response.status_code == 403
