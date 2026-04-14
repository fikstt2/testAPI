import pytest
import hashlib
from app.services.auth_service import create_access_token, decode_token, verify_password, get_password_hash
from app.routes.webhook import verify_signature
from app.schemas import WebhookRequest, UserCreate

def test_auth_token_logic():
    """Тест создания и декодирования JWT токена."""
    data = {"sub": "test@example.com", "role": "user", "id": 1}
    token = create_access_token(data)
    assert token is not None
    
    payload = decode_token(token)
    assert payload["sub"] == data["sub"]
    assert payload["role"] == data["role"]
    assert payload["id"] == data["id"]

def test_password_hashing():
    """Тест хеширования и проверки пароля."""
    password = "secret_password"
    hashed = get_password_hash(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong_password", hashed) is False

def test_webhook_signature_verification():
    """Тест валидации подписи вебхука."""
    secret = "test-secret"
    data = WebhookRequest(
        transaction_id="tx123",
        account_id=1,
        user_id=1,
        amount=100.50,
        signature=""
    )
    
    # Формат: {account_id}{amount}{transaction_id}{user_id}{secret_key}
    # Сумма форматируется с 2 знаками после запятой (как в исправленном коде)
    amount_str = "{:.2f}".format(data.amount)
    hash_str = f"{data.account_id}{amount_str}{data.transaction_id}{data.user_id}{secret}"
    expected_sig = hashlib.sha256(hash_str.encode()).hexdigest()
    
    data.signature = expected_sig
    assert verify_signature(data, secret) is True
    
    # Проверка с неверным секретом
    assert verify_signature(data, "wrong-secret") is False

def test_user_schema_validation():
    """Тест валидации схем Pydantic."""
    # Корректные данные
    user = UserCreate(email="test@example.com", full_name="Test User", password="password123")
    assert user.email == "test@example.com"
    
    # Некорректный email (Pydantic должен выбросить ошибку)
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        UserCreate(email="invalid-email", full_name="Test User", password="password123")
