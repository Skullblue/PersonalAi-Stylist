from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    SignupRequest,
    SignupResponse,
    TokenResponse,
)
from app.schemas.chat import ChatHistoryCreate, ChatHistoryResponse, ChatRequest, ChatResponse
from app.schemas.common import (
    CategoryResponse,
    ColorSynonymResponse,
    ConditionStatus,
    Season,
)
from app.schemas.feedback import FeedbackCreate, FeedbackResponse
from app.schemas.outfit import OutfitItemResponse, OutfitResponse, OutfitUpdate
from app.schemas.profile import ProfileResponse, ProfileUpdate
from app.schemas.recommendations import (
    GenerateRequest,
    GenerateResponse,
    ScoredOutfit,
)
from app.schemas.settings import SettingsResponse, SettingsUpdate
from app.schemas.wardrobe import WardrobeItemCreate, WardrobeItemResponse, WardrobeItemUpdate

__all__ = [
    "LoginRequest",
    "LoginResponse",
    "SignupRequest",
    "SignupResponse",
    "TokenResponse",
    "PasswordResetRequest",
    "PasswordResetConfirmRequest",
    "WardrobeItemCreate",
    "WardrobeItemUpdate",
    "WardrobeItemResponse",
    "CategoryResponse",
    "ColorSynonymResponse",
    "ConditionStatus",
    "Season",
    "ProfileResponse",
    "ProfileUpdate",
    "SettingsResponse",
    "SettingsUpdate",
    "OutfitResponse",
    "OutfitItemResponse",
    "OutfitUpdate",
    "FeedbackCreate",
    "FeedbackResponse",
    "ChatHistoryCreate",
    "ChatHistoryResponse",
    "ChatRequest",
    "ChatResponse",
    "GenerateRequest",
    "GenerateResponse",
    "ScoredOutfit",
]
