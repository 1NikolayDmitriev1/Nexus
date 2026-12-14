import uuid
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models import User

bearer = HTTPBearer()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    token = credentials.credentials
    try:
        user_id = uuid.UUID(decode_access_token(token))
    except jwt.InvalidTokenError, ValueError:
        raise HTTPException(401)
    query = select(User).where(User.id == user_id)
    user = await session.scalar(query)
    if user is None:
        raise HTTPException(401)
    if not user.is_active:
        raise HTTPException(403)
    return user
