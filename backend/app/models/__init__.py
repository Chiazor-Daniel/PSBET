"""Pydantic models for request/response validation"""

from app.models.user import (
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    LeaderboardEntry,
    UserWalletAddressUpdate
)

from app.models.match import (
    MatchCreate,
    MatchResponse,
    ProofSubmission
)

from app.models.tournament import (
    TournamentCreate,
    TournamentResponse,
    BracketMatch
)

from app.models.chat import (
    ChatMessage,
    ChatMessageResponse
)

from app.models.dispute import (
    DisputeCreate,
    DisputeResponse,
    DisputeResolution,
    DisputeEvidenceSubmit,
    AIDisputeResponse
)

from app.models.payment import (
    DepositRequest,
    CustomDepositRequest,
    CryptoDepositRequest,
    CryptoDepositResponse,
    CryptoWithdrawRequest
)

from app.models.admin import (
    AdminLogin,
    SupportLogin
)

__all__ = [
    # User
    "UserCreate",
    "UserLogin",
    "UserResponse",
    "TokenResponse",
    "ForgotPasswordRequest",
    "ResetPasswordRequest",
    "LeaderboardEntry",
    "UserWalletAddressUpdate",
    # Match
    "MatchCreate",
    "MatchResponse",
    "ProofSubmission",
    # Tournament
    "TournamentCreate",
    "TournamentResponse",
    "BracketMatch",
    # Chat
    "ChatMessage",
    "ChatMessageResponse",
    # Dispute
    "DisputeCreate",
    "DisputeResponse",
    "DisputeResolution",
    "DisputeEvidenceSubmit",
    "AIDisputeResponse",
    # Payment
    "DepositRequest",
    "CustomDepositRequest",
    "CryptoDepositRequest",
    "CryptoDepositResponse",
    "CryptoWithdrawRequest",
    # Admin
    "AdminLogin",
    "SupportLogin",
]

