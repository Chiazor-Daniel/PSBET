from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, UploadFile, File, Form, WebSocket, WebSocketDisconnect
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone, timedelta
import asyncio
import jwt
import bcrypt
import base64
import hmac
import hashlib
import secrets
import math
import random
import httpx
from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionResponse, CheckoutSessionRequest
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# LLM Config for AI Dispute Resolution
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Config
JWT_SECRET = os.environ.get('JWT_SECRET_KEY', 'ps_bet_arena_secret_key_2026_secure')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# SendGrid Config
SENDGRID_API_KEY = os.environ.get('SENDGRID_API_KEY', '')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'noreply@psbet.com')
FRONTEND_URL = os.environ.get('FRONTEND_URL', 'https://tournament-bracket.preview.emergentagent.com')

# Stripe Config
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY', 'sk_test_emergent')

# Admin Config
ADMIN_SECRET = os.environ.get('ADMIN_SECRET', 'psbet_admin_secret_2026')

# Support Staff Config
SUPPORT_SECRET = os.environ.get('SUPPORT_SECRET', 'psbet_support_2026')

# Upload Config
UPLOAD_DIR = ROOT_DIR / 'uploads'
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Crypto Config
NOWPAYMENTS_API_KEY = os.environ.get('NOWPAYMENTS_API_KEY', '')
NOWPAYMENTS_IPN_SECRET = os.environ.get('NOWPAYMENTS_IPN_SECRET', '')
NOWPAYMENTS_EMAIL = os.environ.get('NOWPAYMENTS_EMAIL', '')
NOWPAYMENTS_PASSWORD = os.environ.get('NOWPAYMENTS_PASSWORD', '')
CRYPTO_MOCK_MODE = os.environ.get('CRYPTO_MOCK_MODE', 'true').lower() == 'true'

# Platform Fee (10%)
PLATFORM_FEE_PERCENT = 0.10

# Supported Cryptocurrencies
SUPPORTED_CRYPTOS = {
    "usdt_trc20": {
        "name": "USDT (TRC20)",
        "symbol": "USDT",
        "network": "TRC20",
        "nowpayments_currency": "usdttrc20",
        "min_deposit": 5.0,
        "confirmations_required": 19
    },
    "usdc_bep20": {
        "name": "USDC (BEP20)",
        "symbol": "USDC", 
        "network": "BEP20",
        "nowpayments_currency": "usdcbsc",
        "min_deposit": 5.0,
        "confirmations_required": 15
    }
}

# ============ WEBSOCKET CONNECTION MANAGER ============

from typing import Set
import json

class ConnectionManager:
    def __init__(self):
        # match_id -> set of websocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # user_id -> websocket connection (for user-specific notifications)
        self.user_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, match_id: str):
        await websocket.accept()
        if match_id not in self.active_connections:
            self.active_connections[match_id] = set()
        self.active_connections[match_id].add(websocket)
    
    async def connect_user(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.user_connections[user_id] = websocket
    
    def disconnect(self, websocket: WebSocket, match_id: str):
        if match_id in self.active_connections:
            self.active_connections[match_id].discard(websocket)
            if not self.active_connections[match_id]:
                del self.active_connections[match_id]
    
    def disconnect_user(self, user_id: str):
        if user_id in self.user_connections:
            del self.user_connections[user_id]
    
    async def broadcast_to_match(self, match_id: str, message: dict):
        """Send message to all connections in a match room"""
        if match_id in self.active_connections:
            message_json = json.dumps(message)
            dead_connections = set()
            for connection in self.active_connections[match_id]:
                try:
                    await connection.send_text(message_json)
                except Exception:
                    dead_connections.add(connection)
            # Clean up dead connections
            for conn in dead_connections:
                self.active_connections[match_id].discard(conn)
    
    async def send_to_user(self, user_id: str, message: dict):
        """Send notification to a specific user"""
        if user_id in self.user_connections:
            try:
                await self.user_connections[user_id].send_text(json.dumps(message))
            except Exception:
                del self.user_connections[user_id]

manager = ConnectionManager()

# Helper to send real-time notifications
async def notify_user(user_id: str, notification_type: str, data: dict):
    """Send real-time notification to a user if connected"""
    await manager.send_to_user(user_id, {
        "type": notification_type,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })

# Create the main app
app = FastAPI(title="PS Bet Arena API")
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============ GAMES LIST (PlayStation + Mobile) ============
PS_GAMES = [
    # ========== PLAYSTATION GAMES ==========
    # Sports
    {"id": "fc25", "name": "EA Sports FC 25", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "nba2k25", "name": "NBA 2K25", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "madden25", "name": "Madden NFL 25", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "mlb24", "name": "MLB The Show 24", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "ufc5", "name": "UFC 5", "category": "Sports", "platform": "PlayStation", "popular": True},
    {"id": "nhl25", "name": "NHL 25", "category": "Sports", "platform": "PlayStation", "popular": False},
    {"id": "pga2k23", "name": "PGA Tour 2K23", "category": "Sports", "platform": "PlayStation", "popular": False},
    {"id": "wwe2k24", "name": "WWE 2K24", "category": "Sports", "platform": "PlayStation", "popular": False},
    
    # Fighting
    {"id": "tekken8", "name": "Tekken 8", "category": "Fighting", "platform": "PlayStation", "popular": True},
    {"id": "sf6", "name": "Street Fighter 6", "category": "Fighting", "platform": "PlayStation", "popular": True},
    {"id": "mk1", "name": "Mortal Kombat 1", "category": "Fighting", "platform": "PlayStation", "popular": True},
    {"id": "ggst", "name": "Guilty Gear Strive", "category": "Fighting", "platform": "PlayStation", "popular": False},
    {"id": "dbfz", "name": "Dragon Ball FighterZ", "category": "Fighting", "platform": "PlayStation", "popular": False},
    {"id": "granblue", "name": "Granblue Fantasy Versus: Rising", "category": "Fighting", "platform": "PlayStation", "popular": False},
    
    # FPS/Shooters
    {"id": "cod_bo6", "name": "Call of Duty: Black Ops 6", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "cod_mw3", "name": "Call of Duty: MW3", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "warzone", "name": "Call of Duty: Warzone", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "apex", "name": "Apex Legends", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "fortnite", "name": "Fortnite", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "r6siege", "name": "Rainbow Six Siege", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "overwatch2", "name": "Overwatch 2", "category": "FPS", "platform": "PlayStation", "popular": True},
    {"id": "destiny2", "name": "Destiny 2", "category": "FPS", "platform": "PlayStation", "popular": False},
    {"id": "helldivers2", "name": "Helldivers 2", "category": "FPS", "platform": "PlayStation", "popular": True},
    
    # Racing
    {"id": "gt7", "name": "Gran Turismo 7", "category": "Racing", "platform": "PlayStation", "popular": True},
    {"id": "nfs_unbound", "name": "Need for Speed Unbound", "category": "Racing", "platform": "PlayStation", "popular": True},
    {"id": "f1_24", "name": "F1 24", "category": "Racing", "platform": "PlayStation", "popular": True},
    {"id": "forza", "name": "Forza Horizon 5", "category": "Racing", "platform": "PlayStation", "popular": False},
    
    # Battle Royale
    {"id": "pubg", "name": "PUBG: Battlegrounds", "category": "Battle Royale", "platform": "PlayStation", "popular": True},
    {"id": "fall_guys", "name": "Fall Guys", "category": "Battle Royale", "platform": "PlayStation", "popular": False},
    
    # Action/Adventure
    {"id": "gta5", "name": "GTA V Online", "category": "Action", "platform": "PlayStation", "popular": True},
    {"id": "rdr2", "name": "Red Dead Redemption 2 Online", "category": "Action", "platform": "PlayStation", "popular": False},
    
    # Strategy/MOBA
    {"id": "rocket_league", "name": "Rocket League", "category": "Sports", "platform": "PlayStation", "popular": True},
    
    # ========== MOBILE GAMES ==========
    # Battle Royale / Shooters (Mobile)
    {"id": "pubg_mobile", "name": "PUBG Mobile", "category": "Battle Royale", "platform": "Mobile", "popular": True},
    {"id": "cod_mobile", "name": "Call of Duty: Mobile", "category": "FPS", "platform": "Mobile", "popular": True},
    {"id": "free_fire", "name": "Free Fire", "category": "Battle Royale", "platform": "Mobile", "popular": True},
    {"id": "apex_mobile", "name": "Apex Legends Mobile", "category": "Battle Royale", "platform": "Mobile", "popular": True},
    
    # MOBA (Mobile)
    {"id": "mobile_legends", "name": "Mobile Legends: Bang Bang", "category": "MOBA", "platform": "Mobile", "popular": True},
    {"id": "wild_rift", "name": "League of Legends: Wild Rift", "category": "MOBA", "platform": "Mobile", "popular": True},
    {"id": "arena_of_valor", "name": "Arena of Valor", "category": "MOBA", "platform": "Mobile", "popular": True},
    
    # Sports (Mobile)
    {"id": "fifa_mobile", "name": "FIFA Mobile", "category": "Sports", "platform": "Mobile", "popular": True},
    {"id": "efootball_mobile", "name": "eFootball Mobile", "category": "Sports", "platform": "Mobile", "popular": True},
    {"id": "nba2k_mobile", "name": "NBA 2K Mobile", "category": "Sports", "platform": "Mobile", "popular": True},
    
    # Battle/Strategy (Mobile)
    {"id": "clash_royale", "name": "Clash Royale", "category": "Strategy", "platform": "Mobile", "popular": True},
    {"id": "brawl_stars", "name": "Brawl Stars", "category": "Action", "platform": "Mobile", "popular": True},
]

# Deposit Packages
DEPOSIT_PACKAGES = {
    "small": {"amount": 10.0, "bonus": 0},
    "medium": {"amount": 25.0, "bonus": 2.5},
    "large": {"amount": 50.0, "bonus": 7.5},
    "premium": {"amount": 100.0, "bonus": 20.0}
}

# ============ MODELS ============

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(..., min_length=6)
    psn_id: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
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
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6)

class MatchCreate(BaseModel):
    game_id: str
    bet_amount: float = Field(..., gt=0)
    match_type: str = Field(..., pattern="^(1v1|tournament)$")
    description: Optional[str] = None

class MatchResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    game_id: str
    game_name: str
    creator_id: str
    creator_username: str
    opponent_id: Optional[str] = None
    opponent_username: Optional[str] = None
    bet_amount: float
    match_type: str
    status: str
    winner_id: Optional[str] = None
    description: Optional[str] = None
    creator_proof: Optional[str] = None
    opponent_proof: Optional[str] = None
    creator_reported_winner: Optional[str] = None
    opponent_reported_winner: Optional[str] = None
    created_at: str

class TournamentCreate(BaseModel):
    name: str
    game_id: str
    entry_fee: float = Field(..., gt=0)
    max_participants: int = Field(..., ge=4, le=64)
    description: Optional[str] = None
    start_time: Optional[str] = None

class BracketMatch(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    tournament_id: str
    round_number: int
    match_number: int
    player1_id: Optional[str] = None
    player1_username: Optional[str] = None
    player2_id: Optional[str] = None
    player2_username: Optional[str] = None
    winner_id: Optional[str] = None
    status: str = "pending"  # pending, in_progress, completed
    next_match_id: Optional[str] = None
    created_at: str

class TournamentResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    name: str
    game_id: str
    game_name: str
    creator_id: str
    creator_username: Optional[str] = None
    entry_fee: float
    prize_pool: float
    max_participants: int
    participants: List[str]
    participant_usernames: List[str]
    status: str
    winner_id: Optional[str] = None
    winner_username: Optional[str] = None
    current_round: int = 0
    total_rounds: int = 0
    description: Optional[str] = None
    start_time: Optional[str] = None
    started_at: Optional[str] = None
    created_at: str

class ChatMessage(BaseModel):
    match_id: str
    message: str = Field(default="", max_length=500)
    image_url: Optional[str] = None
    message_type: str = Field(default="text", pattern="^(text|image|link)$")

class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    match_id: str
    user_id: str
    username: str
    message: str
    image_url: Optional[str] = None
    message_type: str = "text"
    created_at: str

class DisputeCreate(BaseModel):
    match_id: str
    reason: str = Field(..., min_length=10)
    evidence: Optional[str] = None

class DisputeResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    match_id: str
    reporter_id: str
    reporter_username: str
    reason: str
    evidence: Optional[str] = None
    status: str
    resolution: Optional[str] = None
    admin_notes: Optional[str] = None
    created_at: str

class DepositRequest(BaseModel):
    package_id: str
    origin_url: str
    payment_method: str = Field(default="card", pattern="^(card|crypto|both)$")

class LeaderboardEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    rank: int
    user_id: str
    username: str
    total_wins: int
    total_losses: int
    win_rate: float
    total_earnings: float

class ProofSubmission(BaseModel):
    reported_winner: str  # 'self' or 'opponent'
    proof_url: Optional[str] = None
    proof_description: Optional[str] = None

class AdminLogin(BaseModel):
    secret: str

class SupportLogin(BaseModel):
    secret: str

class DisputeResolution(BaseModel):
    winner_id: str
    admin_notes: str

class DisputeEvidenceSubmit(BaseModel):
    dispute_id: str
    description: Optional[str] = None
    image_urls: List[str] = []

class AIDisputeResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    match_id: str
    status: str
    player1_id: str
    player1_username: str
    player2_id: str
    player2_username: str
    player1_evidence: List[dict] = []
    player2_evidence: List[dict] = []
    ai_decision: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_reasoning: Optional[str] = None
    evidence_deadline: Optional[str] = None
    created_at: str

# Dispute Evidence Constants
DISPUTE_EVIDENCE_WINDOW_HOURS = 1  # 1 hour to submit evidence
RESULT_RESPONSE_WAIT_MINUTES = 40  # 40 minutes to wait for opponent response

# ============ CRYPTO MODELS ============

class CryptoDepositRequest(BaseModel):
    amount: float = Field(..., gt=0)
    currency: str = Field(..., pattern="^(usdt_trc20|usdc_bep20)$")

class CryptoDepositResponse(BaseModel):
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
    amount: float = Field(..., gt=0)
    currency: str = Field(..., pattern="^(usdt_trc20|usdc_bep20)$")
    wallet_address: str = Field(..., min_length=20)

class UserWalletAddressUpdate(BaseModel):
    usdt_trc20_address: Optional[str] = None
    usdc_bep20_address: Optional[str] = None

# ============ CRYPTO HELPER FUNCTIONS ============

def generate_mock_wallet_address(network: str) -> str:
    """Generate a realistic-looking mock wallet address"""
    if network == "TRC20":
        # TRC20 addresses start with T
        return "T" + secrets.token_hex(16).upper()[:33]
    elif network == "BEP20":
        # BEP20 addresses start with 0x
        return "0x" + secrets.token_hex(20)
    return secrets.token_hex(20)

async def create_nowpayments_invoice(amount: float, currency: str, order_id: str) -> dict:
    """Create a payment invoice via NOWPayments API"""
    if CRYPTO_MOCK_MODE or not NOWPAYMENTS_API_KEY:
        # Return mock data
        crypto_info = SUPPORTED_CRYPTOS.get(currency)
        return {
            "payment_id": f"mock_{order_id}",
            "pay_address": generate_mock_wallet_address(crypto_info["network"]),
            "pay_amount": amount,
            "pay_currency": crypto_info["nowpayments_currency"],
            "is_mock": True
        }
    
    # Real NOWPayments API call - use /v1/payment endpoint to get pay_address
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.nowpayments.io/v1/payment",
            headers={
                "x-api-key": NOWPAYMENTS_API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "price_amount": amount,
                "price_currency": "usd",
                "pay_currency": SUPPORTED_CRYPTOS[currency]["nowpayments_currency"],
                "order_id": order_id,
                "order_description": f"PSBET Deposit - {amount} USD",
                "ipn_callback_url": "https://tournament-bracket.preview.emergentagent.com/api/webhook/nowpayments"
            }
        )
        logger.info(f"NOWPayments response: {response.status_code} - {response.text}")
        if response.status_code != 200 and response.status_code != 201:
            logger.error(f"NOWPayments error: {response.text}")
            raise HTTPException(status_code=500, detail=f"Failed to create crypto payment: {response.text}")
        
        data = response.json()
        return {
            "payment_id": data.get("payment_id"),
            "pay_address": data.get("pay_address"),
            "pay_amount": data.get("pay_amount"),
            "pay_currency": data.get("pay_currency"),
            "is_mock": False
        }

