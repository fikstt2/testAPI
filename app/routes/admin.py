from sanic import Blueprint, response, Request
from sqlalchemy import select, delete, update
from ..database import AsyncSessionLocal
from ..models import User, Admin, Account
from ..schemas import UserCreate, UserUpdate
from ..services.auth_service import decode_token, get_password_hash
from functools import wraps
from sanic_ext import validate

admin_bp = Blueprint("admin", url_prefix="/admin")

def protected_admin(f):
    @wraps(f)
    async def decorated_function(request, *args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return response.json({"error": "Unauthorized"}, status=401)
        
        token = auth_header.split(" ")[1]
        payload = decode_token(token)
        
        if not payload or payload.get("role") != "admin":
            return response.json({"error": "Unauthorized"}, status=401)
        
        request.ctx.admin_id = payload.get("id")
        return await f(request, *args, **kwargs)
    return decorated_function

@admin_bp.get("/me")
@protected_admin
async def get_me(request: Request):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Admin).where(Admin.id == request.ctx.admin_id))
        admin = result.scalar_one_or_none()
        return response.json({"id": admin.id, "email": admin.email})

@admin_bp.get("/users")
@protected_admin
async def list_users(request: Request):
    async with AsyncSessionLocal() as session:
        # Получение пользователей вместе с их счетами
        result = await session.execute(select(User))
        users = result.scalars().all()
        
        output = []
        for user in users:
            acc_result = await session.execute(
                select(Account).where(Account.user_id == user.id)
            )
            accounts = acc_result.scalars().all()
            output.append({
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "accounts": [{"id": acc.id, "balance": acc.balance} for acc in accounts]
            })
        return response.json(output)

@admin_bp.post("/users")
@protected_admin
@validate(json=UserCreate)
async def create_user(request: Request, body: UserCreate):
    async with AsyncSessionLocal() as session:
        new_user = User(
            email=body.email,
            full_name=body.full_name,
            hashed_password=get_password_hash(body.password)
        )
        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)
        return response.json({
            "id": new_user.id,
            "email": new_user.email,
            "full_name": new_user.full_name
        }, status=201)

@admin_bp.patch("/users/<user_id:int>")
@protected_admin
@validate(json=UserUpdate)
async def update_user(request: Request, user_id: int, body: UserUpdate):
    async with AsyncSessionLocal() as session:
        update_data = body.model_dump(exclude_unset=True)
        if "password" in update_data:
            update_data["hashed_password"] = get_password_hash(update_data.pop("password"))
        
        if not update_data:
            return response.json({"error": "No data to update"}, status=400)
            
        await session.execute(
            update(User).where(User.id == user_id).values(**update_data)
        )
        await session.commit()
        return response.json({"message": "User updated"})

@admin_bp.delete("/users/<user_id:int>")
@protected_admin
async def delete_user(request: Request, user_id: int):
    async with AsyncSessionLocal() as session:
        await session.execute(delete(User).where(User.id == user_id))
        await session.commit()
        return response.json({"message": "User deleted"})
