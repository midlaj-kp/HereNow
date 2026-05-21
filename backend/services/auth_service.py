from datetime import timedelta
from fastapi import HTTPException, status
from models.models import User
from schemas.schemas import UserLogin, Token, UserResponse
from core.security import verify_password, create_access_token, get_password_hash
from core.config import settings


async def authenticate_user(login_data: UserLogin) -> Token:
    user = await User.find_one(User.username == login_data.username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id), "username": user.username,
              "role": user.role},
        expires_delta=access_token_expires
    )
    user_response = UserResponse(
        id=str(user.id),
        email=user.username,
        name=user.full_name,
        role=user.role
    )
    return Token(access_token=access_token, token_type="bearer", user=user_response)


async def create_initial_users():
    admin = await User.find_one(User.username == "admin@gmail.com")
    if not admin:
        new_admin = User(
            username="admin@gmail.com",
            hashed_password=get_password_hash("admin"),
            role="teacher",
            full_name="Admin Teacher"
        )
        await new_admin.insert()
