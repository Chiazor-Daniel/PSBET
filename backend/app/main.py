"""
PSBET Arena - Main Application Entry Point
Refactored from server.py into modular architecture
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import traceback

from app.core.config import settings
from app.core.database import db_manager
from app.services.stream_service import StreamService

# Global service instances
stream_service = None

# Import all route modules
from app.api.routes import (
    auth,
    matches,
    tournaments,
    wallet,
    disputes,
    chat,
    admin,
    support,
    files,
    websocket,
    my,
    games,
    stats,
    leaderboard
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    Handles startup and shutdown events
    """
    # Startup
    logger.info("🚀 Starting PSBET Arena API...")
    logger.info(f"📊 Database: {settings.DB_NAME}")
    logger.info(f"🔐 JWT Secret configured: {bool(settings.JWT_SECRET_KEY)}")
    logger.info(f"💳 Stripe configured: {bool(settings.STRIPE_API_KEY)}")
    logger.info(f"🤖 OpenAI configured: {bool(settings.OPENAI_API_KEY)}")
    
    # Connect to database
    db_manager.connect()
    logger.info("✅ Database connected")

    # Initialize stream service
    global stream_service
    stream_service = StreamService(db_manager.db)
    logger.info("✅ Stream Service initialized")

    # Create upload directory if it doesn't exist
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"📁 Upload directory: {settings.upload_dir}")

    # Create Database Indexes
    logger.info("📇 Creating database indexes...")
    await db_manager.db.users.create_index("id", unique=True)
    await db_manager.db.users.create_index("email", unique=True)
    await db_manager.db.matches.create_index("id", unique=True)
    await db_manager.db.matches.create_index("status")
    await db_manager.db.tournaments.create_index("id", unique=True)
    await db_manager.db.chat_messages.create_index([("match_id", 1), ("timestamp", 1)])
    logger.info("✅ Indexes created")

    yield

    # Shutdown
    logger.info("🛑 Shutting down PSBET Arena API...")
    db_manager.close()
    logger.info("✅ Database disconnected")


# Create FastAPI application
app = FastAPI(
    title="PSBET Arena API",
    description="PlayStation Betting Platform - Refactored Backend",
    version="2.0.0",
    lifespan=lifespan
)

# Global Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Log and return 500 errors with details"""
    logger.error(f"Unhandled error: {str(exc)}")
    logger.error(traceback.format_exc())
    return JSONResponse(
        status_code=500,
        content={
            "detail": f"Internal Server Error: {str(exc)}",
            "type": type(exc).__name__
        }
    )

# Configure CORS
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

# Add custom origins from settings if present
if settings.CORS_ORIGINS and settings.CORS_ORIGINS != "*":
    for origin in settings.CORS_ORIGINS.split(","):
        o = origin.strip()
        if o and o not in origins:
            origins.append(o)
elif settings.CORS_ORIGINS == "*":
    # Note: allow_credentials=True requires specific origins.
    # We've already added common ones to 'origins'
    pass

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for uploads
app.mount("/uploads", StaticFiles(directory=str(settings.upload_dir)), name="uploads")

# Include all routers
app.include_router(auth.router)
app.include_router(matches.router)
app.include_router(my.router)
app.include_router(tournaments.router)
app.include_router(wallet.router)
app.include_router(disputes.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(support.router)
app.include_router(files.router)
app.include_router(websocket.router)
app.include_router(games.router)
app.include_router(stats.router)
app.include_router(leaderboard.router)

# Root endpoint
@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "PSBET Arena API - Refactored",
        "version": "2.0.0",
        "status": "operational",
        "docs": "/docs"
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "database": "connected" if db_manager.db is not None else "disconnected"
    }


# API info endpoint
@app.get("/api/info")
async def api_info():
    """API information endpoint"""
    return {
        "name": "PSBET Arena API",
        "version": "2.0.0",
        "description": "PlayStation Betting Platform",
        "features": [
            "1v1 Betting Matches",
            "Tournament Brackets",
            "AI-Powered Dispute Resolution",
            "Real-time Chat",
            "Multi-Payment Support (Stripe + Crypto)",
            "Admin & Support Dashboards"
        ],
        "endpoints": {
            "auth": "/api/auth",
            "matches": "/api/matches",
            "tournaments": "/api/tournaments",
            "wallet": "/api/wallet",
            "disputes": "/api/disputes",
            "chat": "/api/chat",
            "admin": "/api/admin",
            "support": "/api/support",
            "websocket": "/ws"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

