import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import create_access_token, verify_password
from app.repositories.user import get_user_by_email
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
async def login(
    body: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TokenResponse:
    db_user = await get_user_by_email(session, body.email)
    if db_user is None:
        raise HTTPException(401)

    password_ok = await asyncio.to_thread(
        verify_password, body.password, db_user.hashed_password
    )
    if not password_ok:
        raise HTTPException(401)
    if not db_user.is_active:
        raise HTTPException(403)
    token = create_access_token(str(db_user.id))
    return TokenResponse(access_token=token)
