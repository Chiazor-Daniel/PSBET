"""
Wallet and Payment Routes
Extracted from server.py
"""
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Request, Header
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.database import get_database
from app.services.wallet_service import WalletService
from app.models.payment import (
    DepositRequest,
    CustomDepositRequest,
    CryptoDepositRequest,
    CryptoDepositResponse,
    CryptoWithdrawRequest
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
    """Add mock funds - SIMPLE: just increment balance"""
    amount = float(data.get("amount", 100))
    user_id = current_user["id"]
    
    # Just increment - that's it
    await db.users.update_one(
        {"id": user_id},
        {"$inc": {"wallet_balance": amount}}
    )
    
    # Get new balance
    user = await db.users.find_one({"id": user_id}, {"wallet_balance": 1})
    new_balance = user.get("wallet_balance", 0) if user else 0
    
    return {"status": "success", "amount_added": amount, "new_balance": new_balance}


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
    """Get balance - SIMPLE: just fetch and return"""
    user = await db.users.find_one({"id": current_user["id"]}, {"wallet_balance": 1})
    balance = user.get("wallet_balance", 0) if user else 0
    return {"balance": balance}


@router.post("/api/test/create-user-with-balance")
async def test_create_user_with_balance(
    data: dict,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """DEBUG ONLY: Create a test user with balance. Not for production!"""
    import uuid
    username = data.get("username", f"testuser_{uuid.uuid4().hex[:6]}")
    email = data.get("email", f"{username}@test.com")
    balance = data.get("balance", 100.0)
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "username": username,
        "email": email,
        "hashed_password": "hashed_test",
        "wallet_balance": balance,
        "total_wins": 0,
        "total_losses": 0,
        "total_earnings": 0.0,
        "created_at": "2026-03-04T00:00:00",
    }
    
    # Insert or replace
    from datetime import datetime, timezone
    user_doc["created_at"] = datetime.now(timezone.utc).isoformat()
    await db.users.insert_one(user_doc)
    
    # Generate token
    from app.core.security import SecurityManager
    token = SecurityManager.create_token(user_id)
    
    return {
        "user_id": user_id,
        "username": username,
        "email": email,
        "balance": balance,
        "token": token,
        "message": "Use this token in Authorization header as: Bearer {token}"
    }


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


# ============ CRYPTO WALLET ENDPOINTS ============

@router.get("/api/crypto/currencies")
async def get_supported_cryptocurrencies(
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get supported cryptocurrencies - SIMPLE: just return list"""
    return {
        "currencies": [
            {
                "id": "usdt_trc20",
                "name": "USDT (TRC20)",
                "symbol": "USDT",
                "network": "TRC20",
                "min_deposit": 5.0
            },
            {
                "id": "usdc_bep20",
                "name": "USDC (BEP20)",
                "symbol": "USDC",
                "network": "BEP20",
                "min_deposit": 5.0
            }
        ],
        "is_mock_mode": True
    }


@router.get("/api/crypto/deposits")
async def get_crypto_deposits(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get crypto deposits - SIMPLE: just list"""
    deposits = await db.crypto_deposits.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return deposits


@router.post("/api/crypto/withdraw")
async def create_crypto_withdrawal(
    withdraw_request: CryptoWithdrawRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Withdraw - SIMPLE: just decrement balance"""
    user_id = current_user["id"]
    amount = withdraw_request.amount
    currency = withdraw_request.currency
    address = withdraw_request.wallet_address
    
    # Check balance
    user = await db.users.find_one({"id": user_id}, {"wallet_balance": 1})
    balance = user.get("wallet_balance", 0) if user else 0
    
    if balance < amount:
        return {"status": "error", "message": f"Insufficient balance. Have: {balance}, Need: {amount}"}
    
    # Decrement balance
    await db.users.update_one(
        {"id": user_id},
        {"$inc": {"wallet_balance": -amount}}
    )
    
    # Create withdrawal record
    withdrawal_id = str(uuid.uuid4())
    await db.crypto_withdrawals.insert_one({
        "id": withdrawal_id,
        "user_id": user_id,
        "amount": amount,
        "currency": currency,
        "wallet_address": address,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return {
        "status": "success",
        "withdrawal_id": withdrawal_id,
        "amount": amount,
        "currency": currency,
        "address": address
    }


@router.get("/api/crypto/withdrawals")
async def get_crypto_withdrawals(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get withdrawals - SIMPLE: just list"""
    withdrawals = await db.crypto_withdrawals.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    return withdrawals
