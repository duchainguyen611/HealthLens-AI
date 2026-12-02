from app.core.config import Settings
from app.providers.vision.base import VisionProvider
from app.providers.vision.gemini import GeminiVisionProvider
from app.providers.vision.mock import MockVisionProvider


def get_vision_provider(settings: Settings) -> VisionProvider:
    """Dùng Gemini khi máy chủ đã cấu hình; giao diện thông báo rõ khung hình được gửi tới Google."""
    if settings.vision_provider == "gemini" and settings.gemini_api_key:
        return GeminiVisionProvider(settings.gemini_api_key, settings.gemini_model, settings.gemini_timeout_s,
                                    settings.gemini_fallback_models, settings.gemini_thinking_level,
                                    total_budget_s=settings.gemini_total_budget_s)
    return MockVisionProvider()
