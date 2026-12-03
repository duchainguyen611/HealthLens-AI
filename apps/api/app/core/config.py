from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Cấu hình đọc từ biến môi trường (tiền tố HEALTHLENS_) hoặc file .env.

    Ứng dụng KHÔNG lưu dữ liệu: không database, không lưu ảnh. Phiên quét chỉ nằm trong bộ nhớ
    máy chủ và tự xóa sau session_ttl_minutes.
    """

    model_config = SettingsConfigDict(env_file=".env", env_prefix="HEALTHLENS_", extra="ignore")

    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # ---- Phiên quét tạm trong bộ nhớ ----
    session_ttl_minutes: int = 30
    max_sessions: int = 2000  # chặn dùng cạn bộ nhớ

    # ---- AI ----
    # mock | gemini. Mặc định mock: không gửi ảnh ra dịch vụ bên ngoài.
    vision_provider: str = "mock"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    # Dùng khi model chính quá tải (503/429), hết thời gian chờ hoặc không còn khả dụng.
    # Mỗi model có hạn mức miễn phí riêng. Không dùng bản "lite": hay bỏ sót dấu hiệu (trả "bình thường" sai).
    # Model hết hạn mức ngày bị bỏ qua tới giờ Google reset, rồi tự quay lại model chính (xem gemini.py).
    gemini_fallback_models: list[str] = ["gemini-3.7-flash", "gemini-3.5-flash", "gemini-3.6-flash", "gemini-3-flash-preview"]
    gemini_thinking_level: str | None = "low"
    # Thời gian chờ tối đa cho MỖI model trong chuỗi (429/503 trả về ngay nên chủ yếu áp cho model treo).
    gemini_timeout_s: float = 20.0
    # Tổng thời gian cho cả chuỗi dự phòng — người dùng không phải chờ quá lâu cho một khung hình.
    # Phải nhỏ hơn proxyTimeout của web (apps/web/next.config.ts, 70 s).
    gemini_total_budget_s: float = 60.0

    # ---- Giọng đọc tiếng Việt ----
    tts_enabled: bool = True
    # auto: Piper cục bộ nếu có model, nếu không thì Gemini | piper | gemini
    tts_engine: str = "auto"
    piper_voice_path: str = "./data/voices/vi_VN-vais1000-medium.onnx"
    # Hạn mức miễn phí của TTS rất thấp (có model chỉ 10 lượt/ngày) — dùng nhiều model để dự phòng.
    gemini_tts_models: list[str] = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview"]
    gemini_tts_voice: str = "Kore"

    # ---- Giới hạn ----
    max_frame_bytes: int = 4_000_000
    max_frames_per_scan: int = 5
    # Khung hình bị từ chối vì quét sai vùng (mỗi lần vẫn tốn một lượt gọi AI).
    max_rejected_frames_per_scan: int = 15
    frames_per_minute: int = 12


@lru_cache
def get_settings() -> Settings:
    return Settings()
