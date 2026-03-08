"""
Wallet Service
Handles deposits, withdrawals, and payment processing
Extracted from server.py
"""
import uuid
import logging
from datetime import datetime, timezone
from typing import Dict, Optional
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.core.constants import DEPOSIT_PACKAGES
from app.core.utils import transform_document, transform_documents
from app.integrations.stripe_integration import StripeIntegration, CheckoutSessionRequest
from app.services.crypto_service import CryptoService, SUPPORTED_CRYPTOS as CRYPTO_CURRENCIES
from app.models.payment import (
    DepositRequest,
    CustomDepositRequest,
    CryptoDepositRequest,
    CryptoDepositResponse,
    CryptoWithdrawRequest
)

logger = logging.getLogger(__name__)


class WalletService:
    """Service for wallet and payment operations"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.stripe = StripeIntegration(settings.STRIPE_API_KEY)
    
    async def create_package_deposit(
        self,
        deposit_data: DepositRequest,
        user_id: str,
        user_email: str
    ) -> Dict:
        """Create Stripe checkout for package deposit - extracted from server.py lines 3916-3963"""
        package = DEPOSIT_PACKAGES.get(deposit_data.package_id)
        if not package:
            raise HTTPException(status_code=400, detail="Invalid package")
        
        # Create checkout session
        checkout_request = CheckoutSessionRequest(
            amount=package["amount"],
            currency="usd",
            success_url=f"{settings.FRONTEND_URL}/deposit/success?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{settings.FRONTEND_URL}/deposit/cancel",
            customer_email=user_email,
            metadata={
                "user_id": user_id,
                "package_id": deposit_data.package_id,
                "bonus_amount": str(package["bonus"])
            }
        )
        
        response = await self.stripe.create_checkout_session(checkout_request)
        
        # Store pending deposit
        deposit_id = str(uuid.uuid4())
        await self.db.pending_deposits.insert_one({
            "id": deposit_id,
            "user_id": user_id,
            "session_id": response.session_id,
            "amount": package["amount"],
            "bonus": package["bonus"],
            "package_id": deposit_data.package_id,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        
        logger.info(f"Package deposit created: {deposit_id} for user {user_id}")
        
        return {
            "checkout_url": response.url,
            "session_id": response.session_id,
            "amount": package["amount"],
            "bonus": package["bonus"]
        }
    
    async def create_custom_deposit(
        self,
        deposit_data: CustomDepositRequest,
        user_id: str,
        user_email: str
    ) -> Dict:
        """Create Stripe checkout for custom amount - extracted from server.py lines 3868-3914"""
        if deposit_data.amount < 5:
            raise HTTPException(status_code=400, detail="Minimum deposit is $5")
        if deposit_data.amount > 10000:
            raise HTTPException(status_code=400, detail="Maximum deposit is $10,000")
        
        # Create checkout session
        checkout_request = CheckoutSessionRequest(
            amount=deposit_data.amount,
            currency="usd",
            success_url=f"{settings.FRONTEND_URL}/deposit/success?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{settings.FRONTEND_URL}/deposit/cancel",
            customer_email=user_email,
            metadata={
                "user_id": user_id,
                "custom_amount": str(deposit_data.amount)
            }
        )
        
        response = await self.stripe.create_checkout_session(checkout_request)
        
        # Store pending deposit
        deposit_id = str(uuid.uuid4())
        await self.db.pending_deposits.insert_one({
            "id": deposit_id,
            "user_id": user_id,
            "session_id": response.session_id,
            "amount": deposit_data.amount,
            "bonus": 0,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        
        logger.info(f"Custom deposit created: {deposit_id} for user {user_id}, amount: ${deposit_data.amount}")
        
        return {
            "checkout_url": response.url,
            "session_id": response.session_id,
            "amount": deposit_data.amount
        }
    
    async def get_session_status(self, session_id: str) -> Dict:
        """Get Stripe session status - extracted from server.py lines 3965-3980"""
        try:
            status = await self.stripe.get_session_status(session_id)
            return {
                "status": status.get("status"),
                "payment_status": status.get("payment_status"),
                "amount_total": status.get("amount_total", 0) / 100  # Convert cents to dollars
            }
        except Exception as e:
            logger.error(f"Error getting session status: {e}")
            raise HTTPException(status_code=400, detail=str(e))

    async def handle_stripe_webhook(self, payload: bytes, signature: str) -> Dict:
        """Handle Stripe webhook - extracted from server.py lines 4005-4034"""
        try:
            webhook_response = await self.stripe.handle_webhook(payload, signature)

            if webhook_response.event_type == "checkout.session.completed":
                session_id = webhook_response.data.get("id")
                metadata = webhook_response.data.get("metadata", {})
                user_id = metadata.get("user_id")
                amount_total = webhook_response.data.get("amount_total", 0) / 100  # Cents to dollars

                # Find pending deposit
                pending = await self.db.pending_deposits.find_one({"session_id": session_id})
                if pending:
                    bonus = pending.get("bonus", 0)
                    total_credit = amount_total + bonus

                    # Update user balance
                    await self.db.users.update_one(
                        {"id": user_id},
                        {"$inc": {"wallet_balance": total_credit}}
                    )

                    # Mark deposit as completed
                    await self.db.pending_deposits.update_one(
                        {"session_id": session_id},
                        {"$set": {
                            "status": "completed",
                            "completed_at": datetime.now(timezone.utc).isoformat()
                        }}
                    )

                    # Record transaction
                    await self.db.transactions.insert_one({
                        "id": str(uuid.uuid4()),
                        "user_id": user_id,
                        "type": "deposit",
                        "amount": amount_total,
                        "bonus": bonus,
                        "total": total_credit,
                        "method": "stripe",
                        "session_id": session_id,
                        "created_at": datetime.now(timezone.utc).isoformat()
                    })

                    logger.info(f"Stripe deposit completed: user {user_id}, amount: ${total_credit}")

            return {"status": "success"}
        except Exception as e:
            logger.error(f"Stripe webhook error: {e}")
            raise HTTPException(status_code=400, detail=str(e))

    async def create_crypto_deposit(
        self,
        deposit_data: CryptoDepositRequest,
        user_id: str
    ) -> CryptoDepositResponse:
        """Create crypto deposit - extracted from server.py lines 3982-4003"""
        if deposit_data.amount < 10:
            raise HTTPException(status_code=400, detail="Minimum crypto deposit is $10")

        # Create payment invoice
        order_id = str(uuid.uuid4())
        invoice = await CryptoService.create_payment_invoice(
            amount=deposit_data.amount,
            currency=deposit_data.currency,
            order_id=order_id
        )

        # Store pending crypto deposit
        await self.db.crypto_deposits.insert_one({
            "id": order_id,
            "user_id": user_id,
            "amount": deposit_data.amount,
            "currency": deposit_data.currency,
            "payment_id": invoice.get("payment_id"),
            "wallet_address": invoice.get("pay_address"),
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        })

        logger.info(f"Crypto deposit created: {order_id} for user {user_id}")

        return CryptoDepositResponse(
            order_id=order_id,
            payment_id=invoice.get("payment_id", ""),
            wallet_address=invoice.get("pay_address", ""),
            amount=deposit_data.amount,
            currency=deposit_data.currency,
            status="pending"
        )

    async def handle_nowpayments_webhook(self, payload: Dict) -> Dict:
        """Handle NOWPayments webhook - extracted from server.py lines 3750-3861"""
        try:
            payment_id = payload.get("payment_id")
            payment_status = payload.get("payment_status")
            order_id = payload.get("order_id")

            # Find crypto deposit
            deposit = await self.db.crypto_deposits.find_one({"id": order_id})
            if not deposit:
                logger.warning(f"Crypto deposit not found: {order_id}")
                return {"status": "not_found"}

            # Update deposit status
            await self.db.crypto_deposits.update_one(
                {"id": order_id},
                {"$set": {
                    "status": payment_status,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )

            # If payment confirmed, credit user
            if payment_status in ["finished", "confirmed"]:
                user_id = deposit["user_id"]
                amount = deposit["amount"]

                # Update user balance
                await self.db.users.update_one(
                    {"id": user_id},
                    {"$inc": {"wallet_balance": amount}}
                )

                # Record transaction
                await self.db.transactions.insert_one({
                    "id": str(uuid.uuid4()),
                    "user_id": user_id,
                    "type": "crypto_deposit",
                    "amount": amount,
                    "currency": deposit["currency"],
                    "method": "crypto",
                    "payment_id": payment_id,
                    "created_at": datetime.now(timezone.utc).isoformat()
                })

                logger.info(f"Crypto deposit confirmed: user {user_id}, amount: ${amount}")

            return {"status": "success"}
        except Exception as e:
            logger.error(f"NOWPayments webhook error: {e}")
            raise HTTPException(status_code=400, detail=str(e))

    async def get_wallet_balance(self, user_id: str) -> Dict:
        """Get user wallet balance"""
        user = await self.db.users.find_one({"id": user_id}, {"_id": 0, "wallet_balance": 1})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return {"balance": user.get("wallet_balance", 0.0)}

    async def get_supported_currencies(self) -> Dict:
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
                for key, val in CRYPTO_CURRENCIES.items()
            ],
            "is_mock_mode": settings.CRYPTO_MOCK_MODE
        }

    async def get_crypto_deposits(self, user_id: str) -> list:
        """Get user's crypto deposit history"""
        deposits = await self.db.crypto_deposits.find(
            {"user_id": user_id},
            {"_id": 0}
        ).sort("created_at", -1).to_list(50)
        return transform_documents(deposits)

    async def create_crypto_withdrawal(
        self,
        withdraw_request: CryptoWithdrawRequest,
        user_id: str,
        username: str
    ) -> Dict:
        """Request a crypto withdrawal to user's wallet address"""
        if withdraw_request.currency not in CRYPTO_CURRENCIES:
            raise HTTPException(status_code=400, detail="Unsupported cryptocurrency")
        
        # Get user balance
        user = await self.db.users.find_one({"id": user_id}, {"wallet_balance": 1})
        if not user or user["wallet_balance"] < withdraw_request.amount:
            raise HTTPException(status_code=400, detail="Insufficient balance")
        
        crypto_info = CRYPTO_CURRENCIES[withdraw_request.currency]
        
        if withdraw_request.amount < crypto_info["min_deposit"]:
            raise HTTPException(
                status_code=400,
                detail=f"Minimum withdrawal is ${crypto_info['min_deposit']}"
            )
        
        # Validate wallet address format
        if withdraw_request.currency == "usdt_trc20" and not withdraw_request.wallet_address.startswith("T"):
            raise HTTPException(status_code=400, detail="Invalid TRC20 address (must start with T)")
        if withdraw_request.currency == "usdc_bep20" and not withdraw_request.wallet_address.startswith("0x"):
            raise HTTPException(status_code=400, detail="Invalid BEP20 address (must start with 0x)")
        
        withdrawal_id = str(uuid.uuid4())
        
        # Deduct from user balance immediately
        await self.db.users.update_one(
            {"id": user_id},
            {"$inc": {"wallet_balance": -withdraw_request.amount}}
        )
        
        # Create withdrawal record
        withdrawal_doc = {
            "id": withdrawal_id,
            "user_id": user_id,
            "username": username,
            "amount": withdraw_request.amount,
            "currency": withdraw_request.currency,
            "currency_name": crypto_info["name"],
            "network": crypto_info["network"],
            "wallet_address": withdraw_request.wallet_address,
            "status": "processing",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await self.db.crypto_withdrawals.insert_one(withdrawal_doc)
        logger.info(f"Crypto withdrawal created: {withdrawal_id} for user {user_id}, amount: ${withdraw_request.amount}")
        
        return withdrawal_doc

    async def get_crypto_withdrawals(self, user_id: str) -> list:
        """Get user's withdrawal history"""
        withdrawals = await self.db.crypto_withdrawals.find(
            {"user_id": user_id},
            {"_id": 0}
        ).sort("created_at", -1).to_list(50)
        return transform_documents(withdrawals)

