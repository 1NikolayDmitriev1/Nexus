import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import hash_password
from app.models import User
from app.repositories.user import create_user, get_user_by_email
from app.schemas.auth import RegisterRequest, UserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    body: RegisterRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    db_user = await get_user_by_email(session, body.email)
    if db_user:
        raise HTTPException(409)
    hashed_password = await asyncio.to_thread(hash_password, body.password)
    try:
        user = await create_user(session, body.email, hashed_password)
    except IntegrityError:
        raise HTTPException(409)

    await session.commit()
    return user


@router.get("/me", response_model=UserResponse)
async def me(user: Annotated[User, Depends(get_current_user)]) -> User:
    return user
