import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password
from app.repositories.user import get_user_by_email

URL = "/api/auth/register"


async def test_new_user_is_registered(client: httpx.AsyncClient) -> None:
    response = await client.post(
        URL, json={"email": "test_user@test.com", "password": "12345678"}
    )
    data = response.json()

    assert response.status_code == 201
    assert "email" in data


async def test_response_has_no_password_or_hash(client: httpx.AsyncClient) -> None:
    response = await client.post(
        URL, json={"email": "test_user@test.com", "password": "12345678"}
    )
    data = response.json()
    assert "password" not in data
    assert "hashed_password" not in data


async def test_taken_email_returns_409(client: httpx.AsyncClient) -> None:

    await client.post(URL, json={"email": "test_user@test.com", "password": "12345678"})
    second_response = await client.post(
        URL, json={"email": "test_user@test.com", "password": "87654321"}
    )
    assert second_response.status_code == 409


async def test_password_is_stored_hashed(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:

    await client.post(URL, json={"email": "test_user@test.com", "password": "12345678"})
    await db_session.rollback()
    user = await get_user_by_email(db_session, "test_user@test.com")
    assert user is not None
    assert user.hashed_password != "12345678"
    assert verify_password("12345678", user.hashed_password)