async def check_nowpayments_status(payment_id: str) -> dict:
    """Check payment status via NOWPayments API"""
    if CRYPTO_MOCK_MODE or not NOWPAYMENTS_API_KEY:
        return {"payment_status": "waiting"}
    
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"https://api.nowpayments.io/v1/payment/{payment_id}",
            headers={"x-api-key": NOWPAYMENTS_API_KEY}
        )
        if response.status_code != 200:
            return {"payment_status": "unknown"}
        return response.json()

def verify_nowpayments_signature(payload: bytes, signature: str) -> bool:
    """Verify NOWPayments IPN webhook signature"""
    if not NOWPAYMENTS_IPN_SECRET:
        return True  # Skip verification in mock mode
    
    expected = hmac.new(
        NOWPAYMENTS_IPN_SECRET.encode(),
        payload,
        hashlib.sha512
    ).hexdigest()
    return hmac.compare_digest(expected, signature)

# ============ AUTH HELPERS ============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, is_admin: bool = False, is_support: bool = False) -> str:
    payload = {
        "sub": user_id,
        "is_admin": is_admin,
        "is_support": is_support,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.now(timezone.utc)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_admin_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if not payload.get("is_admin"):
            raise HTTPException(status_code=403, detail="Admin access required")
        return {"is_admin": True}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_support_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Authenticate support staff"""
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if not payload.get("is_support") and not payload.get("is_admin"):
            raise HTTPException(status_code=403, detail="Support access required")
        return {"is_support": True, "is_admin": payload.get("is_admin", False)}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def get_game_name(game_id: str) -> str:
    for game in PS_GAMES:
        if game["id"] == game_id:
            return game["name"]
    return "Unknown Game"

# ============ AUTH ROUTES ============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user: UserCreate):
    # Normalize email to lowercase for case-insensitive comparison
    normalized_email = user.email.lower().strip()
    
    existing = await db.users.find_one({
        "$or": [
            {"email": {"$regex": f"^{normalized_email}$", "$options": "i"}},  # Case-insensitive email check
            {"username": user.username}
        ]
    })
    if existing:
        if existing.get("email", "").lower() == normalized_email:
            raise HTTPException(status_code=400, detail="Email already registered")
        raise HTTPException(status_code=400, detail="Username already taken")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "username": user.username,
        "email": normalized_email,  # Store normalized email
        "password": hash_password(user.password),
        "psn_id": user.psn_id,
        "wallet_balance": 0.0,
        "total_wins": 0,
        "total_losses": 0,
        "total_earnings": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    
    # Send welcome email
    asyncio.create_task(send_registration_email(normalized_email, user.username))
    
    token = create_token(user_id)
    user_response = {k: v for k, v in user_doc.items() if k not in ["password", "_id"]}
    return TokenResponse(access_token=token, user=UserResponse(**user_response))

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    # Normalize email for case-insensitive login
    normalized_email = credentials.email.lower().strip()
    
    user = await db.users.find_one({"email": {"$regex": f"^{normalized_email}$", "$options": "i"}})
    if not user or not verify_password(credentials.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Send login notification email
    asyncio.create_task(send_login_notification_email(user["email"], user["username"]))
    
    token = create_token(user["id"])
    user_response = {k: v for k, v in user.items() if k not in ["password", "_id"]}
    return TokenResponse(access_token=token, user=UserResponse(**user_response))

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(**current_user)

# ============ PASSWORD RESET ============

def send_password_reset_email(to_email: str, reset_token: str, username: str):
    """Send password reset email via SendGrid"""
    if not SENDGRID_API_KEY:
        logging.warning("SendGrid API key not configured - email not sent")
        return False
    
    reset_link = f"{FRONTEND_URL}/reset-password?token={reset_token}"
    
    html_content = f"""
    <html>
        <body style="font-family: Arial, sans-serif; background-color: #0A0A0A; color: #ffffff; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background-color: #121212; padding: 30px; border-radius: 8px;">
                <h1 style="color: #CCFF00; margin-bottom: 20px;">PSBET Password Reset</h1>
                <p>Hi {username},</p>
                <p>You requested to reset your password. Click the button below to set a new password:</p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="{reset_link}" style="background-color: #CCFF00; color: #000000; padding: 15px 30px; text-decoration: none; border-radius: 4px; font-weight: bold;">
                        Reset Password
                    </a>
                </div>
                <p style="color: #888888; font-size: 14px;">This link will expire in 1 hour.</p>
                <p style="color: #888888; font-size: 14px;">If you didn't request this, please ignore this email.</p>
                <hr style="border-color: #333333; margin: 20px 0;">
                <p style="color: #666666; font-size: 12px;">PSBET - PlayStation Betting Platform</p>
            </div>
        </body>
    </html>
    """
    
    message = Mail(
        from_email=SENDER_EMAIL,
        to_emails=to_email,
        subject="Reset Your PSBET Password",
        html_content=html_content
    )
    
    try:
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)
        return response.status_code == 202
    except Exception as e:
        logging.error(f"Failed to send password reset email: {e}")
        return False

# ============ EMAIL NOTIFICATIONS ============

def send_email(to_email: str, subject: str, html_content: str) -> bool:
    """Generic email sending function"""
    if not SENDGRID_API_KEY:
        logging.warning("SendGrid API key not configured - email not sent")
        return False
    
    message = Mail(
        from_email=SENDER_EMAIL,
        to_emails=to_email,
        subject=subject,
        html_content=html_content
    )
    
    try:
        sg = SendGridAPIClient(SENDGRID_API_KEY)
        response = sg.send(message)
        return response.status_code == 202
    except Exception as e:
        logging.error(f"Failed to send email: {e}")
        return False

def get_email_template(title: str, body: str, button_text: str = None, button_url: str = None) -> str:
    """Generate styled email HTML"""
    button_html = ""
    if button_text and button_url:
        button_html = f'''
        <div style="text-align: center; margin: 30px 0;">
            <a href="{button_url}" style="background-color: #CCFF00; color: #000000; padding: 15px 30px; text-decoration: none; border-radius: 4px; font-weight: bold;">
                {button_text}
            </a>
        </div>
        '''
    
    return f"""
    <html>
        <body style="font-family: Arial, sans-serif; background-color: #0A0A0A; color: #ffffff; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background-color: #121212; padding: 30px; border-radius: 8px;">
                <h1 style="color: #CCFF00; margin-bottom: 20px;">{title}</h1>
                {body}
                {button_html}
                <hr style="border-color: #333333; margin: 20px 0;">
                <p style="color: #666666; font-size: 12px;">PSBET - PlayStation Betting Platform</p>
            </div>
        </body>
    </html>
    """

async def send_match_joined_email(user_email: str, username: str, opponent_name: str, game_name: str, bet_amount: float, match_id: str):
    """Send email when opponent joins a match"""
    body = f"""
    <p>Hi {username},</p>
    <p>Great news! <strong style="color: #CCFF00;">{opponent_name}</strong> has joined your match!</p>
    <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
        <p><strong>Game:</strong> {game_name}</p>
        <p><strong>Bet Amount:</strong> <span style="color: #CCFF00;">${bet_amount}</span></p>
        <p><strong>Opponent:</strong> {opponent_name}</p>
    </div>
    <p>Head to the match chat to coordinate your game time!</p>
    """
    html = get_email_template(
        "🎮 Opponent Found!",
        body,
        "Go to Match",
        f"{FRONTEND_URL}/matches/{match_id}"
    )
    return send_email(user_email, f"PSBET: {opponent_name} joined your {game_name} match!", html)

async def send_match_result_submitted_email(user_email: str, username: str, submitter_name: str, game_name: str, claimed_winner: str, match_id: str):
    """Send email when opponent submits match result"""
    body = f"""
    <p>Hi {username},</p>
    <p><strong>{submitter_name}</strong> has submitted the match result.</p>
    <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
        <p><strong>Game:</strong> {game_name}</p>
        <p><strong>Claimed Winner:</strong> <span style="color: #CCFF00;">{claimed_winner}</span></p>
    </div>
    <p>Please verify and submit your result to complete the match.</p>
    """
    html = get_email_template(
        "📋 Match Result Submitted",
        body,
        "Submit Your Result",
        f"{FRONTEND_URL}/matches/{match_id}"
    )
    return send_email(user_email, f"PSBET: Result submitted for your {game_name} match", html)

async def send_match_completed_email(user_email: str, username: str, game_name: str, winner_name: str, amount_won: float, is_winner: bool, match_id: str):
    """Send email when match is completed"""
    if is_winner:
        body = f"""
        <p>Hi {username},</p>
        <p style="font-size: 24px; color: #CCFF00;">🏆 Congratulations! You won!</p>
        <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
            <p><strong>Game:</strong> {game_name}</p>
            <p><strong>Amount Won:</strong> <span style="color: #CCFF00; font-size: 20px;">${amount_won}</span></p>
        </div>
        <p>Your winnings have been added to your wallet!</p>
        """
        title = "🏆 You Won!"
    else:
        body = f"""
        <p>Hi {username},</p>
        <p>Your {game_name} match has ended.</p>
        <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
            <p><strong>Game:</strong> {game_name}</p>
            <p><strong>Winner:</strong> {winner_name}</p>
        </div>
        <p>Better luck next time! Ready for a rematch?</p>
        """
        title = "Match Completed"
    
    html = get_email_template(
        title,
        body,
        "Find New Match",
        f"{FRONTEND_URL}/matches"
    )
    return send_email(user_email, f"PSBET: {game_name} match completed - {'You won!' if is_winner else 'Match ended'}", html)

async def send_tournament_started_email(user_email: str, username: str, tournament_name: str, game_name: str, prize_pool: float, tournament_id: str):
    """Send email when tournament starts"""
    body = f"""
    <p>Hi {username},</p>
    <p style="font-size: 18px;">The tournament has started! 🎮</p>
    <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
        <p><strong>Tournament:</strong> {tournament_name}</p>
        <p><strong>Game:</strong> {game_name}</p>
        <p><strong>Prize Pool:</strong> <span style="color: #CCFF00; font-size: 20px;">${prize_pool}</span></p>
    </div>
    <p>Check the bracket to see your first opponent!</p>
    """
    html = get_email_template(
        "🏆 Tournament Started!",
        body,
        "View Bracket",
        f"{FRONTEND_URL}/tournaments/{tournament_id}"
    )
    return send_email(user_email, f"PSBET: {tournament_name} has started!", html)

async def send_registration_email(user_email: str, username: str):
    """Send welcome email after registration"""
    body = f"""
    <p>Hi {username},</p>
    <p style="font-size: 18px;">Welcome to PSBET! 🎮</p>
    <p>Your account has been successfully created.</p>
    <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
        <p><strong>Username:</strong> {username}</p>
        <p><strong>Email:</strong> {user_email}</p>
    </div>
    <p>You can now:</p>
    <ul style="color: #CCFF00;">
        <li>Create or join 1v1 matches</li>
        <li>Enter tournaments</li>
        <li>Deposit funds via Card or Crypto</li>
    </ul>
    <p>Good luck and have fun!</p>
    """
    html = get_email_template(
        "🎮 Welcome to PSBET!",
        body,
        "Start Playing",
        f"{FRONTEND_URL}/dashboard"
    )
    return send_email(user_email, "Welcome to PSBET - Your account is ready!", html)

async def send_login_notification_email(user_email: str, username: str):
    """Send email notification when user logs in"""
    login_time = datetime.now(timezone.utc).strftime("%B %d, %Y at %H:%M UTC")
    body = f"""
    <p>Hi {username},</p>
    <p>We noticed a new login to your PSBET account.</p>
    <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
        <p><strong>Time:</strong> {login_time}</p>
        <p><strong>Account:</strong> {user_email}</p>
    </div>
    <p style="color: #FF3B30;">If this wasn't you, please change your password immediately!</p>
    """
    html = get_email_template(
        "🔐 New Login Detected",
        body,
        "Go to Account",
        f"{FRONTEND_URL}/profile"
    )
    return send_email(user_email, "PSBET: New login to your account", html)

async def send_dispute_resolved_email(
    user_email: str, 
    username: str, 
    game_name: str, 
    is_winner: bool, 
    opponent_name: str,
    ai_reasoning: str,
    amount_won: float,
    match_id: str,
    resolved_by: str = "ai"  # "ai" or "admin"
):
    """Send email when dispute is resolved by AI or admin"""
    resolver_text = "Our AI system" if resolved_by == "ai" else "Our admin team"
    
    if is_winner:
        body = f"""
        <p>Hi {username},</p>
        <p style="font-size: 24px; color: #CCFF00;">🏆 Dispute Resolved - You Won!</p>
        <p>{resolver_text} has reviewed your dispute and determined you as the winner.</p>
        <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
            <p><strong>Game:</strong> {game_name}</p>
            <p><strong>Opponent:</strong> {opponent_name}</p>
            <p><strong>Amount Won:</strong> <span style="color: #CCFF00; font-size: 20px;">${amount_won:.2f}</span></p>
        </div>
        <div style="background-color: #7000FF20; padding: 15px; border-radius: 4px; margin: 20px 0; border-left: 4px solid #7000FF;">
            <p style="color: #7000FF; font-weight: bold; margin-bottom: 8px;">🤖 AI Analysis:</p>
            <p style="color: #cccccc; font-style: italic;">"{ai_reasoning}"</p>
        </div>
        <p>Your winnings have been added to your wallet!</p>
        """
        title = "🏆 Dispute Resolved - You Won!"
        subject = f"PSBET: You won the {game_name} dispute!"
    else:
        body = f"""
        <p>Hi {username},</p>
        <p>Your dispute has been resolved.</p>
        <p>{resolver_text} has reviewed the evidence and determined <strong>{opponent_name}</strong> as the winner.</p>
        <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
            <p><strong>Game:</strong> {game_name}</p>
            <p><strong>Winner:</strong> {opponent_name}</p>
        </div>
        <div style="background-color: #7000FF20; padding: 15px; border-radius: 4px; margin: 20px 0; border-left: 4px solid #7000FF;">
            <p style="color: #7000FF; font-weight: bold; margin-bottom: 8px;">🤖 AI Analysis:</p>
            <p style="color: #cccccc; font-style: italic;">"{ai_reasoning}"</p>
        </div>
        <p>Better luck next time! Ready for another match?</p>
        """
        title = "Dispute Resolved"
        subject = f"PSBET: {game_name} dispute resolved"
    
    html = get_email_template(
        title,
        body,
        "View Match",
        f"{FRONTEND_URL}/matches/{match_id}"
    )
    return send_email(user_email, subject, html)

async def send_dispute_escalated_email(
    user_email: str,
    username: str,
    game_name: str,
    match_id: str
):
    """Send email when AI cannot determine winner and dispute is escalated to admin"""
    body = f"""
    <p>Hi {username},</p>
    <p>Our AI system has reviewed your dispute but couldn't make a confident decision.</p>
    <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
        <p><strong>Game:</strong> {game_name}</p>
        <p><strong>Status:</strong> <span style="color: #FF3B30;">Escalated to Admin</span></p>
    </div>
    <p>Our admin team will manually review the evidence and make a final decision. This typically takes up to 24 hours.</p>
    <p>We'll notify you once a decision is made.</p>
    """
    html = get_email_template(
        "⚠️ Dispute Under Admin Review",
        body,
        "View Match",
        f"{FRONTEND_URL}/matches/{match_id}"
    )
    return send_email(user_email, f"PSBET: {game_name} dispute escalated to admin", html)

# ============ AI DISPUTE RESOLUTION ============

async def analyze_dispute_with_ai(
    dispute_id: str,
    game_name: str,
    player1_username: str,
    player1_evidence: List[dict],
    player2_username: str,
    player2_evidence: List[dict]
) -> dict:
    """
    Use GPT-4o to analyze game screenshots and determine the winner.
    Returns: {decision: 'player1'|'player2'|'inconclusive', confidence: float, reasoning: str}
    """
    if not EMERGENT_LLM_KEY:
        logging.warning("EMERGENT_LLM_KEY not configured - AI analysis unavailable")
        return {
            "decision": "inconclusive",
            "confidence": 0,
            "reasoning": "AI analysis not available - requires manual review"
        }
    
    try:
        # Initialize LLM Chat with vision capabilities
        llm = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"dispute_{dispute_id}",
            system_message="You are an expert gaming dispute resolver for PSBET, a PlayStation betting platform. Analyze game screenshots to determine match winners."
        ).with_model("openai", "gpt-4o")
        
        # Build the analysis prompt
        prompt = f"""DISPUTE DETAILS:
- Game: {game_name}
- Player 1: {player1_username}
- Player 2: {player2_username}

YOUR TASK:
Analyze the evidence screenshots from both players to determine who won the match.

WHAT TO LOOK FOR:
1. Final game scores (e.g., FIFA: 3-2, NBA 2K: 98-95)
2. Victory/Winner screens
3. Match result screens showing the outcome
4. Any text or numbers indicating the final result

IMPORTANT RULES:
- Only decide if you have CLEAR evidence of the winner
- If screenshots are unclear, blurry, or don't show results, mark as "inconclusive"
- If evidence conflicts, mark as "inconclusive"
- Be 100% certain before declaring a winner

RESPOND IN THIS EXACT JSON FORMAT:
{{
    "decision": "player1" OR "player2" OR "inconclusive",
    "confidence": 0.0 to 1.0,
    "reasoning": "Brief explanation of what you saw in the screenshots",
    "scores_detected": "Any scores you detected (e.g., '3-2' or 'N/A')"
}}

Now analyze the evidence:

PLAYER 1 ({player1_username}) EVIDENCE:
"""
        
        # Add player 1 evidence descriptions
        for i, evidence in enumerate(player1_evidence):
            prompt += f"\n- Evidence {i+1}: {evidence.get('description', 'Screenshot uploaded')}"
        
        prompt += f"\n\nPLAYER 2 ({player2_username}) EVIDENCE:"
        
        # Add player 2 evidence descriptions
        for i, evidence in enumerate(player2_evidence):
            prompt += f"\n- Evidence {i+1}: {evidence.get('description', 'Screenshot uploaded')}"
        
        if not player1_evidence and not player2_evidence:
            prompt += "\n(No evidence submitted by either player)"
        
        prompt += "\n\nAnalyze the evidence and provide your decision:"
        
        # Build message with images using ImageContent with base64
        file_contents = []
        
        # Add player 1 images
        for evidence in player1_evidence:
            if evidence.get('image_url'):
                image_path = ROOT_DIR / 'uploads' / evidence['image_url'].split('/')[-1]
                if image_path.exists():
                    with open(image_path, 'rb') as f:
                        image_data = base64.b64encode(f.read()).decode('utf-8')
                        file_contents.append(ImageContent(image_base64=image_data))
        
        # Add player 2 images
        for evidence in player2_evidence:
            if evidence.get('image_url'):
                image_path = ROOT_DIR / 'uploads' / evidence['image_url'].split('/')[-1]
                if image_path.exists():
                    with open(image_path, 'rb') as f:
                        image_data = base64.b64encode(f.read()).decode('utf-8')
                        file_contents.append(ImageContent(image_base64=image_data))
        
        # Send to GPT-4o
        if file_contents:
            message = UserMessage(text=prompt, file_contents=file_contents)
        else:
            message = UserMessage(text=prompt)
        
        response = await llm.send_message(message)
        
        # Parse response
        response_text = str(response)
        
        # Try to extract JSON from response
        try:
            # Find JSON in response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                result = json.loads(json_str)
                return {
                    "decision": result.get("decision", "inconclusive"),
                    "confidence": float(result.get("confidence", 0)),
                    "reasoning": result.get("reasoning", ""),
                    "scores_detected": result.get("scores_detected", "N/A")
                }
        except json.JSONDecodeError:
            pass
        
        # Fallback if JSON parsing fails
        return {
            "decision": "inconclusive",
            "confidence": 0,
            "reasoning": f"AI analysis completed but could not parse result: {response_text[:200]}"
        }
        
    except Exception as e:
        logging.error(f"AI dispute analysis error: {e}")
        return {
            "decision": "inconclusive",
            "confidence": 0,
            "reasoning": f"AI analysis error: {str(e)}"
        }

async def process_dispute_after_deadline(dispute_id: str, dispute_type: str = "match"):
    """Background task to process dispute after evidence deadline"""
    await asyncio.sleep(DISPUTE_EVIDENCE_WINDOW_HOURS * 3600)  # Wait 1 hour
    
    collection = db.disputes if dispute_type == "match" else db.tournament_disputes
    dispute = await collection.find_one({"id": dispute_id}, {"_id": 0})
    
    if not dispute or dispute.get("status") != "evidence_collection":
        return  # Already resolved or doesn't exist
    
    # Get match/game info
    if dispute_type == "match":
        match = await db.matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
        game_name = match.get("game_name", "Unknown Game") if match else "Unknown Game"
        match_id = dispute["match_id"]
    else:
        tournament = await db.tournaments.find_one({"id": dispute["tournament_id"]}, {"_id": 0})
        game_name = tournament.get("game_name", "Unknown Game") if tournament else "Unknown Game"
        match_id = dispute.get("match_id", "")
    
    # Get evidence from both players
    player1_evidence = dispute.get("player1_evidence", [])
    player2_evidence = dispute.get("player2_evidence", [])
    
    # Run AI analysis
    ai_result = await analyze_dispute_with_ai(
        dispute_id=dispute_id,
        game_name=game_name,
        player1_username=dispute.get("player1_username", "Player 1"),
        player1_evidence=player1_evidence,
        player2_username=dispute.get("player2_username", "Player 2"),
        player2_evidence=player2_evidence
    )
    
    # Get player info for emails
    player1 = await db.users.find_one({"id": dispute["player1_id"]}, {"_id": 0, "email": 1, "username": 1})
    player2 = await db.users.find_one({"id": dispute["player2_id"]}, {"_id": 0, "email": 1, "username": 1})
    
    # Update dispute with AI decision
    if ai_result["decision"] != "inconclusive" and ai_result["confidence"] >= 0.7:
        # AI is confident - auto-resolve
        winner_id = dispute["player1_id"] if ai_result["decision"] == "player1" else dispute["player2_id"]
        loser_id = dispute["player2_id"] if ai_result["decision"] == "player1" else dispute["player1_id"]
        
        await collection.update_one(
            {"id": dispute_id},
            {"$set": {
                "status": "resolved_by_ai",
                "ai_decision": ai_result["decision"],
                "ai_confidence": ai_result["confidence"],
                "ai_reasoning": ai_result["reasoning"],
                "winner_id": winner_id,
                "resolved_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Complete the match with AI decision
        if dispute_type == "match":
            await complete_match_from_dispute(dispute["match_id"], winner_id, f"AI Decision: {ai_result['reasoning']}")
            
            # Calculate prize for email
            if match:
                total_pot = match["bet_amount"] * 2
                platform_fee = total_pot * PLATFORM_FEE_PERCENT
                winner_prize = total_pot - platform_fee
            else:
                winner_prize = 0
        else:
            await complete_tournament_match_from_dispute(dispute, winner_id, f"AI Decision: {ai_result['reasoning']}")
            winner_prize = 0  # Tournament prizes handled separately
        
        # Send email notifications to both players
        if player1 and player2:
            winner_player = player1 if winner_id == dispute["player1_id"] else player2
            loser_player = player2 if winner_id == dispute["player1_id"] else player1
            
            # Email to winner
            asyncio.create_task(send_dispute_resolved_email(
                winner_player["email"],
                winner_player["username"],
                game_name,
                True,
                loser_player["username"],
                ai_result["reasoning"],
                winner_prize,
                match_id,
                "ai"
            ))
            
            # Email to loser
            asyncio.create_task(send_dispute_resolved_email(
                loser_player["email"],
                loser_player["username"],
                game_name,
                False,
                winner_player["username"],
                ai_result["reasoning"],
                0,
                match_id,
                "ai"
            ))
        
        logging.info(f"Dispute {dispute_id} resolved by AI: {ai_result['decision']}")
    else:
        # AI inconclusive - escalate to admin
        await collection.update_one(
            {"id": dispute_id},
            {"$set": {
                "status": "pending_admin",
                "ai_decision": ai_result["decision"],
                "ai_confidence": ai_result["confidence"],
                "ai_reasoning": ai_result["reasoning"],
                "escalated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Send escalation emails to both players
        if player1:
            asyncio.create_task(send_dispute_escalated_email(
                player1["email"],
                player1["username"],
                game_name,
                match_id
            ))
        if player2:
            asyncio.create_task(send_dispute_escalated_email(
                player2["email"],
                player2["username"],
                game_name,
                match_id
            ))
        
        logging.info(f"Dispute {dispute_id} escalated to admin - AI inconclusive")

async def complete_match_from_dispute(match_id: str, winner_id: str, resolution_notes: str):
    """Complete a 1v1 match after dispute resolution"""
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        return
    
    loser_id = match["opponent_id"] if winner_id == match["creator_id"] else match["creator_id"]
    total_pot = match["bet_amount"] * 2
    platform_fee = total_pot * PLATFORM_FEE_PERCENT
    winner_prize = total_pot - platform_fee
    
    # Update winner
    await db.users.update_one(
        {"id": winner_id},
        {"$inc": {"wallet_balance": winner_prize, "total_earnings": winner_prize, "total_wins": 1}}
    )
    
    # Update loser
    await db.users.update_one(
        {"id": loser_id},
        {"$inc": {"total_losses": 1}}
    )
    
    # Update match
    await db.matches.update_one(
        {"id": match_id},
        {"$set": {
            "status": "completed",
            "winner_id": winner_id,
            "resolution_notes": resolution_notes,
            "completed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Record platform earnings
    await db.platform_earnings.insert_one({
        "id": str(uuid.uuid4()),
        "match_id": match_id,
        "amount": platform_fee,
        "type": "match_fee",
        "created_at": datetime.now(timezone.utc).isoformat()
    })

async def complete_tournament_match_from_dispute(dispute: dict, winner_id: str, resolution_notes: str):
    """Complete a tournament bracket match after dispute resolution"""
    match = await db.bracket_matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
    if not match:
        return
    
    winner = await db.users.find_one({"id": winner_id}, {"_id": 0, "username": 1})
    winner_username = winner["username"] if winner else "Unknown"
    
    # Update match
    await db.bracket_matches.update_one(
        {"id": dispute["match_id"]},
        {"$set": {
            "winner_id": winner_id,
            "status": "completed",
            "resolution_notes": resolution_notes,
            "completed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Advance winner
    updated_match = await db.bracket_matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
    await advance_winner(updated_match, winner_username)
    
    # Check if tournament complete
    tournament = await db.tournaments.find_one({"id": dispute["tournament_id"]}, {"_id": 0})
    if tournament and not updated_match.get("next_match_id"):
        # Finals completed
        prize_pool = tournament["prize_pool"]
        await db.users.update_one(
            {"id": winner_id},
            {"$inc": {"wallet_balance": prize_pool, "total_earnings": prize_pool, "total_wins": 1}}
        )
        
        await db.tournaments.update_one(
            {"id": dispute["tournament_id"]},
            {"$set": {
                "status": "completed",
                "winner_id": winner_id,
                "winner_username": winner_username,
                "completed_at": datetime.now(timezone.utc).isoformat()
            }}
        )

@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Request a password reset email"""
    user = await db.users.find_one({"email": request.email}, {"_id": 0})
    
    # Always return success to prevent email enumeration
    if not user:
        return {"message": "If an account with that email exists, a reset link has been sent"}
    
    # Generate reset token
    reset_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    
    # Store reset token in database
    await db.password_resets.delete_many({"user_id": user["id"]})  # Remove old tokens
    await db.password_resets.insert_one({
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "token": reset_token,
        "expires_at": expires_at.isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    # Send email
    email_sent = send_password_reset_email(user["email"], reset_token, user["username"])
    
    if not email_sent and SENDGRID_API_KEY:
        logging.warning(f"Failed to send reset email to {user['email']}")
    
    return {"message": "If an account with that email exists, a reset link has been sent"}

@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    """Reset password using the token from email"""
    # Find reset token
    reset_record = await db.password_resets.find_one({"token": request.token}, {"_id": 0})
    
    if not reset_record:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    
    # Check if token is expired
    expires_at = datetime.fromisoformat(reset_record["expires_at"].replace('Z', '+00:00'))
    if datetime.now(timezone.utc) > expires_at:
        await db.password_resets.delete_one({"token": request.token})
        raise HTTPException(status_code=400, detail="Reset token has expired")
    
    # Update password
    new_password_hash = hash_password(request.new_password)
    await db.users.update_one(
        {"id": reset_record["user_id"]},
        {"$set": {"password": new_password_hash}}
    )
    
    # Delete used token
    await db.password_resets.delete_one({"token": request.token})
    
    return {"message": "Password has been reset successfully"}

@api_router.get("/auth/verify-reset-token")
async def verify_reset_token(token: str):
    """Verify if a reset token is valid"""
    reset_record = await db.password_resets.find_one({"token": token}, {"_id": 0})
    
    if not reset_record:
        raise HTTPException(status_code=400, detail="Invalid reset token")
    
    expires_at = datetime.fromisoformat(reset_record["expires_at"].replace('Z', '+00:00'))
    if datetime.now(timezone.utc) > expires_at:
        await db.password_resets.delete_one({"token": token})
        raise HTTPException(status_code=400, detail="Reset token has expired")
    
    return {"valid": True}

# ============ ADMIN AUTH ============

@api_router.post("/admin/login")
async def admin_login(login: AdminLogin):
    if login.secret != ADMIN_SECRET:
        raise HTTPException(status_code=401, detail="Invalid admin secret")
    token = create_token("admin", is_admin=True)
    return {"access_token": token, "token_type": "bearer"}

# ============ SUPPORT AUTH ============

@api_router.post("/support/login")
async def support_login(login: SupportLogin):
    """Login for customer support staff"""
    if login.secret != SUPPORT_SECRET:
        raise HTTPException(status_code=401, detail="Invalid support secret")
    token = create_token("support", is_support=True)
    return {"access_token": token, "token_type": "bearer"}

# ============ FILE UPLOAD ============

def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@api_router.post("/upload/image")
async def upload_image(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload an image file for chat proof"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    if not allowed_file(file.filename):
        raise HTTPException(status_code=400, detail="File type not allowed. Use PNG, JPG, JPEG, GIF, or WEBP")
    
    # Read file content
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Max 10MB")
    
    # Generate unique filename
    ext = file.filename.rsplit('.', 1)[1].lower()
    unique_filename = f"{uuid.uuid4()}.{ext}"
    file_path = UPLOAD_DIR / unique_filename
    
    # Save file
    with open(file_path, "wb") as f:
        f.write(content)
    
    # Return the URL
    image_url = f"/api/uploads/{unique_filename}"
    
    return {
        "success": True,
        "image_url": image_url,
        "filename": unique_filename
    }

@api_router.get("/uploads/{filename}")
async def get_uploaded_file(filename: str):
    """Serve uploaded files"""
    file_path = UPLOAD_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)

# ============ GAMES ROUTES ============

@api_router.get("/games")
async def get_games(popular_only: bool = False, platform: str = None):
    """Get all games, optionally filtered by popularity or platform"""
    games = PS_GAMES
    if platform:
        games = [g for g in games if g.get("platform", "").lower() == platform.lower()]
    if popular_only:
        games = [g for g in games if g.get("popular", False)]
    return games

@api_router.get("/games/categories")
async def get_game_categories(platform: str = None):
    """Get games grouped by category, optionally filtered by platform"""
    categories = {}
    for game in PS_GAMES:
        if platform and game.get("platform", "").lower() != platform.lower():
            continue
        cat = game["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(game)
    return categories

@api_router.get("/games/platforms")
async def get_platforms():
    """Get list of available platforms"""
    platforms = list(set(g.get("platform", "Unknown") for g in PS_GAMES))
    return sorted(platforms)

# ============ MATCHES ROUTES ============

@api_router.post("/matches", response_model=MatchResponse)
async def create_match(match: MatchCreate, current_user: dict = Depends(get_current_user)):
    if current_user["wallet_balance"] < match.bet_amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    match_id = str(uuid.uuid4())
    match_doc = {
        "id": match_id,
        "game_id": match.game_id,
        "game_name": get_game_name(match.game_id),
        "creator_id": current_user["id"],
        "creator_username": current_user["username"],
        "opponent_id": None,
        "opponent_username": None,
        "bet_amount": match.bet_amount,
        "match_type": match.match_type,
        "status": "open",
        "winner_id": None,
        "description": match.description,
        "creator_proof": None,
        "opponent_proof": None,
        "creator_reported_winner": None,
        "opponent_reported_winner": None,
        "platform_fee": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"wallet_balance": -match.bet_amount}}
    )
    await db.matches.insert_one(match_doc)
    return MatchResponse(**match_doc)

@api_router.get("/matches", response_model=List[MatchResponse])
async def get_matches(status: Optional[str] = None, game_id: Optional[str] = None):
    query = {}
    if status:
        query["status"] = status
    if game_id:
        query["game_id"] = game_id
    matches = await db.matches.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [MatchResponse(**m) for m in matches]

@api_router.get("/matches/{match_id}", response_model=MatchResponse)
async def get_match(match_id: str):
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return MatchResponse(**match)

@api_router.post("/matches/{match_id}/join", response_model=MatchResponse)
async def join_match(match_id: str, current_user: dict = Depends(get_current_user)):
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if match["status"] != "open":
        raise HTTPException(status_code=400, detail="Match not open")
    if match["creator_id"] == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot join your own match")
    if current_user["wallet_balance"] < match["bet_amount"]:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"wallet_balance": -match["bet_amount"]}}
    )
    
    await db.matches.update_one(
        {"id": match_id},
        {"$set": {
            "opponent_id": current_user["id"],
            "opponent_username": current_user["username"],
            "status": "in_progress"
        }}
    )
    
    # Send email notification to match creator
    creator = await db.users.find_one({"id": match["creator_id"]}, {"_id": 0, "email": 1, "username": 1})
    if creator:
        asyncio.create_task(send_match_joined_email(
            creator["email"],
            creator["username"],
            current_user["username"],
            match["game_name"],
            match["bet_amount"],
            match_id
        ))
    
    # Send real-time notification via WebSocket
    await notify_user(match["creator_id"], "match_joined", {
        "match_id": match_id,
        "opponent_username": current_user["username"],
        "game_name": match["game_name"]
    })
    
    updated = await db.matches.find_one({"id": match_id}, {"_id": 0})
    return MatchResponse(**updated)

