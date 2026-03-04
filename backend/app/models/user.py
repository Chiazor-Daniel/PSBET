"""User-related Pydantic models"""
from typing import Optional
from pydantic import BaseModel, Field, EmailStr, ConfigDict


class UserCreate(BaseModel):
    """Model for user registration"""
    username: str = Field(..., min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(..., min_length=6)
    psn_id: Optional[str] = None


class UserLogin(BaseModel):
    """Model for user login"""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """Model for user data in responses"""
    model_config = ConfigDict(extra="ignore")
    
    id: str
    username: str
    email: str
    psn_id: Optional[str] = None
    wallet_balance: float = 0.0
    total_wins: int = 0
    total_losses: int = 0
    total_earnings: float = 0.0
    created_at: str


class TokenResponse(BaseModel):
    """Model for authentication token response"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ForgotPasswordRequest(BaseModel):
    """Model for forgot password request"""
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Model for password reset"""
    token: str
    new_password: str = Field(..., min_length=6)


class LeaderboardEntry(BaseModel):
    """Model for leaderboard entry"""
    model_config = ConfigDict(extra="ignore")
    
    rank: int
    user_id: str
    username: str
    total_wins: int
    total_losses: int
    win_rate: float
    total_earnings: float


class UserWalletAddressUpdate(BaseModel):
    """Model for updating user crypto wallet addresses"""
    usdt_trc20_address: Optional[str] = None
    usdc_bep20_address: Optional[str] = None

