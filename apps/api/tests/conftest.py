import io
import os
import uuid

os.environ["HEALTHLENS_VISION_PROVIDER"] = "mock"
# Không bao giờ dùng key thật trong apps/api/.env khi chạy test.
os.environ["HEALTHLENS_GEMINI_API_KEY"] = ""
# Mặc định test không dùng Piper (test riêng trong test_tts.py dùng model thật nếu có).
os.environ["HEALTHLENS_PIPER_VOICE_PATH"] = "./__no_voice__.onnx"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from app.main import app  # noqa: E402
from app.modules.scanner.router import frame_limiter  # noqa: E402
from app.modules.scanner.service import get_store  # noqa: E402


@pytest.fixture
def client():
    frame_limiter.reset()
    get_store().clear()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def client_id():
    return str(uuid.uuid4())


@pytest.fixture
def headers(client_id):
    return {"X-Client-Id": client_id}


def make_image(sharp: bool = True, brightness: int = 140, size=(640, 480)) -> bytes:
    img = Image.new("RGB", size, (brightness, brightness, brightness))
    if sharp:
        d = ImageDraw.Draw(img)
        for x in range(0, size[0], 16):
            d.line([(x, 0), (x, size[1])], fill=(20, 20, 20), width=2)
        for y in range(0, size[1], 16):
            d.line([(0, y), (size[0], y)], fill=(240, 240, 240), width=2)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


@pytest.fixture(autouse=True)
def _reset_gemini_cooldowns():
    from app.providers.vision import gemini

    gemini._exhausted_until.clear()
    yield
    gemini._exhausted_until.clear()
