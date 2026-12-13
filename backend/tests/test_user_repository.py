import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.user import create_user, get_user_by_email


async def test_created_user_can_be_found(db_session: AsyncSession) -> None:
    test_user = await create_user(db_session, "test_user@test.com", "1z2x3c4v5b")
    user = await get_user_by_email(db_session, "test_user@test.com")
    assert test_user == user


async def test_unknown_email_returns_none(db_session: AsyncSession) -> None:
    user = await get_user_by_email(db_session, "test_user_unknown@test.com")
    assert user is None


async def test_email_case_is_ignored(db_session: AsyncSession) -> None:
    test_user = await create_user(db_session, "Test_User@Test.Com", "1z2x3c4v5b")
    found_by_lower = await get_user_by_email(db_session, "test_user@test.com")
    found_by_mixed = await get_user_by_email(db_session, "Test_User@Test.Com")
    assert found_by_lower == test_user
    assert found_by_mixed == test_user


async def test_duplicate_email_is_rejected(db_session: AsyncSession) -> None:
    await create_user(db_session, "test_user@test.com", "1z2x3c4v5b")
    with pytest.raises(IntegrityError):
        await create_user(db_session, "TEST_USER@test.com", "0Z9X8C7V6B5N")