# ============ WINNER VERIFICATION SYSTEM ============

@api_router.post("/matches/{match_id}/submit-result")
async def submit_match_result(
    match_id: str, 
    submission: ProofSubmission,
    current_user: dict = Depends(get_current_user)
):
    """
    Players submit their result claim with optional proof.
    If both players agree on winner, match is auto-completed.
    If they disagree, match goes to dispute.
    """
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if match["status"] != "in_progress":
        raise HTTPException(status_code=400, detail="Match not in progress")
    
    is_creator = current_user["id"] == match["creator_id"]
    is_opponent = current_user["id"] == match["opponent_id"]
    
    if not is_creator and not is_opponent:
        raise HTTPException(status_code=403, detail="Not a participant")
    
    # Determine who they're reporting as winner
    if submission.reported_winner == "self":
        reported_winner_id = current_user["id"]
    elif submission.reported_winner == "opponent":
        reported_winner_id = match["opponent_id"] if is_creator else match["creator_id"]
    else:
        raise HTTPException(status_code=400, detail="Invalid winner selection")
    
    # Update the match with this player's submission
    update_data = {}
    current_time = datetime.now(timezone.utc).isoformat()
    
    if is_creator:
        update_data["creator_reported_winner"] = reported_winner_id
        update_data["creator_proof"] = submission.proof_url or submission.proof_description
        update_data["creator_submitted_at"] = current_time
    else:
        update_data["opponent_reported_winner"] = reported_winner_id
        update_data["opponent_proof"] = submission.proof_url or submission.proof_description
        update_data["opponent_submitted_at"] = current_time
    
    # Track first submission time for 40-minute response timer
    if not match.get("first_result_submitted_at"):
        update_data["first_result_submitted_at"] = current_time
    
    await db.matches.update_one({"id": match_id}, {"$set": update_data})
    
    # Send email to opponent about result submission
    opponent_id = match["opponent_id"] if is_creator else match["creator_id"]
    opponent = await db.users.find_one({"id": opponent_id}, {"_id": 0, "email": 1, "username": 1})
    claimed_winner_name = current_user["username"] if submission.reported_winner == "self" else opponent["username"]
    if opponent:
        asyncio.create_task(send_match_result_submitted_email(
            opponent["email"],
            opponent["username"],
            current_user["username"],
            match["game_name"],
            claimed_winner_name,
            match_id
        ))
    
    # Check if both players have submitted
    updated_match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    creator_reported = updated_match.get("creator_reported_winner")
    opponent_reported = updated_match.get("opponent_reported_winner")
    
    if creator_reported and opponent_reported:
        if creator_reported == opponent_reported:
            # Both agree - auto-complete match
            winner_id = creator_reported
            await complete_match(match_id, winner_id)
            return {"message": "Both players agree! Match completed.", "winner_id": winner_id}
        else:
            # Disagreement - create automatic dispute with AI analysis
            await db.matches.update_one({"id": match_id}, {"$set": {"status": "disputed"}})
            
            # Get usernames
            creator = await db.users.find_one({"id": updated_match["creator_id"]}, {"_id": 0, "username": 1})
            opponent = await db.users.find_one({"id": updated_match["opponent_id"]}, {"_id": 0, "username": 1})
            
            # Create enhanced dispute for AI resolution
            dispute_id = str(uuid.uuid4())
            evidence_deadline = (datetime.now(timezone.utc) + timedelta(hours=DISPUTE_EVIDENCE_WINDOW_HOURS)).isoformat()
            
            dispute_doc = {
                "id": dispute_id,
                "match_id": match_id,
                "reporter_id": "system",
                "reporter_username": "Auto-Dispute",
                "reason": f"Players disagree on winner",
                "player1_id": updated_match["creator_id"],
                "player1_username": creator["username"] if creator else "Player 1",
                "player2_id": updated_match["opponent_id"],
                "player2_username": opponent["username"] if opponent else "Player 2",
                "player1_evidence": [],
                "player2_evidence": [],
                "status": "evidence_collection",  # New status for AI dispute
                "evidence_deadline": evidence_deadline,
                "ai_decision": None,
                "ai_confidence": None,
                "ai_reasoning": None,
                "resolution": None,
                "admin_notes": None,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.disputes.insert_one(dispute_doc)
            
            # Schedule AI analysis after evidence window
            asyncio.create_task(process_dispute_after_deadline(dispute_id, "match"))
            
            return {
                "message": "Players disagree. You have 1 hour to submit evidence (screenshots). AI will analyze and decide.",
                "dispute_id": dispute_id,
                "evidence_deadline": evidence_deadline,
                "status": "evidence_collection"
            }
    
    return {"message": "Result submitted. Waiting for opponent's submission."}

async def complete_match(match_id: str, winner_id: str):
    """Complete match and distribute winnings"""
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        return
    
    total_pot = match["bet_amount"] * 2
    platform_fee = total_pot * PLATFORM_FEE_PERCENT
    winner_prize = total_pot - platform_fee
    
    loser_id = match["creator_id"] if winner_id == match["opponent_id"] else match["opponent_id"]
    
    await db.matches.update_one(
        {"id": match_id},
        {"$set": {
            "status": "completed",
            "winner_id": winner_id,
            "platform_fee": platform_fee
        }}
    )
    
    await db.users.update_one(
        {"id": winner_id},
        {"$inc": {"wallet_balance": winner_prize, "total_wins": 1, "total_earnings": winner_prize}}
    )
    await db.users.update_one(
        {"id": loser_id},
        {"$inc": {"total_losses": 1}}
    )
    
    # Record platform earnings
    await db.platform_earnings.insert_one({
        "id": str(uuid.uuid4()),
        "match_id": match_id,
        "amount": platform_fee,
        "type": "match_fee",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    # Send email notifications to both players
    winner = await db.users.find_one({"id": winner_id}, {"_id": 0, "email": 1, "username": 1})
    loser = await db.users.find_one({"id": loser_id}, {"_id": 0, "email": 1, "username": 1})
    
    if winner:
        asyncio.create_task(send_match_completed_email(
            winner["email"],
            winner["username"],
            match["game_name"],
            winner["username"],
            winner_prize,
            True,
            match_id
        ))
    
    if loser:
        asyncio.create_task(send_match_completed_email(
            loser["email"],
            loser["username"],
            match["game_name"],
            winner["username"] if winner else "Unknown",
            0,
            False,
            match_id
        ))

@api_router.post("/matches/{match_id}/cancel")
async def cancel_match(match_id: str, current_user: dict = Depends(get_current_user)):
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if match["status"] != "open":
        raise HTTPException(status_code=400, detail="Can only cancel open matches")
    if match["creator_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not the creator")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"wallet_balance": match["bet_amount"]}}
    )
    await db.matches.update_one({"id": match_id}, {"$set": {"status": "cancelled"}})
    return {"message": "Match cancelled, funds returned"}

