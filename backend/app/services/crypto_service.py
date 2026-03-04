"""
Crypto Service
Handles cryptocurrency payments via NOWPayments
"""
import secrets
import hmac
import hashlib
import logging
from typing import Dict, Optional
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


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


class CryptoService:
    """Service for cryptocurrency payment operations"""
    
    @staticmethod
    def generate_mock_wallet_address(network: str) -> str:
        """Generate a realistic-looking mock wallet address"""
        if network == "TRC20":
            # TRC20 addresses start with T
            return "T" + secrets.token_hex(16).upper()[:33]
        elif network == "BEP20":
            # BEP20 addresses start with 0x
            return "0x" + secrets.token_hex(20)
        return secrets.token_hex(20)
    
    @staticmethod
    async def create_payment_invoice(amount: float, currency: str, order_id: str) -> Dict:
        """
        Create a payment invoice via NOWPayments API
        
        Args:
            amount: Amount in USD
            currency: Currency code (usdt_trc20, usdc_bep20)
            order_id: Unique order identifier
            
        Returns:
            Dict with payment details
        """
        if settings.CRYPTO_MOCK_MODE or not settings.NOWPAYMENTS_API_KEY:
            # Return mock data for testing
            crypto_info = SUPPORTED_CRYPTOS.get(currency)
            return {
                "payment_id": f"mock_{order_id}",
                "pay_address": CryptoService.generate_mock_wallet_address(crypto_info["network"]),
                "pay_amount": amount,
                "pay_currency": crypto_info["nowpayments_currency"],
                "is_mock": True
            }
        
        # Real NOWPayments API call
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.nowpayments.io/v1/payment",
                    headers={
                        "x-api-key": settings.NOWPAYMENTS_API_KEY,
                        "Content-Type": "application/json"
                    },
                    json={
                        "price_amount": amount,
                        "price_currency": "usd",
                        "pay_currency": SUPPORTED_CRYPTOS[currency]["nowpayments_currency"],
                        "order_id": order_id,
                        "order_description": f"PSBET Deposit - {amount} USD",
                        "ipn_callback_url": f"{settings.FRONTEND_URL}/api/webhook/nowpayments"
                    },
                    timeout=30.0
                )
                
                if response.status_code == 201:
                    data = response.json()
                    return {
                        "payment_id": data.get("payment_id"),
                        "pay_address": data.get("pay_address"),
                        "pay_amount": data.get("pay_amount"),
                        "pay_currency": data.get("pay_currency"),
                        "is_mock": False
                    }
                else:
                    logger.error(f"NOWPayments API error: {response.status_code} - {response.text}")
                    raise Exception(f"Failed to create payment: {response.text}")
        except Exception as e:
            logger.error(f"Error creating NOWPayments invoice: {e}")
            raise
    
    @staticmethod
    async def check_payment_status(payment_id: str) -> Dict:
        """Check payment status via NOWPayments API"""
        if settings.CRYPTO_MOCK_MODE or not settings.NOWPAYMENTS_API_KEY:
            return {"payment_status": "waiting"}
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"https://api.nowpayments.io/v1/payment/{payment_id}",
                    headers={"x-api-key": settings.NOWPAYMENTS_API_KEY},
                    timeout=30.0
                )
                if response.status_code == 200:
                    return response.json()
                return {"payment_status": "unknown"}
        except Exception as e:
            logger.error(f"Error checking payment status: {e}")
            return {"payment_status": "unknown"}
    
    @staticmethod
    def verify_webhook_signature(payload: bytes, signature: str) -> bool:
        """Verify NOWPayments IPN webhook signature"""
        if not settings.NOWPAYMENTS_IPN_SECRET:
            return True  # Skip verification in mock mode
        
        expected = hmac.new(
            settings.NOWPAYMENTS_IPN_SECRET.encode(),
            payload,
            hashlib.sha512
        ).hexdigest()
        return hmac.compare_digest(expected, signature)
    
    @staticmethod
    def get_crypto_info(currency: str) -> Optional[Dict]:
        """Get cryptocurrency information"""
        return SUPPORTED_CRYPTOS.get(currency)

