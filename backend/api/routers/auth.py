from fastapi import APIRouter, Request
from schemas.schemas import UserLogin, Token
from services.auth_service import authenticate_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=Token)
async def login(request: Request, login_data: UserLogin):
    body = await request.body()
    print(f"[Auth] Login attempt — raw body: {body.decode()}")
    print(f"[Auth] Parsed username: '{login_data.username}'")
    return await authenticate_user(login_data)
