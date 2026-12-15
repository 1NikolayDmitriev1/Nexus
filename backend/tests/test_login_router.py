import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.repositories.user import get_user_by_email

REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"


async def test_correct_password_returns_token(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await client.post(
        REGISTER_URL, json={"email": "test_user@test.com", "password": "12345678"}
    )
    response = await client.post(
        LOGIN_URL, json={"email": "test_user@test.com", "password": "12345678"}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    user = await get_user_by_email(db_session, "test_user@test.com")
    assert user is not None
    assert decode_access_token(token) == str(user.id)


async def test_wrong_password_returns_401(client: httpx.AsyncClient) -> None:
    await client.post(
        REGISTER_URL, json={"email": "test_user@test.com", "password": "12345678"}
    )
    response = await client.post(
        LOGIN_URL, json={"email": "test_user@test.com", "password": "87654321"}
    )
    assert response.status_code == 401


async def test_unknown_email_returns_401(client: httpx.AsyncClient) -> None:
    response = await client.post(
        LOGIN_URL, json={"email": "test_user_unknown@test.com", "password": "87654321"}
    )
    assert response.status_code == 401


async def test_inactive_user_returns_403(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await client.post(
        REGISTER_URL, json={"email": "test_user@test.com", "password": "12345678"}
    )
    user = await get_user_by_email(db_session, "test_user@test.com")
    assert user is not None
    user.is_active = False
    await db_session.flush()
    response = await client.post(
        LOGIN_URL, json={"email": "test_user@test.com", "password": "12345678"}
    )
    assert response.status_code == 403
