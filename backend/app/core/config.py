"""
Application Configuration
Centralized configuration management using Pydantic Settings
"""
import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
ROOT_DIR = Path(__file__).parent.parent.parent
load_dotenv(ROOT_DIR / '.env')


class Settings(BaseSettings):
    """Application settings with validation"""
    
    # Application
    APP_NAME: str = "PSBET Arena API"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database
    MONGO_URL: str
    DB_NAME: str
    
    # Security
    JWT_SECRET_KEY: str = "ps_bet_arena_secret_key_2026_secure"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    ADMIN_SECRET: str = "psbet_admin_secret_2026"
    SUPPORT_SECRET: str = "psbet_support_2026"
    
    # CORS
    CORS_ORIGINS: str = "*"
    
    # Frontend
    FRONTEND_URL: str = "http://localhost:3000"
    
    # Email (SendGrid)
    SENDGRID_API_KEY: str = ""
    SENDER_EMAIL: str = "noreply@psbet.com"
    
    # Payments - Stripe
    STRIPE_API_KEY: str = "sk_test_emergent"
    
    # Payments - Crypto (NOWPayments)
    NOWPAYMENTS_API_KEY: str = ""
    NOWPAYMENTS_IPN_SECRET: str = ""
    NOWPAYMENTS_EMAIL: str = ""
    NOWPAYMENTS_PASSWORD: str = ""
    CRYPTO_MOCK_MODE: bool = True
    
    # AI/LLM
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    
    # Platform
    PLATFORM_FEE_PERCENT: float = 0.10
    
    # File Upload
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: str = "png,jpg,jpeg,gif,webp"
    
    @property
    def allowed_extensions_set(self) -> set:
        """Parse allowed extensions into a set"""
        return {ext.strip().lower() for ext in self.ALLOWED_EXTENSIONS.split(",")}
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins into a list"""
        if self.CORS_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    @property
    def upload_dir(self) -> Path:
        """Get upload directory path"""
        upload_path = ROOT_DIR / 'uploads'
        upload_path.mkdir(exist_ok=True)
        return upload_path
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()

