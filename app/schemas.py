from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional

# Схемы аутентификации
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

# Схемы пользователя
class UserProfile(BaseModel):
    id: int
    email: EmailStr
    full_name: str

    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = None

# Схемы счетов и платежей
class AccountResponse(BaseModel):
    id: int
    balance: float

    class Config:
        from_attributes = True

class PaymentResponse(BaseModel):
    id: int
    transaction_id: str
    amount: float
    created_at: str

    class Config:
        from_attributes = True

class WebhookRequest(BaseModel):
    transaction_id: str
    account_id: int
    user_id: int
    amount: float
    signature: str
