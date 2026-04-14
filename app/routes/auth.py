from sanic import Blueprint, response, Request
from sqlalchemy import select
from ..database import AsyncSessionLocal
from ..models import User, Admin
from ..schemas import LoginRequest, TokenResponse
from ..services.auth_service import verify_password, create_access_token
from sanic_ext import validate

auth_bp = Blueprint("auth", url_prefix="/auth")

@auth_bp.post("/login/user")
@validate(json=LoginRequest)
async def login_user(request: Request, body: LoginRequest):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.email == body.email))
        user = result.scalar_one_or_none()

        if not user or not verify_password(body.password, user.hashed_password):
            return response.json({"error": "Invalid email or password"}, status=401)

        access_token = create_access_token(data={"sub": user.email, "role": "user", "id": user.id})
        return response.json({"access_token": access_token, "token_type": "bearer"})

@auth_bp.post("/login/admin")
@validate(json=LoginRequest)
async def login_admin(request: Request, body: LoginRequest):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Admin).where(Admin.email == body.email))
        admin = result.scalar_one_or_none()

        if not admin or not verify_password(body.password, admin.hashed_password):
            return response.json({"error": "Invalid email or password"}, status=401)

        access_token = create_access_token(data={"sub": admin.email, "role": "admin", "id": admin.id})
        return response.json({"access_token": access_token, "token_type": "bearer"})
