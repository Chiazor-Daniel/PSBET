"""
Stripe Payment Integration
Handles checkout sessions and webhook verification
"""
import stripe
import hmac
import hashlib
import uuid
from typing import Dict, List, Optional
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)


class CheckoutSessionRequest(BaseModel):
    """Request model for creating a checkout session"""
    amount: float
    currency: str = "usd"
    success_url: str
    cancel_url: str
    metadata: Dict[str, str] = {}
    payment_methods: List[str] = ["card"]


class CheckoutSessionResponse(BaseModel):
    """Response model for checkout session"""
    session_id: str
    url: str


class WebhookResponse(BaseModel):
    """Response model for webhook handling"""
    payment_status: str
    session_id: str
    metadata: Dict[str, str] = {}


class StripeIntegration:
    """
    Stripe payment integration
    Handles checkout sessions and webhook verification
    """
    
    def __init__(self, api_key: str, webhook_secret: Optional[str] = None):
        """
        Initialize Stripe integration
        
        Args:
            api_key: Stripe API key
            webhook_secret: Webhook signing secret (optional)
        """
        self.api_key = api_key
        self.webhook_secret = webhook_secret
        stripe.api_key = api_key
    
    async def create_checkout_session(
        self, 
        request: CheckoutSessionRequest
    ) -> CheckoutSessionResponse:
        """Mock checkout session for testing"""
        session_id = f"mock_session_{uuid.uuid4().hex[:8]}"
        url = f"https://psbet.com/mock-payment?session_id={session_id}&amount={request.amount}"
        logger.info(f"Created MOCK Stripe checkout session: {session_id}")
        return CheckoutSessionResponse(
            session_id=session_id,
            url=url
        )
    
    async def handle_webhook(
        self, 
        payload: bytes, 
        signature: str
    ) -> WebhookResponse:
        """Mock webhook handling for testing"""
        import json
        try:
            event = json.loads(payload)
            if event['type'] == 'checkout.session.completed':
                session = event['data']['object']
                return WebhookResponse(
                    payment_status="paid",
                    session_id=session.get('id', 'mock_id'),
                    metadata=session.get('metadata', {})
                )
            return WebhookResponse(
                payment_status="pending",
                session_id="",
                metadata={}
            )
        except Exception as e:
            logger.error(f"Mock webhook handling error: {str(e)}")
            return WebhookResponse(payment_status="pending", session_id="", metadata={})

    async def get_session_status(self, session_id: str) -> Dict:
        """Mock session status retrieval"""
        return {
            "payment_status": "paid",
            "status": "complete",
            "metadata": {}
        }

