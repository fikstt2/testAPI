import hashlib
from sanic import Blueprint, response, Request
from sqlalchemy import select
from ..database import AsyncSessionLocal
from ..models import Account, Payment
from ..schemas import WebhookRequest
from ..config import settings
from sanic_ext import validate

webhook_bp = Blueprint("webhook", url_prefix="/webhook")

def verify_signature(data: WebhookRequest, secret_key: str) -> bool:
    # Формат: {account_id}{amount}{transaction_id}{user_id}{secret_key}
    # Примечание: сумма должна быть представлена единообразно (например, 2 знака после запятой)
    amount_str = "{:.2f}".format(data.amount)
    hash_str = f"{data.account_id}{amount_str}{data.transaction_id}{data.user_id}{secret_key}"
    calculated_signature = hashlib.sha256(hash_str.encode()).hexdigest()
    return calculated_signature == data.signature

@webhook_bp.post("/payment")
@validate(json=WebhookRequest)
async def process_payment(request: Request, body: WebhookRequest):
    if not verify_signature(body, settings.WEBHOOK_SECRET):
        return response.json({"error": "Invalid signature"}, status=400)

    async with AsyncSessionLocal() as session:
        # Проверка, была ли транзакция уже обработана (идемпотентность)
        existing_tx = await session.execute(
            select(Payment).where(Payment.transaction_id == body.transaction_id)
        )
        if existing_tx.scalar_one_or_none():
            return response.json({"message": "Transaction already processed"}, status=200)

        # Проверка существования счета
        result = await session.execute(select(Account).where(Account.id == body.account_id))
        account = result.scalar_one_or_none()

        if account and account.user_id != body.user_id:
            return response.json({"error": "Account does not belong to user"}, status=403)

        if not account:
            # Создание счета, если он не существует
            account = Account(id=body.account_id, user_id=body.user_id, balance=0.0)
            session.add(account)
            await session.flush() # Получение ID, если необходимо

        # Запись платежа
        payment = Payment(
            transaction_id=body.transaction_id,
            account_id=account.id,
            amount=body.amount
        )
        session.add(payment)

        # Обновление баланса
        account.balance += body.amount
        
        await session.commit()
        return response.json({"status": "success", "new_balance": account.balance})
