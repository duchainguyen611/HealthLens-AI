import logging
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.core.identity import get_client_id
from app.core.ratelimit import RateLimiter
from app.providers.tts import GeminiTTS, PiperTTS, TTSUnavailable

log = logging.getLogger(__name__)
router = APIRouter(prefix="/v1", tags=["voice"])
# Piper chạy cục bộ nên giới hạn chỉ để chống lạm dụng; Gemini còn bị giới hạn bởi hạn mức Google.
tts_limiter = RateLimiter(limit=120)


class TTSIn(BaseModel):
    text: str = Field(min_length=1, max_length=600)


@lru_cache
def _piper(path: str) -> PiperTTS | None:
    if not Path(path).is_file():
        return None
    try:
        return PiperTTS(path)
    except Exception as exc:  # noqa: BLE001 — thiếu thư viện/model hỏng: chạy tiếp không có Piper
        log.warning("Piper unavailable: %s", type(exc).__name__)
        return None


@lru_cache
def _gemini(api_key: str, models: tuple[str, ...], voice: str) -> GeminiTTS:
    return GeminiTTS(api_key, list(models), voice)


def local_engine(settings: Settings) -> PiperTTS | None:
    if not settings.tts_enabled or settings.tts_engine not in ("auto", "piper"):
        return None
    return _piper(settings.piper_voice_path)


def cloud_available(settings: Settings) -> bool:
    return bool(settings.tts_enabled and settings.gemini_api_key and settings.tts_engine in ("auto", "gemini"))


def tts_status(settings: Settings) -> dict:
    local = local_engine(settings) is not None
    return {
        "available": local or cloud_available(settings),
        # local: không giới hạn lượt, không gửi dữ liệu ra ngoài
        "local": local,
        "engine": "piper" if local else ("gemini" if cloud_available(settings) else None),
    }


def tts_enabled(settings: Settings) -> bool:
    return tts_status(settings)["available"]


@router.post("/tts")
async def text_to_speech(body: TTSIn, client_id: str = Depends(get_client_id),
                         settings: Settings = Depends(get_settings)):
    """Đọc NGUYÊN VĂN văn bản tiếng Việt. Ưu tiên Piper cục bộ; Gemini chỉ là dự phòng."""
    if not tts_enabled(settings):
        raise HTTPException(404, detail={"code": "tts_disabled"})
    if not tts_limiter.allow(client_id):
        raise HTTPException(429, detail={"code": "rate_limited"})
    text = " ".join(body.text.split())

    piper = local_engine(settings)
    if piper:
        try:
            return _wav(await piper.synthesize(text), "piper")
        except TTSUnavailable:
            pass  # thử Gemini nếu được phép

    if not cloud_available(settings):
        raise HTTPException(503, detail={"code": "tts_unavailable"})
    engine = _gemini(settings.gemini_api_key, tuple(settings.gemini_tts_models), settings.gemini_tts_voice)
    try:
        return _wav(await engine.synthesize(text), "gemini")
    except TTSUnavailable:
        raise HTTPException(503, detail={"code": "tts_unavailable"})


def _wav(audio: bytes, engine: str) -> Response:
    return Response(audio, media_type="audio/wav",
                    headers={"Cache-Control": "private, no-store", "X-TTS-Engine": engine})