# ============ MY MATCHES ============

@api_router.get("/my/matches", response_model=List[MatchResponse])
async def get_my_matches(current_user: dict = Depends(get_current_user)):
    matches = await db.matches.find(
        {"$or": [{"creator_id": current_user["id"]}, {"opponent_id": current_user["id"]}]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return [MatchResponse(**m) for m in matches]

# ============ TOURNAMENTS ROUTES ============

@api_router.post("/tournaments", response_model=TournamentResponse)
async def create_tournament(tournament: TournamentCreate, current_user: dict = Depends(get_current_user)):
    if current_user["wallet_balance"] < tournament.entry_fee:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    tournament_id = str(uuid.uuid4())
    tournament_doc = {
        "id": tournament_id,
        "name": tournament.name,
        "game_id": tournament.game_id,
        "game_name": get_game_name(tournament.game_id),
        "creator_id": current_user["id"],
        "entry_fee": tournament.entry_fee,
        "prize_pool": tournament.entry_fee,
        "max_participants": tournament.max_participants,
        "participants": [current_user["id"]],
        "participant_usernames": [current_user["username"]],
        "status": "open",
        "winner_id": None,
        "description": tournament.description,
        "start_time": tournament.start_time,
        "platform_fee": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"wallet_balance": -tournament.entry_fee}}
    )
    await db.tournaments.insert_one(tournament_doc)
    return TournamentResponse(**tournament_doc)

@api_router.get("/tournaments", response_model=List[TournamentResponse])
async def get_tournaments(status: Optional[str] = None, game_id: Optional[str] = None):
    query = {}
    if status:
        query["status"] = status
    if game_id:
        query["game_id"] = game_id
    tournaments = await db.tournaments.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [TournamentResponse(**t) for t in tournaments]

@api_router.get("/tournaments/{tournament_id}", response_model=TournamentResponse)
async def get_tournament(tournament_id: str):
    tournament = await db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    return TournamentResponse(**tournament)

@api_router.post("/tournaments/{tournament_id}/join", response_model=TournamentResponse)
async def join_tournament(tournament_id: str, current_user: dict = Depends(get_current_user)):
    tournament = await db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    if tournament["status"] != "open":
        raise HTTPException(status_code=400, detail="Tournament not open")
    if current_user["id"] in tournament["participants"]:
        raise HTTPException(status_code=400, detail="Already joined")
    if len(tournament["participants"]) >= tournament["max_participants"]:
        raise HTTPException(status_code=400, detail="Tournament full")
    if current_user["wallet_balance"] < tournament["entry_fee"]:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"wallet_balance": -tournament["entry_fee"]}}
    )
    
    await db.tournaments.update_one(
        {"id": tournament_id},
        {
            "$push": {
                "participants": current_user["id"],
                "participant_usernames": current_user["username"]
            },
            "$inc": {"prize_pool": tournament["entry_fee"]}
        }
    )
    
    updated = await db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
    return TournamentResponse(**updated)

@api_router.post("/tournaments/{tournament_id}/cancel")
async def cancel_tournament(tournament_id: str, current_user: dict = Depends(get_current_user)):
    """Cancel an open tournament - only creator can cancel if no one else has joined"""
    tournament = await db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    
    # Only creator can cancel
    if tournament["creator_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only the creator can cancel this tournament")
    
    # Can only cancel open tournaments
    if tournament["status"] != "open":
        raise HTTPException(status_code=400, detail="Can only cancel open tournaments")
    
    # Can only cancel if only the creator has joined (no other participants)
    participants = tournament["participants"]
    if len(participants) > 1:
        raise HTTPException(
            status_code=400, 
            detail="Cannot cancel - other players have already joined. You can only cancel before anyone else joins."
        )
    
    # Refund the creator (only participant)
    entry_fee = tournament["entry_fee"]
    for participant_id in participants:
        await db.users.update_one(
            {"id": participant_id},
            {"$inc": {"wallet_balance": entry_fee}}
        )
    
    # Update tournament status
    await db.tournaments.update_one(
        {"id": tournament_id},
        {
            "$set": {
                "status": "cancelled",
                "cancelled_at": datetime.now(timezone.utc).isoformat(),
                "cancelled_by": current_user["id"]
            }
        }
    )
    
    return {
        "message": "Tournament cancelled successfully",
        "refunded_participants": len(participants),
        "refund_amount_each": entry_fee
    }

# ============ TOURNAMENT BRACKET SYSTEM ============

def calculate_rounds(num_participants: int) -> int:
    """Calculate number of rounds needed for single elimination"""
    return math.ceil(math.log2(num_participants))

def get_next_power_of_2(n: int) -> int:
    """Get the next power of 2 >= n"""
    return 2 ** math.ceil(math.log2(n))

