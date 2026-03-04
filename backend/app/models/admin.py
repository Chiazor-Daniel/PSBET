"""Admin and support-related Pydantic models"""
from pydantic import BaseModel


class AdminLogin(BaseModel):
    """Model for admin login"""
    secret: str


class SupportLogin(BaseModel):
    """Model for support staff login"""
    secret: str

