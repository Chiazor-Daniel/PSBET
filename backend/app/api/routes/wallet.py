"""
Wallet and Payment Routes
Extracted from server.py
"""
from fastapi import APIRouter, Depends, Request, Header
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.services.wallet_service import WalletService
from app.models.payment import (
    DepositRequest,
    CustomDepositRequest,
    CryptoDepositRequest,
    CryptoDepositResponse
)
from app.api.dependencies import get_current_user
from app.core.constants import DEPOSIT_PACKAGES
from app.core.utils import transform_documents

router = APIRouter(tags=["Wallet & Payments"])


@router.get("/api/wallet/packages")
async def get_deposit_packages():
    """Get available deposit packages - extracted from server.py lines 3218-3220"""
    return [{"id": k, **v} for k, v in DEPOSIT_PACKAGES.items()]


@router.post("/api/wallet/mock-deposit")
async def mock_deposit(
    data: dict,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Add mock funds to wallet for testing"""
    amount = data.get("amount", 100.0)
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$inc": {"wallet_balance": amount}}
    )
    
    # Record transaction
    import uuid
    from datetime import datetime, timezone
    await db.transactions.insert_one({
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "type": "deposit",
        "amount": amount,
        "bonus": 0,
        "total": amount,
        "method": "mock",
        "status": "completed",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return {"status": "success", "amount": amount}


@router.post("/api/wallet/deposit")
async def create_package_deposit(
    deposit_data: DepositRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Create Stripe checkout for package deposit - extracted from server.py lines 3916-3920"""
    wallet_service = WalletService(db)
    return await wallet_service.create_package_deposit(
        deposit_data,
        current_user["id"],
        current_user["email"]
    )


@router.post("/api/stripe/create-checkout-custom")
async def create_custom_deposit(
    deposit_data: CustomDepositRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Create Stripe checkout for custom amount - extracted from server.py lines 3868-3872"""
    wallet_service = WalletService(db)
    return await wallet_service.create_custom_deposit(
        deposit_data,
        current_user["id"],
        current_user["email"]
    )


@router.get("/api/wallet/session-status")
async def get_session_status(
    session_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get Stripe session status - extracted from server.py lines 3965-3969"""
    wallet_service = WalletService(db)
    return await wallet_service.get_session_status(session_id)


@router.post("/api/webhook/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias="stripe-signature"),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Handle Stripe webhook - extracted from server.py lines 4005-4009"""
    payload = await request.body()
    wallet_service = WalletService(db)
    return await wallet_service.handle_stripe_webhook(payload, stripe_signature)


@router.post("/api/crypto/deposit", response_model=CryptoDepositResponse)
async def create_crypto_deposit(
    deposit_data: CryptoDepositRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Create crypto deposit - extracted from server.py lines 3982-3986"""
    wallet_service = WalletService(db)
    return await wallet_service.create_crypto_deposit(
        deposit_data,
        current_user["id"]
    )


@router.post("/api/webhook/nowpayments")
async def nowpayments_webhook(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Handle NOWPayments webhook - extracted from server.py lines 3750-3754"""
    payload = await request.json()
    wallet_service = WalletService(db)
    return await wallet_service.handle_nowpayments_webhook(payload)


@router.get("/api/wallet/balance")
async def get_wallet_balance(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get user wallet balance"""
    wallet_service = WalletService(db)
    return await wallet_service.get_wallet_balance(current_user["id"])


@router.get("/api/wallet/transactions")
async def get_transactions(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Get user's payment transactions
    Extracted from server.py lines 4036-4042
    """
    transactions = await db.payment_transactions.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)

    # Transform transactions to ensure proper serialization
    return transform_documents(transactions)