async def generate_bracket(tournament_id: str, participants: List[str]) -> List[dict]:
    """Generate single elimination bracket matches"""
    # Shuffle participants for random seeding
    shuffled = participants.copy()
    random.shuffle(shuffled)
    
    # Get usernames
    usernames = {}
    for pid in shuffled:
        user = await db.users.find_one({"id": pid}, {"_id": 0, "username": 1})
        usernames[pid] = user["username"] if user else "Unknown"
    
    num_participants = len(shuffled)
    bracket_size = get_next_power_of_2(num_participants)
    total_rounds = calculate_rounds(bracket_size)
    
    all_matches = []
    match_counter = 0
    
    # Create all rounds
    matches_per_round = bracket_size // 2
    
    for round_num in range(1, total_rounds + 1):
        for match_num in range(matches_per_round):
            match_counter += 1
            match_id = str(uuid.uuid4())
            
            match_doc = {
                "id": match_id,
                "tournament_id": tournament_id,
                "round_number": round_num,
                "match_number": match_num + 1,
                "player1_id": None,
                "player1_username": None,
                "player2_id": None,
                "player2_username": None,
                "winner_id": None,
                "status": "pending",
                "next_match_id": None,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            all_matches.append(match_doc)
        
        matches_per_round = matches_per_round // 2
    
    # Link matches to next round matches
    for i, match in enumerate(all_matches):
        if match["round_number"] < total_rounds:
            # Find the next round match
            next_round_matches = [m for m in all_matches if m["round_number"] == match["round_number"] + 1]
            next_match_index = match["match_number"] // 2
            if next_match_index < len(next_round_matches):
                match["next_match_id"] = next_round_matches[next_match_index]["id"]
    
    # Assign players to first round
    first_round_matches = [m for m in all_matches if m["round_number"] == 1]
    player_index = 0
    
    for match in first_round_matches:
        if player_index < len(shuffled):
            match["player1_id"] = shuffled[player_index]
            match["player1_username"] = usernames[shuffled[player_index]]
            player_index += 1
        if player_index < len(shuffled):
            match["player2_id"] = shuffled[player_index]
            match["player2_username"] = usernames[shuffled[player_index]]
            player_index += 1
        
        # If both players assigned, mark as ready
        if match["player1_id"] and match["player2_id"]:
            match["status"] = "ready"
        # If only one player (bye), auto-advance
        elif match["player1_id"] and not match["player2_id"]:
            match["status"] = "completed"
            match["winner_id"] = match["player1_id"]
    
    # Insert all matches
    if all_matches:
        await db.bracket_matches.insert_many(all_matches)
    
    # Handle first round byes - advance winners
    for match in first_round_matches:
        if match["status"] == "completed" and match["winner_id"]:
            await advance_winner(match, usernames.get(match["winner_id"], "Unknown"))
    
    return all_matches

async def advance_winner(completed_match: dict, winner_username: str):
    """Advance winner to next match in bracket"""
    if not completed_match.get("next_match_id"):
        return  # Finals, no next match
    
    next_match = await db.bracket_matches.find_one(
        {"id": completed_match["next_match_id"]},
        {"_id": 0}
    )
    
    if not next_match:
        return
    
    # Determine which slot (player1 or player2) based on match number
    if completed_match["match_number"] % 2 == 1:
        # Odd match number -> player1 slot
        await db.bracket_matches.update_one(
            {"id": next_match["id"]},
            {"$set": {
                "player1_id": completed_match["winner_id"],
                "player1_username": winner_username
            }}
        )
    else:
        # Even match number -> player2 slot
        await db.bracket_matches.update_one(
            {"id": next_match["id"]},
            {"$set": {
                "player2_id": completed_match["winner_id"],
                "player2_username": winner_username
            }}
        )
    
    # Check if next match is ready (both players assigned)
    updated_next = await db.bracket_matches.find_one({"id": next_match["id"]}, {"_id": 0})
    if updated_next["player1_id"] and updated_next["player2_id"]:
        await db.bracket_matches.update_one(
            {"id": next_match["id"]},
            {"$set": {"status": "ready"}}
        )

@api_router.post("/tournaments/{tournament_id}/start")
async def start_tournament(tournament_id: str, current_user: dict = Depends(get_current_user)):
    """Start a tournament and generate the bracket"""
    tournament = await db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    
    if tournament["creator_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Only the creator can start this tournament")
    
    if tournament["status"] != "open":
        raise HTTPException(status_code=400, detail="Tournament is not open for starting")
    
    participants = tournament["participants"]
    if len(participants) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 participants to start")
    
    # Generate bracket
    bracket_matches = await generate_bracket(tournament_id, participants)
    total_rounds = calculate_rounds(get_next_power_of_2(len(participants)))
    
    # Update tournament
    await db.tournaments.update_one(
        {"id": tournament_id},
        {"$set": {
            "status": "in_progress",
            "current_round": 1,
            "total_rounds": total_rounds,
            "started_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Send email notifications to all participants
    game_name = tournament.get("game_name", "Unknown Game")
    for participant_id in participants:
        participant = await db.users.find_one({"id": participant_id}, {"_id": 0, "email": 1, "username": 1})
        if participant:
            asyncio.create_task(send_tournament_started_email(
                participant["email"],
                participant["username"],
                tournament["name"],
                game_name,
                tournament["prize_pool"],
                tournament_id
            ))
    
    return {
        "message": "Tournament started!",
        "total_rounds": total_rounds,
        "matches_created": len(bracket_matches),
        "first_round_matches": len([m for m in bracket_matches if m["round_number"] == 1])
    }

@api_router.get("/tournaments/{tournament_id}/bracket")
async def get_tournament_bracket(tournament_id: str):
    """Get the bracket for a tournament"""
    tournament = await db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    
    matches = await db.bracket_matches.find(
        {"tournament_id": tournament_id},
        {"_id": 0}
    ).sort([("round_number", 1), ("match_number", 1)]).to_list(100)
    
    # Group by rounds
    rounds = {}
    for match in matches:
        round_num = match["round_number"]
        if round_num not in rounds:
            rounds[round_num] = []
        rounds[round_num].append(match)
    
    return {
        "tournament_id": tournament_id,
        "status": tournament["status"],
        "current_round": tournament.get("current_round", 0),
        "total_rounds": tournament.get("total_rounds", 0),
        "rounds": rounds
    }

@api_router.post("/tournaments/{tournament_id}/matches/{match_id}/report")
async def report_bracket_match_result(
    tournament_id: str,
    match_id: str,
    winner_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Report the result of a bracket match - requires both players to agree"""
    match = await db.bracket_matches.find_one(
        {"id": match_id, "tournament_id": tournament_id},
        {"_id": 0}
    )
    
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    if match["status"] == "completed":
        raise HTTPException(status_code=400, detail="Match already completed")
    
    if match["status"] == "disputed":
        raise HTTPException(status_code=400, detail="Match is under dispute - waiting for admin resolution")
    
    if match["status"] not in ["ready", "in_progress"]:
        raise HTTPException(status_code=400, detail="Match not ready to report")
    
    # Verify reporter is a participant
    is_player1 = current_user["id"] == match["player1_id"]
    is_player2 = current_user["id"] == match["player2_id"]
    
    if not is_player1 and not is_player2:
        raise HTTPException(status_code=403, detail="Only match participants can report results")
    
    # Verify winner is a participant
    if winner_id not in [match["player1_id"], match["player2_id"]]:
        raise HTTPException(status_code=400, detail="Winner must be a match participant")
    
    # Update match to in_progress if first report
    if match["status"] == "ready":
        await db.bracket_matches.update_one(
            {"id": match_id},
            {"$set": {"status": "in_progress"}}
        )
    
    # Record this player's reported winner
    update_field = "player1_reported_winner" if is_player1 else "player2_reported_winner"
    await db.bracket_matches.update_one(
        {"id": match_id},
        {"$set": {update_field: winner_id}}
    )
    
    # Fetch updated match
    match = await db.bracket_matches.find_one({"id": match_id}, {"_id": 0})
    
    player1_report = match.get("player1_reported_winner")
    player2_report = match.get("player2_reported_winner")
    
    # Check if both players have reported
    if player1_report and player2_report:
        if player1_report == player2_report:
            # Both agree! Complete the match
            agreed_winner_id = player1_report
            winner = await db.users.find_one({"id": agreed_winner_id}, {"_id": 0, "username": 1})
            winner_username = winner["username"] if winner else "Unknown"
            
            await db.bracket_matches.update_one(
                {"id": match_id},
                {"$set": {
                    "winner_id": agreed_winner_id,
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            
            # Advance winner to next match
            updated_match = await db.bracket_matches.find_one({"id": match_id}, {"_id": 0})
            await advance_winner(updated_match, winner_username)
            
            # Check if tournament is complete
            tournament = await db.tournaments.find_one({"id": tournament_id}, {"_id": 0})
            if not updated_match.get("next_match_id"):
                # Finals! Award prize
                prize_pool = tournament["prize_pool"]
                await db.users.update_one(
                    {"id": agreed_winner_id},
                    {"$inc": {"wallet_balance": prize_pool, "total_earnings": prize_pool, "total_wins": 1}}
                )
                
                await db.tournaments.update_one(
                    {"id": tournament_id},
                    {"$set": {
                        "status": "completed",
                        "winner_id": agreed_winner_id,
                        "winner_username": winner_username,
                        "completed_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                
                # Update losers' stats
                for pid in tournament["participants"]:
                    if pid != agreed_winner_id:
                        await db.users.update_one({"id": pid}, {"$inc": {"total_losses": 1}})
                
                return {
                    "message": "Tournament complete! You are the champion!",
                    "winner_id": agreed_winner_id,
                    "winner_username": winner_username,
                    "prize_awarded": prize_pool,
                    "status": "tournament_complete"
                }
            
            # Check if round is complete
            current_round = match["round_number"]
            round_matches = await db.bracket_matches.find(
                {"tournament_id": tournament_id, "round_number": current_round},
                {"_id": 0}
            ).to_list(100)
            
            if all(m["status"] == "completed" for m in round_matches):
                await db.tournaments.update_one(
                    {"id": tournament_id},
                    {"$set": {"current_round": current_round + 1}}
                )
            
            return {
                "message": "Both players agree! Match completed.",
                "winner_id": agreed_winner_id,
                "winner_username": winner_username,
                "status": "completed"
            }
        else:
            # Players disagree - create dispute
            await db.bracket_matches.update_one(
                {"id": match_id},
                {"$set": {"status": "disputed"}}
            )
            
            # Create dispute record
            dispute_doc = {
                "id": str(uuid.uuid4()),
                "tournament_id": tournament_id,
                "match_id": match_id,
                "match_type": "tournament",
                "player1_id": match["player1_id"],
                "player1_reported": player1_report,
                "player2_id": match["player2_id"],
                "player2_reported": player2_report,
                "status": "pending",
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.tournament_disputes.insert_one(dispute_doc)
            
            return {
                "message": "Players disagree! Match is now under dispute. Admin will review.",
                "status": "disputed"
            }
    
    # Only one player has reported so far
    opponent_name = match["player2_username"] if is_player1 else match["player1_username"]
    return {
        "message": f"Your result submitted. Waiting for {opponent_name} to confirm.",
        "status": "waiting_for_opponent"
    }

# ============ CHAT ROUTES ============

@api_router.post("/chat", response_model=ChatMessageResponse)
async def send_message(chat: ChatMessage, current_user: dict = Depends(get_current_user)):
    match = await db.matches.find_one({"id": chat.match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if current_user["id"] not in [match["creator_id"], match.get("opponent_id")]:
        raise HTTPException(status_code=403, detail="Not a participant")
    
    # Validate message content
    if not chat.message and not chat.image_url:
        raise HTTPException(status_code=400, detail="Message or image is required")
    
    message_id = str(uuid.uuid4())
    message_doc = {
        "id": message_id,
        "match_id": chat.match_id,
        "user_id": current_user["id"],
        "username": current_user["username"],
        "message": chat.message or "",
        "image_url": chat.image_url,
        "message_type": chat.message_type,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.chat_messages.insert_one(message_doc)
    
    # Broadcast message to all WebSocket connections in the match
    await manager.broadcast_to_match(chat.match_id, {
        "type": "new_message",
        "data": message_doc
    })
    
    return ChatMessageResponse(**message_doc)

@api_router.get("/chat/{match_id}", response_model=List[ChatMessageResponse])
async def get_chat_messages(match_id: str, current_user: dict = Depends(get_current_user)):
    messages = await db.chat_messages.find({"match_id": match_id}, {"_id": 0}).sort("created_at", 1).to_list(100)
    return [ChatMessageResponse(**m) for m in messages]

# ============ WEBSOCKET ENDPOINTS ============

@app.websocket("/ws/match/{match_id}")
async def websocket_match_endpoint(websocket: WebSocket, match_id: str):
    """WebSocket endpoint for real-time match chat and updates"""
    # Get token from query params
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return
    
    # Verify token
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4002, reason="Invalid token")
            return
    except jwt.ExpiredSignatureError:
        await websocket.close(code=4003, reason="Token expired")
        return
    except jwt.InvalidTokenError:
        await websocket.close(code=4004, reason="Invalid token")
        return
    
    # Verify user is a participant in this match
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        await websocket.close(code=4005, reason="Match not found")
        return
    
    if user_id not in [match["creator_id"], match.get("opponent_id")]:
        await websocket.close(code=4006, reason="Not a participant")
        return
    
    # Connect to match room
    await manager.connect(websocket, match_id)
    
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data.get("type") == "chat":
                # Handle chat message
                user = await db.users.find_one({"id": user_id}, {"_id": 0, "username": 1})
                message_id = str(uuid.uuid4())
                message_doc = {
                    "id": message_id,
                    "match_id": match_id,
                    "user_id": user_id,
                    "username": user["username"] if user else "Unknown",
                    "message": message_data.get("message", ""),
                    "image_url": message_data.get("image_url"),
                    "message_type": message_data.get("message_type", "text"),
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await db.chat_messages.insert_one(message_doc)
                
                # Broadcast to all in match
                await manager.broadcast_to_match(match_id, {
                    "type": "new_message",
                    "data": message_doc
                })
            
            elif message_data.get("type") == "ping":
                # Keep-alive ping
                await websocket.send_text(json.dumps({"type": "pong"}))
    
    except WebSocketDisconnect:
        manager.disconnect(websocket, match_id)
    except Exception as e:
        logging.error(f"WebSocket error: {e}")
        manager.disconnect(websocket, match_id)

@app.websocket("/ws/user/{user_id}")
async def websocket_user_endpoint(websocket: WebSocket, user_id: str):
    """WebSocket endpoint for user-specific notifications"""
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        token_user_id = payload.get("sub")
        if token_user_id != user_id:
            await websocket.close(code=4002, reason="Token mismatch")
            return
    except Exception:
        await websocket.close(code=4003, reason="Invalid token")
        return
    
    await manager.connect_user(websocket, user_id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            if message_data.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    
    except WebSocketDisconnect:
        manager.disconnect_user(user_id)
    except Exception as e:
        logging.error(f"User WebSocket error: {e}")
        manager.disconnect_user(user_id)

# ============ DISPUTES ROUTES ============

@api_router.post("/disputes", response_model=DisputeResponse)
async def create_dispute(dispute: DisputeCreate, current_user: dict = Depends(get_current_user)):
    match = await db.matches.find_one({"id": dispute.match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if current_user["id"] not in [match["creator_id"], match.get("opponent_id")]:
        raise HTTPException(status_code=403, detail="Not a participant")
    
    existing = await db.disputes.find_one({"match_id": dispute.match_id})
    if existing:
        raise HTTPException(status_code=400, detail="Dispute already exists for this match")
    
    # Get opponent info
    is_creator = current_user["id"] == match["creator_id"]
    opponent_id = match["opponent_id"] if is_creator else match["creator_id"]
    opponent = await db.users.find_one({"id": opponent_id}, {"_id": 0, "username": 1})
    
    dispute_id = str(uuid.uuid4())
    evidence_deadline = (datetime.now(timezone.utc) + timedelta(hours=DISPUTE_EVIDENCE_WINDOW_HOURS)).isoformat()
    
    # Create enhanced dispute for AI resolution
    dispute_doc = {
        "id": dispute_id,
        "match_id": dispute.match_id,
        "reporter_id": current_user["id"],
        "reporter_username": current_user["username"],
        "reason": dispute.reason,
        "evidence": dispute.evidence,
        "player1_id": match["creator_id"],
        "player1_username": match["creator_username"],
        "player2_id": match["opponent_id"],
        "player2_username": match.get("opponent_username", "Opponent"),
        "player1_evidence": [],
        "player2_evidence": [],
        "status": "evidence_collection",
        "evidence_deadline": evidence_deadline,
        "ai_decision": None,
        "ai_confidence": None,
        "ai_reasoning": None,
        "resolution": None,
        "admin_notes": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.disputes.insert_one(dispute_doc)
    
    await db.matches.update_one({"id": dispute.match_id}, {"$set": {"status": "disputed"}})
    
    # Schedule AI analysis after evidence window
    asyncio.create_task(process_dispute_after_deadline(dispute_id, "match"))
    
    return DisputeResponse(**dispute_doc)

@api_router.get("/disputes", response_model=List[DisputeResponse])
async def get_disputes(current_user: dict = Depends(get_current_user)):
    disputes = await db.disputes.find({"reporter_id": current_user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [DisputeResponse(**d) for d in disputes]

# ============ AI DISPUTE RESOLUTION ENDPOINTS ============

@api_router.get("/disputes/match/{match_id}")
async def get_dispute_for_match(match_id: str, current_user: dict = Depends(get_current_user)):
    """Get dispute details for a specific match (for participants)"""
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    if current_user["id"] not in [match["creator_id"], match.get("opponent_id")]:
        raise HTTPException(status_code=403, detail="Not a participant")
    
    dispute = await db.disputes.find_one({"match_id": match_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="No dispute found for this match")
    
    return dispute

@api_router.post("/disputes/{dispute_id}/submit-evidence")
async def submit_dispute_evidence(
    dispute_id: str,
    description: Optional[str] = Form(None),
    file: UploadFile = File(None),
    current_user: dict = Depends(get_current_user)
):
    """Submit evidence (screenshot) for an AI dispute"""
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    if dispute["status"] != "evidence_collection":
        raise HTTPException(status_code=400, detail="Evidence collection period has ended")
    
    # Check if deadline has passed
    if dispute.get("evidence_deadline"):
        deadline = datetime.fromisoformat(dispute["evidence_deadline"].replace('Z', '+00:00'))
        if datetime.now(timezone.utc) > deadline:
            raise HTTPException(status_code=400, detail="Evidence submission deadline has passed")
    
    # Determine which player this is
    is_player1 = current_user["id"] == dispute.get("player1_id")
    is_player2 = current_user["id"] == dispute.get("player2_id")
    
    if not is_player1 and not is_player2:
        raise HTTPException(status_code=403, detail="Not a participant in this dispute")
    
    image_url = None
    
    # Handle file upload if provided
    if file and file.filename:
        if not allowed_file(file.filename):
            raise HTTPException(status_code=400, detail="File type not allowed. Use PNG, JPG, JPEG, GIF, or WEBP")
        
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File too large. Max 10MB")
        
        ext = file.filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{uuid.uuid4()}.{ext}"
        file_path = UPLOAD_DIR / unique_filename
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        image_url = f"/api/uploads/{unique_filename}"
    
    # Create evidence entry
    evidence_entry = {
        "id": str(uuid.uuid4()),
        "description": description or "",
        "image_url": image_url,
        "submitted_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Add to appropriate player's evidence
    if is_player1:
        await db.disputes.update_one(
            {"id": dispute_id},
            {"$push": {"player1_evidence": evidence_entry}}
        )
    else:
        await db.disputes.update_one(
            {"id": dispute_id},
            {"$push": {"player2_evidence": evidence_entry}}
        )
    
    return {
        "message": "Evidence submitted successfully",
        "evidence_id": evidence_entry["id"],
        "image_url": image_url
    }

@api_router.post("/disputes/{dispute_id}/trigger-ai-analysis")
async def trigger_ai_analysis(dispute_id: str, admin: dict = Depends(get_admin_user)):
    """Admin can trigger AI analysis immediately without waiting for deadline"""
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    if dispute["status"] not in ["evidence_collection", "pending", "pending_admin"]:
        raise HTTPException(status_code=400, detail=f"Cannot analyze dispute in status: {dispute['status']}")
    
    # Get match info
    match = await db.matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
    game_name = match.get("game_name", "Unknown Game") if match else "Unknown Game"
    
    # Get player info for emails
    player1 = await db.users.find_one({"id": dispute["player1_id"]}, {"_id": 0, "email": 1, "username": 1})
    player2 = await db.users.find_one({"id": dispute["player2_id"]}, {"_id": 0, "email": 1, "username": 1})
    
    # Run AI analysis
    ai_result = await analyze_dispute_with_ai(
        dispute_id=dispute_id,
        game_name=game_name,
        player1_username=dispute.get("player1_username", "Player 1"),
        player1_evidence=dispute.get("player1_evidence", []),
        player2_username=dispute.get("player2_username", "Player 2"),
        player2_evidence=dispute.get("player2_evidence", [])
    )
    
    # Update dispute with AI result
    if ai_result["decision"] != "inconclusive" and ai_result["confidence"] >= 0.7:
        winner_id = dispute["player1_id"] if ai_result["decision"] == "player1" else dispute["player2_id"]
        loser_id = dispute["player2_id"] if ai_result["decision"] == "player1" else dispute["player1_id"]
        
        await db.disputes.update_one(
            {"id": dispute_id},
            {"$set": {
                "status": "resolved_by_ai",
                "ai_decision": ai_result["decision"],
                "ai_confidence": ai_result["confidence"],
                "ai_reasoning": ai_result["reasoning"],
                "winner_id": winner_id,
                "resolved_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Complete the match
        await complete_match_from_dispute(dispute["match_id"], winner_id, f"AI Decision: {ai_result['reasoning']}")
        
        # Calculate prize and send email notifications
        if match:
            total_pot = match["bet_amount"] * 2
            platform_fee = total_pot * PLATFORM_FEE_PERCENT
            winner_prize = total_pot - platform_fee
        else:
            winner_prize = 0
        
        # Send email notifications to both players
        if player1 and player2:
            winner_player = player1 if winner_id == dispute["player1_id"] else player2
            loser_player = player2 if winner_id == dispute["player1_id"] else player1
            
            # Email to winner
            asyncio.create_task(send_dispute_resolved_email(
                winner_player["email"],
                winner_player["username"],
                game_name,
                True,
                loser_player["username"],
                ai_result["reasoning"],
                winner_prize,
                dispute["match_id"],
                "ai"
            ))
            
            # Email to loser
            asyncio.create_task(send_dispute_resolved_email(
                loser_player["email"],
                loser_player["username"],
                game_name,
                False,
                winner_player["username"],
                ai_result["reasoning"],
                0,
                dispute["match_id"],
                "ai"
            ))
        
        return {
            "message": "AI resolved the dispute",
            "decision": ai_result["decision"],
            "confidence": ai_result["confidence"],
            "reasoning": ai_result["reasoning"],
            "winner_id": winner_id
        }
    else:
        await db.disputes.update_one(
            {"id": dispute_id},
            {"$set": {
                "status": "pending_admin",
                "ai_decision": ai_result["decision"],
                "ai_confidence": ai_result["confidence"],
                "ai_reasoning": ai_result["reasoning"],
                "escalated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Send escalation emails to both players
        if player1:
            asyncio.create_task(send_dispute_escalated_email(
                player1["email"],
                player1["username"],
                game_name,
                dispute["match_id"]
            ))
        if player2:
            asyncio.create_task(send_dispute_escalated_email(
                player2["email"],
                player2["username"],
                game_name,
                dispute["match_id"]
            ))
        
        return {
            "message": "AI was inconclusive - requires admin review",
            "decision": ai_result["decision"],
            "confidence": ai_result["confidence"],
            "reasoning": ai_result["reasoning"]
        }

@api_router.get("/matches/{match_id}/result-status")
async def get_match_result_status(match_id: str, current_user: dict = Depends(get_current_user)):
    """Get the result submission status including 40-minute timer info"""
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    if current_user["id"] not in [match["creator_id"], match.get("opponent_id")]:
        raise HTTPException(status_code=403, detail="Not a participant")
    
    is_creator = current_user["id"] == match["creator_id"]
    
    result = {
        "match_id": match_id,
        "status": match["status"],
        "creator_submitted": bool(match.get("creator_reported_winner")),
        "opponent_submitted": bool(match.get("opponent_reported_winner")),
        "user_has_submitted": bool(match.get("creator_reported_winner") if is_creator else match.get("opponent_reported_winner")),
        "opponent_has_submitted": bool(match.get("opponent_reported_winner") if is_creator else match.get("creator_reported_winner")),
        "first_result_submitted_at": match.get("first_result_submitted_at"),
        "suggest_dispute": False,
        "time_remaining_seconds": None
    }
    
    # Calculate 40-minute timer if one player has submitted
    first_submitted_at = match.get("first_result_submitted_at")
    if first_submitted_at and (result["creator_submitted"] != result["opponent_submitted"]):
        first_time = datetime.fromisoformat(first_submitted_at.replace('Z', '+00:00'))
        deadline = first_time + timedelta(minutes=RESULT_RESPONSE_WAIT_MINUTES)
        now = datetime.now(timezone.utc)
        
        time_remaining = (deadline - now).total_seconds()
        result["time_remaining_seconds"] = max(0, int(time_remaining))
        result["response_deadline"] = deadline.isoformat()
        
        # Suggest dispute if 40 minutes have passed and the current user has submitted but opponent hasn't
        if time_remaining <= 0 and result["user_has_submitted"] and not result["opponent_has_submitted"]:
            result["suggest_dispute"] = True
    
    return result

# ============ ADMIN ROUTES ============

@api_router.get("/admin/stats")
async def get_admin_stats(admin: dict = Depends(get_admin_user)):
    """Get platform statistics for admin dashboard"""
    total_users = await db.users.count_documents({})
    total_matches = await db.matches.count_documents({})
    completed_matches = await db.matches.count_documents({"status": "completed"})
    pending_disputes = await db.disputes.count_documents({"status": "pending"})
    
    # Calculate total platform earnings
    earnings_cursor = db.platform_earnings.aggregate([
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    earnings_list = await earnings_cursor.to_list(1)
    total_earnings = earnings_list[0]["total"] if earnings_list else 0
    
    # Get recent matches total value
    matches_cursor = db.matches.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": None, "total_volume": {"$sum": {"$multiply": ["$bet_amount", 2]}}}}
    ])
    volume_list = await matches_cursor.to_list(1)
    total_volume = volume_list[0]["total_volume"] if volume_list else 0
    
    return {
        "total_users": total_users,
        "total_matches": total_matches,
        "completed_matches": completed_matches,
        "pending_disputes": pending_disputes,
        "total_platform_earnings": total_earnings,
        "total_betting_volume": total_volume,
        "platform_fee_percent": PLATFORM_FEE_PERCENT * 100
    }

@api_router.get("/admin/disputes")
async def get_all_disputes(admin: dict = Depends(get_admin_user)):
    """Get all disputes for admin review"""
    disputes = await db.disputes.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return disputes

@api_router.get("/admin/disputes/{dispute_id}")
async def get_dispute_detail(dispute_id: str, admin: dict = Depends(get_admin_user)):
    """Get detailed dispute info including match and player data"""
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    match = await db.matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
    
    return {
        "dispute": dispute,
        "match": match
    }

@api_router.post("/admin/disputes/{dispute_id}/resolve")
async def resolve_dispute(
    dispute_id: str,
    resolution: DisputeResolution,
    admin: dict = Depends(get_admin_user)
):
    """Admin resolves a dispute by selecting winner"""
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    match = await db.matches.find_one({"id": dispute["match_id"]}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    if resolution.winner_id not in [match["creator_id"], match["opponent_id"]]:
        raise HTTPException(status_code=400, detail="Invalid winner ID")
    
    # Complete the match with admin decision
    await complete_match(dispute["match_id"], resolution.winner_id)
    
    # Update dispute
    await db.disputes.update_one(
        {"id": dispute_id},
        {"$set": {
            "status": "resolved",
            "resolution": f"Winner: {resolution.winner_id}",
            "admin_notes": resolution.admin_notes
        }}
    )
    
    return {"message": "Dispute resolved", "winner_id": resolution.winner_id}

@api_router.get("/admin/earnings")
async def get_platform_earnings(admin: dict = Depends(get_admin_user)):
    """Get platform earnings history"""
    earnings = await db.platform_earnings.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return earnings

@api_router.get("/admin/earnings/summary")
async def get_earnings_summary(admin: dict = Depends(get_admin_user)):
    """Get total platform earnings and available balance"""
    # Total earnings
    earnings_cursor = db.platform_earnings.aggregate([
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    earnings_list = await earnings_cursor.to_list(1)
    total_earnings = earnings_list[0]["total"] if earnings_list else 0
    
    # Total withdrawn
    withdrawn_cursor = db.admin_withdrawals.aggregate([
        {"$match": {"status": "completed"}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    withdrawn_list = await withdrawn_cursor.to_list(1)
    total_withdrawn = withdrawn_list[0]["total"] if withdrawn_list else 0
    
    available_balance = total_earnings - total_withdrawn
    
    return {
        "total_earnings": total_earnings,
        "total_withdrawn": total_withdrawn,
        "available_balance": available_balance
    }

@api_router.get("/admin/wallet-settings")
async def get_admin_wallet_settings(admin: dict = Depends(get_admin_user)):
    """Get admin wallet addresses for withdrawals"""
    settings = await db.admin_settings.find_one({"type": "wallet"}, {"_id": 0})
    if not settings:
        return {
            "usdt_trc20_address": "",
            "usdc_bep20_address": ""
        }
    return settings

@api_router.post("/admin/wallet-settings")
async def update_admin_wallet_settings(
    usdt_trc20_address: Optional[str] = None,
    usdc_bep20_address: Optional[str] = None,
    admin: dict = Depends(get_admin_user)
):
    """Update admin wallet addresses for withdrawals"""
    update_data = {"type": "wallet"}
    if usdt_trc20_address is not None:
        if usdt_trc20_address and not usdt_trc20_address.startswith("T"):
            raise HTTPException(status_code=400, detail="Invalid TRC20 address")
        update_data["usdt_trc20_address"] = usdt_trc20_address
    if usdc_bep20_address is not None:
        if usdc_bep20_address and not usdc_bep20_address.startswith("0x"):
            raise HTTPException(status_code=400, detail="Invalid BEP20 address")
        update_data["usdc_bep20_address"] = usdc_bep20_address
    
    await db.admin_settings.update_one(
        {"type": "wallet"},
        {"$set": update_data},
        upsert=True
    )
    return {"message": "Wallet settings updated"}

@api_router.post("/admin/withdraw")
async def admin_withdraw_earnings(
    amount: float,
    currency: str,
    admin: dict = Depends(get_admin_user)
):
    """Admin withdraws platform earnings to their wallet"""
    if currency not in SUPPORTED_CRYPTOS:
        raise HTTPException(status_code=400, detail="Unsupported currency")
    
    # Check available balance
    earnings_cursor = db.platform_earnings.aggregate([
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    earnings_list = await earnings_cursor.to_list(1)
    total_earnings = earnings_list[0]["total"] if earnings_list else 0
    
    withdrawn_cursor = db.admin_withdrawals.aggregate([
        {"$match": {"status": {"$in": ["pending", "completed"]}}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ])
    withdrawn_list = await withdrawn_cursor.to_list(1)
    total_withdrawn = withdrawn_list[0]["total"] if withdrawn_list else 0
    
    available_balance = total_earnings - total_withdrawn
    
    if amount > available_balance:
        raise HTTPException(status_code=400, detail=f"Insufficient balance. Available: ${available_balance:.2f}")
    
    if amount < 5:
        raise HTTPException(status_code=400, detail="Minimum withdrawal is $5")
    
    # Get admin wallet address
    settings = await db.admin_settings.find_one({"type": "wallet"}, {"_id": 0})
    wallet_field = "usdt_trc20_address" if currency == "usdt_trc20" else "usdc_bep20_address"
    wallet_address = settings.get(wallet_field) if settings else None
    
    if not wallet_address:
        raise HTTPException(status_code=400, detail=f"Please set your {SUPPORTED_CRYPTOS[currency]['name']} wallet address first")
    
    withdrawal_id = str(uuid.uuid4())
    withdrawal_doc = {
        "id": withdrawal_id,
        "amount": amount,
        "currency": currency,
        "currency_name": SUPPORTED_CRYPTOS[currency]["name"],
        "wallet_address": wallet_address,
        "status": "pending",
        "tx_hash": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.admin_withdrawals.insert_one(withdrawal_doc)
    
    return {
        "withdrawal_id": withdrawal_id,
        "message": f"Withdrawal request created for ${amount} {SUPPORTED_CRYPTOS[currency]['name']}",
        "wallet_address": wallet_address,
        "status": "pending"
    }

@api_router.get("/admin/withdrawals")
async def get_admin_withdrawals(admin: dict = Depends(get_admin_user)):
    """Get admin withdrawal history"""
    withdrawals = await db.admin_withdrawals.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return withdrawals

@api_router.post("/admin/withdrawals/{withdrawal_id}/complete")
async def complete_admin_withdrawal(
    withdrawal_id: str,
    tx_hash: Optional[str] = None,
    admin: dict = Depends(get_admin_user)
):
    """Mark admin withdrawal as completed after manually sending crypto"""
    withdrawal = await db.admin_withdrawals.find_one({"id": withdrawal_id}, {"_id": 0})
    if not withdrawal:
        raise HTTPException(status_code=404, detail="Withdrawal not found")
    
    if withdrawal["status"] != "pending":
        raise HTTPException(status_code=400, detail="Withdrawal already processed")
    
    await db.admin_withdrawals.update_one(
        {"id": withdrawal_id},
        {"$set": {
            "status": "completed",
            "tx_hash": tx_hash,
            "completed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    return {"message": "Withdrawal marked as completed"}

@api_router.get("/admin/users")
async def get_all_users(admin: dict = Depends(get_admin_user)):
    """Get all users for admin"""
    users = await db.users.find({}, {"_id": 0, "password": 0}).sort("created_at", -1).to_list(500)
    return users

# ============ SUPPORT ROUTES ============

@api_router.get("/support/stats")
async def get_support_stats(support: dict = Depends(get_support_user)):
    """Get stats for support dashboard"""
    total_matches = await db.matches.count_documents({})
    active_matches = await db.matches.count_documents({"status": "in_progress"})
    disputed_matches = await db.matches.count_documents({"status": "disputed"})
    total_messages = await db.chat_messages.count_documents({})
    
    return {
        "total_matches": total_matches,
        "active_matches": active_matches,
        "disputed_matches": disputed_matches,
        "total_messages": total_messages
    }

@api_router.get("/support/matches")
async def get_support_matches(
    status: Optional[str] = None,
    support: dict = Depends(get_support_user)
):
    """Get all matches for support review"""
    query = {}
    if status:
        query["status"] = status
    
    matches = await db.matches.find(query, {"_id": 0}).sort("created_at", -1).to_list(200)
    
    # Add message count for each match
    for match in matches:
        msg_count = await db.chat_messages.count_documents({"match_id": match["id"]})
        match["message_count"] = msg_count
        # Check if has images
        img_count = await db.chat_messages.count_documents({
            "match_id": match["id"],
            "message_type": "image"
        })
        match["image_count"] = img_count
    
    return matches

@api_router.get("/support/matches/{match_id}")
async def get_support_match_detail(
    match_id: str,
    support: dict = Depends(get_support_user)
):
    """Get detailed match info including chat for support"""
    match = await db.matches.find_one({"id": match_id}, {"_id": 0})
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    
    # Get all chat messages
    messages = await db.chat_messages.find(
        {"match_id": match_id}, 
        {"_id": 0}
    ).sort("created_at", 1).to_list(500)
    
    # Get user info for participants
    creator = await db.users.find_one(
        {"id": match["creator_id"]}, 
        {"_id": 0, "password": 0}
    )
    opponent = None
    if match.get("opponent_id"):
        opponent = await db.users.find_one(
            {"id": match["opponent_id"]}, 
            {"_id": 0, "password": 0}
        )
    
    # Get disputes for this match
    disputes = await db.disputes.find(
        {"match_id": match_id}, 
        {"_id": 0}
    ).to_list(10)
    
    return {
        "match": match,
        "messages": messages,
        "creator": creator,
        "opponent": opponent,
        "disputes": disputes
    }

@api_router.get("/support/chat/{match_id}")
async def get_support_chat(
    match_id: str,
    support: dict = Depends(get_support_user)
):
    """Get chat messages for a match (support access)"""
    messages = await db.chat_messages.find(
        {"match_id": match_id}, 
        {"_id": 0}
    ).sort("created_at", 1).to_list(500)
    return messages

@api_router.get("/support/images")
async def get_all_uploaded_images(support: dict = Depends(get_support_user)):
    """Get all chat messages with images for support review"""
    messages = await db.chat_messages.find(
        {"message_type": "image", "image_url": {"$ne": None}},
        {"_id": 0}
    ).sort("created_at", -1).to_list(200)
    return messages

# ============ LEADERBOARDS ============

@api_router.get("/leaderboard", response_model=List[LeaderboardEntry])
async def get_leaderboard(limit: int = 20):
    users = await db.users.find(
        {"total_wins": {"$gt": 0}},
        {"_id": 0, "password": 0}
    ).sort("total_earnings", -1).to_list(limit)
    
    leaderboard = []
    for i, user in enumerate(users):
        total_games = user.get("total_wins", 0) + user.get("total_losses", 0)
        win_rate = (user.get("total_wins", 0) / total_games * 100) if total_games > 0 else 0
        leaderboard.append(LeaderboardEntry(
            rank=i + 1,
            user_id=user["id"],
            username=user["username"],
            total_wins=user.get("total_wins", 0),
            total_losses=user.get("total_losses", 0),
            win_rate=round(win_rate, 1),
            total_earnings=user.get("total_earnings", 0.0)
        ))
    return leaderboard

# ============ WALLET / PAYMENTS ============

@api_router.get("/wallet/packages")
async def get_deposit_packages():
    return [{"id": k, **v} for k, v in DEPOSIT_PACKAGES.items()]

# ============ CRYPTO WALLET SYSTEM ============

@api_router.get("/crypto/currencies")
async def get_supported_cryptocurrencies():
    """Get list of supported cryptocurrencies"""
    return {
        "currencies": [
            {
                "id": key,
                "name": val["name"],
                "symbol": val["symbol"],
                "network": val["network"],
                "min_deposit": val["min_deposit"]
            }
            for key, val in SUPPORTED_CRYPTOS.items()
        ],
        "is_mock_mode": CRYPTO_MOCK_MODE
    }

@api_router.post("/crypto/deposit", response_model=CryptoDepositResponse)
async def create_crypto_deposit(
    request: CryptoDepositRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Create a crypto deposit with unique wallet address.
    In production: Uses NOWPayments to generate unique address per deposit.
    In mock mode: Generates realistic test addresses.
    """
    if request.currency not in SUPPORTED_CRYPTOS:
        raise HTTPException(status_code=400, detail="Unsupported cryptocurrency")
    
    crypto_info = SUPPORTED_CRYPTOS[request.currency]
    
    if request.amount < crypto_info["min_deposit"]:
        raise HTTPException(
            status_code=400, 
            detail=f"Minimum deposit is ${crypto_info['min_deposit']}"
        )
    
    deposit_id = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
    
    # Create payment via NOWPayments or mock
    payment_data = await create_nowpayments_invoice(
        amount=request.amount,
        currency=request.currency,
        order_id=deposit_id
    )
    
    # Store deposit record
    deposit_doc = {
        "id": deposit_id,
        "user_id": current_user["id"],
        "payment_id": payment_data.get("payment_id") or payment_data.get("id"),
        "wallet_address": payment_data.get("pay_address"),
        "amount": request.amount,
        "currency": request.currency,
        "currency_name": crypto_info["name"],
        "network": crypto_info["network"],
        "status": "pending",
        "is_mock": payment_data.get("is_mock", False),
        "expires_at": expires_at.isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.crypto_deposits.insert_one(deposit_doc)
    
    return CryptoDepositResponse(
        deposit_id=deposit_id,
        wallet_address=payment_data.get("pay_address"),
        amount=request.amount,
        currency=request.currency,
        currency_name=crypto_info["name"],
        network=crypto_info["network"],
        status="pending",
        expires_at=expires_at.isoformat(),
        is_mock=payment_data.get("is_mock", False)
    )

@api_router.get("/crypto/deposits")
async def get_crypto_deposits(current_user: dict = Depends(get_current_user)):
    """Get user's crypto deposit history"""
    deposits = await db.crypto_deposits.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return deposits

@api_router.get("/crypto/deposit/{deposit_id}")
async def get_crypto_deposit_status(
    deposit_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Check status of a specific crypto deposit"""
    deposit = await db.crypto_deposits.find_one(
        {"id": deposit_id, "user_id": current_user["id"]},
        {"_id": 0}
    )
    if not deposit:
        raise HTTPException(status_code=404, detail="Deposit not found")
    
    # Check if already completed
    if deposit["status"] == "completed":
        return deposit
    
    # Check status via API (or mock)
    if not deposit.get("is_mock"):
        payment_status = await check_nowpayments_status(deposit.get("payment_id"))
        if payment_status.get("payment_status") in ["finished", "confirmed"]:
            # Credit user wallet
            await db.users.update_one(
                {"id": current_user["id"]},
                {"$inc": {"wallet_balance": deposit["amount"]}}
            )
            await db.crypto_deposits.update_one(
                {"id": deposit_id},
                {"$set": {"status": "completed"}}
            )
            deposit["status"] = "completed"
    
    return deposit

@api_router.post("/crypto/deposit/{deposit_id}/simulate-payment")
async def simulate_crypto_payment(
    deposit_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    [MOCK MODE ONLY] Simulate receiving a crypto payment for testing.
    This endpoint only works when CRYPTO_MOCK_MODE is enabled.
    """
    if not CRYPTO_MOCK_MODE:
        raise HTTPException(status_code=400, detail="Simulation only available in mock mode")
    
    deposit = await db.crypto_deposits.find_one(
        {"id": deposit_id, "user_id": current_user["id"]},
        {"_id": 0}
    )
    if not deposit:
        raise HTTPException(status_code=404, detail="Deposit not found")
    
    if deposit["status"] == "completed":
        raise HTTPException(status_code=400, detail="Deposit already completed")
    
    # Credit user wallet
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"wallet_balance": deposit["amount"]}}
    )
    
    # Update deposit status
    await db.crypto_deposits.update_one(
        {"id": deposit_id},
        {"$set": {
            "status": "completed",
            "completed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {
        "message": f"Payment simulated! ${deposit['amount']} added to wallet.",
        "new_balance": (await db.users.find_one({"id": current_user["id"]}, {"wallet_balance": 1}))["wallet_balance"]
    }

@api_router.post("/crypto/withdraw")
async def create_crypto_withdrawal(
    request: CryptoWithdrawRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Request a crypto withdrawal to user's wallet address.
    Withdrawals are processed automatically via NOWPayments Payout API.
    """
    if request.currency not in SUPPORTED_CRYPTOS:
        raise HTTPException(status_code=400, detail="Unsupported cryptocurrency")
    
    if current_user["wallet_balance"] < request.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    crypto_info = SUPPORTED_CRYPTOS[request.currency]
    
    if request.amount < crypto_info["min_deposit"]:
        raise HTTPException(
            status_code=400,
            detail=f"Minimum withdrawal is ${crypto_info['min_deposit']}"
        )
    
    # Validate wallet address format
    if request.currency == "usdt_trc20" and not request.wallet_address.startswith("T"):
        raise HTTPException(status_code=400, detail="Invalid TRC20 address (must start with T)")
    if request.currency == "usdc_bep20" and not request.wallet_address.startswith("0x"):
        raise HTTPException(status_code=400, detail="Invalid BEP20 address (must start with 0x)")
    
    withdrawal_id = str(uuid.uuid4())
    
    # Deduct from user balance immediately
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"wallet_balance": -request.amount}}
    )
    
    # Create withdrawal record with processing status
    withdrawal_doc = {
        "id": withdrawal_id,
        "user_id": current_user["id"],
        "username": current_user["username"],
        "amount": request.amount,
        "currency": request.currency,
        "currency_name": crypto_info["name"],
        "network": crypto_info["network"],
        "wallet_address": request.wallet_address,
        "status": "processing",  # Start as processing for auto-payout
        "nowpayments_id": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Try automatic payout via NOWPayments
    payout_success = False
    payout_error = None
    
    if NOWPAYMENTS_API_KEY:
        try:
            # Call NOWPayments Payout API
            payout_response = await process_nowpayments_payout(
                withdrawal_id=withdrawal_id,
                wallet_address=request.wallet_address,
                amount=request.amount,
                currency=crypto_info["nowpayments_currency"]
            )
            
            if payout_response.get("success"):
                withdrawal_doc["nowpayments_id"] = payout_response.get("id")
                withdrawal_doc["status"] = "processing"
                payout_success = True
                logging.info(f"Auto-payout initiated for withdrawal {withdrawal_id}")
            else:
                payout_error = payout_response.get("error", "Unknown error")
                
        except Exception as e:
            payout_error = str(e)
            logging.error(f"Auto-payout failed for withdrawal {withdrawal_id}: {e}")
    
    # If auto-payout failed, refund the user and mark as failed
    if not payout_success and NOWPAYMENTS_API_KEY:
        withdrawal_doc["status"] = "failed"
        withdrawal_doc["error"] = payout_error
        # Refund user
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$inc": {"wallet_balance": request.amount}}
        )
    elif not NOWPAYMENTS_API_KEY:
        # No API key - fall back to manual processing
        withdrawal_doc["status"] = "pending"
        logging.warning("NOWPayments API key not configured - withdrawal requires manual processing")
    
    await db.crypto_withdrawals.insert_one(withdrawal_doc)
    
    if payout_success:
        return {
            "withdrawal_id": withdrawal_id,
            "message": "Withdrawal processing! You will receive your crypto within 5-10 minutes.",
            "amount": request.amount,
            "currency_name": crypto_info["name"],
            "wallet_address": request.wallet_address,
            "status": "processing"
        }
    elif not NOWPAYMENTS_API_KEY:
        return {
            "withdrawal_id": withdrawal_id,
            "message": "Withdrawal request submitted. Manual processing required (API not configured).",
            "amount": request.amount,
            "currency_name": crypto_info["name"],
            "wallet_address": request.wallet_address,
            "status": "pending"
        }
    else:
        raise HTTPException(
            status_code=500,
            detail=f"Withdrawal failed: {payout_error}. Your balance has been refunded."
        )

async def get_nowpayments_jwt_token() -> str:
    """
    Authenticate with NOWPayments and get JWT token for payout operations.
    Token is valid for 5 minutes.
    """
    if not NOWPAYMENTS_EMAIL or not NOWPAYMENTS_PASSWORD:
        raise Exception("NOWPayments email/password not configured")
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.nowpayments.io/v1/auth",
            json={
                "email": NOWPAYMENTS_EMAIL,
                "password": NOWPAYMENTS_PASSWORD
            },
            headers={
                "Content-Type": "application/json",
                "x-api-key": NOWPAYMENTS_API_KEY
            },
            timeout=30.0
        )
        
        if response.status_code == 200:
            data = response.json()
            token = data.get("token")
            if token:
                logging.info("Successfully obtained NOWPayments JWT token")
                return token
            raise Exception("No token in auth response")
        else:
            error_msg = response.text
            logging.error(f"NOWPayments auth failed: {response.status_code} - {error_msg}")
            raise Exception(f"Auth failed: {error_msg}")

async def process_nowpayments_payout(
    withdrawal_id: str,
    wallet_address: str,
    amount: float,
    currency: str
) -> dict:
    """
    Process automatic payout via NOWPayments Payout API.
    Requires JWT authentication + API key.
    Returns success status and payout ID or error.
    """
    try:
        # Step 1: Get JWT token for authentication
        jwt_token = await get_nowpayments_jwt_token()
        
        headers = {
            "x-api-key": NOWPAYMENTS_API_KEY,
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/json"
        }
        
        # NOWPayments Payout API payload
        payload = {
            "withdrawals": [
                {
                    "address": wallet_address,
                    "currency": currency,
                    "amount": float(amount),
                    "ipn_callback_url": f"{FRONTEND_URL}/api/webhook/nowpayments-payout",
                    "extra_id": withdrawal_id
                }
            ]
        }
        
        logging.info(f"Sending payout request: {wallet_address}, {amount} {currency}")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.nowpayments.io/v1/payout",
                json=payload,
                headers=headers,
                timeout=30.0
            )
            
            logging.info(f"NOWPayments payout response: {response.status_code} - {response.text}")
            
            if response.status_code == 200:
                data = response.json()
                # Get the first withdrawal result
                if data.get("withdrawals") and len(data["withdrawals"]) > 0:
                    payout = data["withdrawals"][0]
                    return {
                        "success": True,
                        "id": payout.get("id"),
                        "status": payout.get("status")
                    }
                return {"success": True, "id": data.get("id")}
            else:
                error_data = response.json() if response.text else {}
                error_message = error_data.get("message", f"HTTP {response.status_code}")
                logging.error(f"NOWPayments payout error: {error_message}")
                return {
                    "success": False,
                    "error": error_message
                }
                
    except httpx.TimeoutException:
        return {"success": False, "error": "Request timeout"}
    except Exception as e:
        logging.error(f"Payout exception: {str(e)}")
        return {"success": False, "error": str(e)}

@api_router.get("/crypto/withdrawals")
async def get_crypto_withdrawals(current_user: dict = Depends(get_current_user)):
    """Get user's withdrawal history"""
    withdrawals = await db.crypto_withdrawals.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return withdrawals

# Admin endpoints for crypto management
@api_router.get("/admin/crypto/withdrawals")
async def get_pending_withdrawals(admin: dict = Depends(get_admin_user)):
    """Get all pending withdrawal requests for admin"""
    withdrawals = await db.crypto_withdrawals.find(
        {},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return withdrawals

@api_router.post("/admin/crypto/withdrawals/{withdrawal_id}/process")
async def process_withdrawal(
    withdrawal_id: str,
    tx_hash: Optional[str] = None,
    admin: dict = Depends(get_admin_user)
):
    """Admin marks a withdrawal as processed after sending crypto"""
    withdrawal = await db.crypto_withdrawals.find_one({"id": withdrawal_id}, {"_id": 0})
    if not withdrawal:
        raise HTTPException(status_code=404, detail="Withdrawal not found")
    
    if withdrawal["status"] != "pending":
        raise HTTPException(status_code=400, detail="Withdrawal already processed")
    
    await db.crypto_withdrawals.update_one(
        {"id": withdrawal_id},
        {"$set": {
            "status": "completed",
            "tx_hash": tx_hash,
            "processed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Withdrawal marked as completed", "tx_hash": tx_hash}

@api_router.post("/admin/crypto/withdrawals/{withdrawal_id}/reject")
async def reject_withdrawal(
    withdrawal_id: str,
    reason: str,
    admin: dict = Depends(get_admin_user)
):
    """Admin rejects a withdrawal and refunds the user"""
    withdrawal = await db.crypto_withdrawals.find_one({"id": withdrawal_id}, {"_id": 0})
    if not withdrawal:
        raise HTTPException(status_code=404, detail="Withdrawal not found")
    
    if withdrawal["status"] != "pending":
        raise HTTPException(status_code=400, detail="Withdrawal already processed")
    
    # Refund user
    await db.users.update_one(
        {"id": withdrawal["user_id"]},
        {"$inc": {"wallet_balance": withdrawal["amount"]}}
    )
    
    await db.crypto_withdrawals.update_one(
        {"id": withdrawal_id},
        {"$set": {
            "status": "rejected",
            "rejection_reason": reason,
            "processed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Withdrawal rejected and refunded", "reason": reason}

@api_router.post("/admin/crypto/deposits/{deposit_id}/verify")
async def admin_verify_deposit(
    deposit_id: str,
    admin: dict = Depends(get_admin_user)
):
    """Admin manually verifies and credits a crypto deposit by checking NOWPayments API"""
    deposit = await db.crypto_deposits.find_one({"id": deposit_id}, {"_id": 0})
    if not deposit:
        raise HTTPException(status_code=404, detail="Deposit not found")
    
    if deposit["status"] == "completed":
        return {"message": "Deposit already completed", "status": "completed"}
    
    payment_id = deposit.get("payment_id")
    if not payment_id:
        raise HTTPException(status_code=400, detail="No payment ID found")
    
    # Check status from NOWPayments
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"https://api.nowpayments.io/v1/payment/{payment_id}",
            headers={"x-api-key": NOWPAYMENTS_API_KEY}
        )
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail="Failed to check payment status")
        
        payment_data = response.json()
        payment_status = payment_data.get("payment_status")
        actually_paid = payment_data.get("actually_paid", 0)
        
        logger.info(f"Admin verify deposit: payment_id={payment_id}, status={payment_status}, paid={actually_paid}")
        
        if payment_status in ["finished", "confirmed", "partially_paid"] and float(actually_paid) > 0:
            # Credit user wallet
            await db.users.update_one(
                {"id": deposit["user_id"]},
                {"$inc": {"wallet_balance": deposit["amount"]}}
            )
            # Update deposit status
            await db.crypto_deposits.update_one(
                {"id": deposit_id},
                {"$set": {
                    "status": "completed",
                    "actually_paid": actually_paid,
                    "completed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            return {
                "message": f"Deposit verified and credited! ${deposit['amount']} added to user wallet.",
                "payment_status": payment_status,
                "actually_paid": actually_paid
            }
        else:
            return {
                "message": "Payment not yet confirmed",
                "payment_status": payment_status,
                "actually_paid": actually_paid
            }

@api_router.get("/admin/crypto/deposits")
async def get_all_crypto_deposits(admin: dict = Depends(get_admin_user)):
    """Get all crypto deposits for admin review"""
    deposits = await db.crypto_deposits.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return deposits

# NOWPayments IPN Webhook
@api_router.post("/webhook/nowpayments")
async def nowpayments_webhook(request: Request):
    """Handle NOWPayments IPN (Instant Payment Notification)"""
    body = await request.body()
    signature = request.headers.get("x-nowpayments-sig", "")
    
    # Verify signature
    if not verify_nowpayments_signature(body, signature):
        logger.warning("Invalid NOWPayments webhook signature")
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    try:
        import json
        data = json.loads(body)
        payment_id = data.get("payment_id")
        payment_status = data.get("payment_status")
        actually_paid = data.get("actually_paid", 0)
        
        logger.info(f"NOWPayments webhook received: payment_id={payment_id}, status={payment_status}, paid={actually_paid}")
        
        # Accept finished, confirmed, or partially_paid (if amount is sufficient)
        if payment_status in ["finished", "confirmed", "partially_paid"]:
            # Find deposit by payment_id
            deposit = await db.crypto_deposits.find_one({"payment_id": str(payment_id)}, {"_id": 0})
            if deposit and deposit["status"] != "completed":
                # For partially_paid, check if enough was paid (at least 90% of expected)
                if payment_status == "partially_paid":
                    expected_amount = deposit["amount"]
                    if float(actually_paid) < expected_amount * 0.9:
                        logger.info(f"Partially paid but not enough: paid={actually_paid}, expected={expected_amount}")
                        return {"received": True}
                
                # Credit user wallet
                await db.users.update_one(
                    {"id": deposit["user_id"]},
                    {"$inc": {"wallet_balance": deposit["amount"]}}
                )
                # Update deposit status
                await db.crypto_deposits.update_one(
                    {"id": deposit["id"]},
                    {"$set": {
                        "status": "completed",
                        "actually_paid": actually_paid,
                        "completed_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                logger.info(f"Crypto deposit completed: {deposit['id']} - ${deposit['amount']}")
        
        return {"received": True}
    except Exception as e:
        logger.error(f"NOWPayments webhook error: {e}")
        return {"received": True}

@api_router.post("/webhook/nowpayments-payout")
async def nowpayments_payout_webhook(request: Request):
    """Handle NOWPayments Payout IPN (for withdrawal status updates)"""
    body = await request.body()
    signature = request.headers.get("x-nowpayments-sig", "")
    
    # Verify signature
    if not verify_nowpayments_signature(body, signature):
        logger.warning("Invalid NOWPayments payout webhook signature")
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    try:
        import json
        data = json.loads(body)
        payout_id = data.get("id")
        payout_status = data.get("status")
        extra_id = data.get("extra_id")  # Our withdrawal_id
        
        logger.info(f"NOWPayments payout webhook: id={payout_id}, status={payout_status}, extra_id={extra_id}")
        
        # Find withdrawal by extra_id (our withdrawal_id) or nowpayments_id
        withdrawal = None
        if extra_id:
            withdrawal = await db.crypto_withdrawals.find_one({"id": extra_id}, {"_id": 0})
        if not withdrawal and payout_id:
            withdrawal = await db.crypto_withdrawals.find_one({"nowpayments_id": str(payout_id)}, {"_id": 0})
        
        if withdrawal:
            new_status = None
            
            if payout_status in ["finished", "confirmed"]:
                new_status = "completed"
                logger.info(f"Payout completed for withdrawal {withdrawal['id']}")
            elif payout_status in ["failed", "refunded", "expired"]:
                new_status = "failed"
                # Refund user
                await db.users.update_one(
                    {"id": withdrawal["user_id"]},
                    {"$inc": {"wallet_balance": withdrawal["amount"]}}
                )
                logger.warning(f"Payout failed for withdrawal {withdrawal['id']}, user refunded")
            elif payout_status == "sending":
                new_status = "processing"
            
            if new_status:
                await db.crypto_withdrawals.update_one(
                    {"id": withdrawal["id"]},
                    {"$set": {
                        "status": new_status,
                        "nowpayments_status": payout_status,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
        
        return {"received": True}
    except Exception as e:
        logger.error(f"NOWPayments payout webhook error: {e}")
        return {"received": True}

# ============ STRIPE PAYMENTS ============

class CustomDepositRequest(BaseModel):
    amount: float = Field(..., ge=5)  # Minimum $5

@api_router.post("/stripe/create-checkout-custom")
async def create_custom_deposit(
    request: CustomDepositRequest, 
    http_request: Request, 
    current_user: dict = Depends(get_current_user)
):
    """Create a Stripe checkout session for a custom amount (min $5)"""
    if request.amount < 5:
        raise HTTPException(status_code=400, detail="Minimum deposit is $5")
    
    host_url = FRONTEND_URL
    success_url = f"{host_url}/wallet?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{host_url}/wallet"
    
    webhook_url = f"{str(http_request.base_url).rstrip('/')}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    checkout_request = CheckoutSessionRequest(
        amount=float(request.amount),
        currency="usd",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "user_id": current_user["id"],
            "package_id": "custom",
            "bonus": "0"
        },
        payment_methods=["card"]
    )
    
    session: CheckoutSessionResponse = await stripe_checkout.create_checkout_session(checkout_request)
    
    transaction_doc = {
        "id": str(uuid.uuid4()),
        "session_id": session.session_id,
        "user_id": current_user["id"],
        "amount": request.amount,
        "bonus": 0,
        "currency": "usd",
        "package_id": "custom",
        "payment_status": "pending",
        "status": "initiated",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.payment_transactions.insert_one(transaction_doc)
    
    return {"url": session.url, "session_id": session.session_id}

@api_router.post("/wallet/deposit")
async def create_deposit(request: DepositRequest, http_request: Request, current_user: dict = Depends(get_current_user)):
    if request.package_id not in DEPOSIT_PACKAGES:
        raise HTTPException(status_code=400, detail="Invalid package")
    
    package = DEPOSIT_PACKAGES[request.package_id]
    amount = package["amount"]
    
    host_url = request.origin_url.rstrip('/')
    success_url = f"{host_url}/wallet?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{host_url}/wallet"
    
    webhook_url = f"{str(http_request.base_url).rstrip('/')}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    payment_methods = ["card"]
    if request.payment_method == "crypto":
        payment_methods = ["crypto"]
    elif request.payment_method == "both":
        payment_methods = ["card", "crypto"]
    
    checkout_request = CheckoutSessionRequest(
        amount=float(amount),
        currency="usd",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "user_id": current_user["id"],
            "package_id": request.package_id,
            "bonus": str(package["bonus"])
        },
        payment_methods=payment_methods
    )
    
    session: CheckoutSessionResponse = await stripe_checkout.create_checkout_session(checkout_request)
    
    transaction_doc = {
        "id": str(uuid.uuid4()),
        "session_id": session.session_id,
        "user_id": current_user["id"],
        "amount": amount,
        "bonus": package["bonus"],
        "currency": "usd",
        "package_id": request.package_id,
        "payment_status": "pending",
        "status": "initiated",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.payment_transactions.insert_one(transaction_doc)
    
    return {"url": session.url, "session_id": session.session_id}

@api_router.get("/wallet/status/{session_id}")
async def check_payment_status(session_id: str, http_request: Request, current_user: dict = Depends(get_current_user)):
    transaction = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if transaction["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not your transaction")
    
    if transaction["payment_status"] == "paid":
        return {"status": "paid", "message": "Payment already processed"}
    
    webhook_url = f"{str(http_request.base_url).rstrip('/')}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    try:
        checkout_status = await stripe_checkout.get_checkout_status(session_id)
        
        if checkout_status.payment_status == "paid" and transaction["payment_status"] != "paid":
            total_credit = transaction["amount"] + transaction["bonus"]
            await db.users.update_one(
                {"id": current_user["id"]},
                {"$inc": {"wallet_balance": total_credit}}
            )
            await db.payment_transactions.update_one(
                {"session_id": session_id},
                {"$set": {"payment_status": "paid", "status": "completed"}}
            )
            return {"status": "paid", "amount_credited": total_credit}
        
        return {
            "status": checkout_status.status,
            "payment_status": checkout_status.payment_status
        }
    except Exception as e:
        logger.error(f"Error checking payment status: {e}")
        raise HTTPException(status_code=500, detail="Error checking payment status")

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    webhook_url = f"{str(request.base_url).rstrip('/')}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    try:
        webhook_response = await stripe_checkout.handle_webhook(body, signature)
        
        if webhook_response.payment_status == "paid":
            session_id = webhook_response.session_id
            transaction = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
            
            if transaction and transaction["payment_status"] != "paid":
                total_credit = transaction["amount"] + transaction["bonus"]
                await db.users.update_one(
                    {"id": transaction["user_id"]},
                    {"$inc": {"wallet_balance": total_credit}}
                )
                await db.payment_transactions.update_one(
                    {"session_id": session_id},
                    {"$set": {"payment_status": "paid", "status": "completed"}}
                )
        
        return {"received": True}
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"received": True}

@api_router.get("/wallet/transactions")
async def get_transactions(current_user: dict = Depends(get_current_user)):
    transactions = await db.payment_transactions.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return transactions

# ============ USER PROFILE ============

@api_router.put("/profile")
async def update_profile(psn_id: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    updates = {}
    if psn_id is not None:
        updates["psn_id"] = psn_id
    
    if updates:
        await db.users.update_one({"id": current_user["id"]}, {"$set": updates})
    
    user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "password": 0})
    return UserResponse(**user)

# ============ STATS ============

@api_router.get("/stats")
async def get_platform_stats():
    total_users = await db.users.count_documents({})
    total_matches = await db.matches.count_documents({})
    active_matches = await db.matches.count_documents({"status": {"$in": ["open", "in_progress"]}})
    total_tournaments = await db.tournaments.count_documents({})
    
    return {
        "total_users": total_users,
        "total_matches": total_matches,
        "active_matches": active_matches,
        "total_tournaments": total_tournaments
    }

# Include the router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
