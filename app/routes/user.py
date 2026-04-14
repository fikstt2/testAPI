from sanic import Blueprint, response, Request
from sqlalchemy import select
from ..database import AsyncSessionLocal
from ..models import User, Account, Payment
from ..services.auth_service import decode_token
from functools import wraps

user_bp = Blueprint("user", url_prefix="/user")

def protected_user(f):
    @wraps(f)
    async def decorated_function(request, *args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return response.json({"error": "Unauthorized"}, status=401)
        
        token = auth_header.split(" ")[1]
        payload = decode_token(token)
        
        if not payload or payload.get("role") != "user":
            return response.json({"error": "Unauthorized"}, status=401)
        
        request.ctx.user_id = payload.get("id")
        return await f(request, *args, **kwargs)
    return decorated_function

@user_bp.get("/me")
@protected_user
async def get_me(request: Request):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.id == request.ctx.user_id))
        user = result.scalar_one_or_none()
        if not user:
            return response.json({"error": "User not found"}, status=404)
        
        return response.json({
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name
        })

@user_bp.get("/accounts")
@protected_user
async def list_accounts(request: Request):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Account).where(Account.user_id == request.ctx.user_id)
        )
        accounts = result.scalars().all()
        return response.json([{
            "id": acc.id,
            "balance": acc.balance
        } for acc in accounts])

@user_bp.get("/payments")
@protected_user
async def list_payments(request: Request):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Payment).join(Account).where(Account.user_id == request.ctx.user_id)
        )
        payments = result.scalars().all()
        return response.json([{
            "id": p.id,
            "transaction_id": p.transaction_id,
            "account_id": p.account_id,
            "amount": p.amount,
            "created_at": p.created_at.isoformat()
        } for p in payments])
