import base64
import io
import json
import wave

import httpx
import pytest

from app.core.config import Settings, get_settings
from app.main import app
from app.modules.voice import router as voice_router
from app.providers import tts


def _pcm_reply(calls: list):
    def handler(request: httpx.Request) -> httpx.Response:
        model = request.url.path.split("/models/")[1].split(":")[0]
        body = json.loads(request.content)
        calls.append((model, body["contents"][0]["parts"][0]["text"]))
        if model == "busy-tts":
            return httpx.Response(503)
        pcm = b"\x00\x01" * 2400
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"inlineData": {
            "mimeType": "audio/L16;codec=pcm;rate=24000", "data": base64.b64encode(pcm).decode()}}]}}]})
    return handler


@pytest.fixture
def tts_on(monkeypatch):
    calls: list = []
    transport = httpx.MockTransport(_pcm_reply(calls))
    real = httpx.AsyncClient
    monkeypatch.setattr(tts.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    voice_router._gemini.cache_clear()
    voice_router.tts_limiter.reset()
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{
        **base.model_dump(), "gemini_api_key": "test-key", "gemini_tts_models": ["busy-tts", "ok-tts"], "tts_engine": "gemini"})
    yield calls
    app.dependency_overrides.clear()
    voice_router._gemini.cache_clear()




def test_tts_returns_wav_with_fallback_and_cache(client, headers, tts_on):
    r = client.post("/v1/tts", headers=headers, json={"text": "Giữ   điện thoại yên."})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    with wave.open(io.BytesIO(r.content)) as w:
        assert w.getframerate() == 24000 and w.getnchannels() == 1
    assert [c[0] for c in tts_on] == ["busy-tts", "ok-tts"]
    assert tts_on[-1][1] == "Giữ điện thoại yên."  # đọc nguyên văn (đã gộp khoảng trắng)
    n = len(tts_on)
    client.post("/v1/tts", headers=headers, json={"text": "Giữ điện thoại yên."})
    assert len(tts_on) == n  # lấy từ cache, không gọi lại Google


def test_tts_limits(client, headers, tts_on):
    assert client.post("/v1/tts", headers=headers, json={"text": "a" * 601}).status_code == 422
    assert client.post("/v1/tts", json={"text": "x"}).status_code == 401


def test_tts_disabled_without_key(client, headers):
    assert client.post("/v1/tts", headers=headers, json={"text": "Xin chào"}).status_code == 404


def test_tts_skips_model_in_cooldown_after_quota_error(client, headers, monkeypatch):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        model = request.url.path.split("/models/")[1].split(":")[0]
        calls.append(model)
        if model == "quota-tts":
            return httpx.Response(429, json={"error": {"details": [{"retryDelay": "120s"}]}})
        pcm = b"\x00\x01" * 100
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"inlineData": {
            "mimeType": "audio/L16;rate=24000", "data": base64.b64encode(pcm).decode()}}]}}]})

    transport = httpx.MockTransport(handler)
    real = httpx.AsyncClient
    monkeypatch.setattr(tts.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    voice_router._gemini.cache_clear()
    voice_router.tts_limiter.reset()
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{
        **base.model_dump(), "gemini_api_key": "test-key", "gemini_tts_models": ["quota-tts", "ok-tts"], "tts_engine": "gemini"})
    try:
        assert client.post("/v1/tts", headers=headers, json={"text": "Câu một"}).status_code == 200
        assert client.post("/v1/tts", headers=headers, json={"text": "Câu hai"}).status_code == 200
        # Model hết hạn mức chỉ bị gọi 1 lần, lần sau bỏ qua thẳng.
        assert calls == ["quota-tts", "ok-tts", "ok-tts"]
    finally:
        app.dependency_overrides.clear()
        voice_router._gemini.cache_clear()


API_DIR = __import__("pathlib").Path(__file__).resolve().parents[1]
PIPER_MODEL = API_DIR / "data" / "voices" / "vi_VN-vais1000-medium.onnx"


@pytest.mark.skipif(not PIPER_MODEL.is_file(), reason="chưa tải giọng Piper tiếng Việt")
def test_piper_local_voice_is_unlimited(client, headers):
    voice_router.tts_limiter.reset()
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{
        **base.model_dump(), "piper_voice_path": str(PIPER_MODEL), "gemini_api_key": ""})
    try:
        health = client.get("/v1/health").json()["tts"]
        assert health == {"available": True, "local": True, "engine": "piper"}
        for i in range(5):
            r = client.post("/v1/tts", headers=headers, json={"text": f"Kết quả lần {i}: cần theo dõi. Gọi một một năm khi khó thở."})
            assert r.status_code == 200 and r.headers["x-tts-engine"] == "piper"
            with wave.open(io.BytesIO(r.content)) as w:
                assert w.getnframes() / w.getframerate() > 1.0
    finally:
        app.dependency_overrides.clear()


def test_piper_failure_falls_back_to_gemini(client, headers, tts_on, monkeypatch):
    class BrokenPiper:
        async def synthesize(self, text):
            raise tts.TTSUnavailable("boom")

    monkeypatch.setattr(voice_router, "local_engine", lambda s: BrokenPiper())
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{
        **base.model_dump(), "gemini_api_key": "test-key", "gemini_tts_models": ["ok-tts"]})
    r = client.post("/v1/tts", headers=headers, json={"text": "Xin chào"})
    assert r.status_code == 200 and r.headers["x-tts-engine"] == "gemini"
