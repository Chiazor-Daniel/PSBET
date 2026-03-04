"""Payment-related Pydantic models"""
from typing import Optional
from pydantic import BaseModel, Field


class DepositRequest(BaseModel):
    """Model for deposit request"""
    package_id: str
    origin_url: str
    payment_method: str = Field(default="card", pattern="^(card|crypto|both)$")


class CustomDepositRequest(BaseModel):
    """Model for custom amount deposit"""
    amount: float = Field(..., ge=5)  # Minimum $5


class CryptoDepositRequest(BaseModel):
    """Model for crypto deposit request"""
    amount: float = Field(..., gt=0)
    currency: str = Field(..., pattern="^(usdt_trc20|usdc_bep20)$")


class CryptoDepositResponse(BaseModel):
    """Model for crypto deposit response"""
    deposit_id: str
    wallet_address: str
    amount: float
    currency: str
    currency_name: str
    network: str
    status: str
    expires_at: str
    qr_code_url: Optional[str] = None
    is_mock: bool = False


class CryptoWithdrawRequest(BaseModel):
    """Model for crypto withdrawal request"""
    amount: float = Field(..., gt=0)
    currency: str = Field(..., pattern="^(usdt_trc20|usdc_bep20)$")
    wallet_address: str = Field(..., min_length=20)

