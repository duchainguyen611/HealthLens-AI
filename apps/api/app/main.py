import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.modules.catalog.router import router as catalog_router
from app.modules.medical_rag.retriever import load_kb
from app.modules.safety.router import router as safety_router
from app.modules.scanner.router import router as scanner_router
from app.modules.scanner.service import get_store
from app.modules.symptoms.questions import RULES_VERSION
from app.modules.voice.router import router as voice_router
from app.modules.voice.router import local_engine, tts_status

logging.basicConfig(level=logging.INFO)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_kb()  # fail fast nếu kho kiến thức có entry thiếu nguồn
    warmup = asyncio.create_task(_warm_up_voice())
    yield
    warmup.cancel()
    get_store().clear()  # tắt máy chủ = xóa mọi phiên tạm


async def _warm_up_voice() -> None:
    """Nạp model Piper và chạy thử một câu ngắn ở nền — câu đọc đầu tiên của người dùng không phải chờ khởi động."""
    try:
        engine = await asyncio.to_thread(local_engine, get_settings())
        if engine:
            await engine.synthesize("Xin chào.")
    except Exception as exc:  # noqa: BLE001 — chỉ là tối ưu, không được làm hỏng khởi động
        logging.getLogger(__name__).warning("Voice warm-up skipped: %s", type(exc).__name__)


app = FastAPI(title="HealthLens AI API", version="0.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Client-Id"],
)

for r in (catalog_router, safety_router, scanner_router, voice_router):
    app.include_router(r)


def _active_vision_provider(s: Settings) -> str:
    return "gemini" if s.vision_provider == "gemini" and s.gemini_api_key else "mock"


@app.get("/v1/health")
def health(settings: Settings = Depends(get_settings)):
    return {
        "status": "ok",
        "vision_provider": _active_vision_provider(settings),
        "tts": tts_status(settings),
        # Không lưu dữ liệu: phiên quét chỉ nằm trong bộ nhớ và tự xóa.
        "storage": "memory",
        "session_ttl_minutes": settings.session_ttl_minutes,
        "rules_version": RULES_VERSION,
        "knowledge_version": load_kb().version,
    }
