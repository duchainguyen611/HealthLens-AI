"""Text-to-speech tiếng Việt.

- PiperTTS: chạy cục bộ trên máy chủ (offline, không giới hạn lượt, dữ liệu không rời máy chủ). Mặc định.
- GeminiTTS: dự phòng qua Google (hạn mức miễn phí rất thấp, cần đồng ý gửi dữ liệu cho AI cloud).

Chỉ ĐỌC NGUYÊN VĂN văn bản ứng dụng đã tạo/kiểm duyệt (hướng dẫn camera, kết quả) — không để model
tự sinh lời tư vấn (blueprint §9.3).
"""

import asyncio
import base64
import hashlib
import threading
import io
import logging
import re
import time
import wave
from collections import OrderedDict

import httpx

log = logging.getLogger(__name__)

_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
_RETRYABLE = {429, 500, 502, 503, 504, 404}


class TTSUnavailable(Exception):
    pass


def _cooldown_seconds(resp: httpx.Response) -> float:
    """Thời gian tạm bỏ qua model sau khi bị 429/503 (tôn trọng retryDelay của Google, tối đa 1 giờ)."""
    if resp.status_code != 429:
        return 20.0
    try:
        for d in resp.json().get("error", {}).get("details", []):
            m = re.fullmatch(r"(\d+(?:\.\d+)?)s", str(d.get("retryDelay", "")))
            if m:
                return min(float(m.group(1)), 3600.0)
    except ValueError:
        pass
    return 60.0


def _to_wav(data: bytes, mime: str) -> bytes:
    if data[:4] == b"RIFF":
        return data
    # PCM 16-bit little-endian, ví dụ "audio/L16;codec=pcm;rate=24000"
    rate = 24000
    for part in mime.split(";"):
        if part.strip().startswith("rate="):
            rate = int(part.split("=")[1])
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data)
    return buf.getvalue()


class GeminiTTS:
    def __init__(self, api_key: str, models: list[str], voice: str, timeout_s: float = 30.0, cache_size: int = 200):
        self.api_key = api_key
        self.models = models
        self.voice = voice
        self.timeout_s = timeout_s
        self._cache: OrderedDict[str, bytes] = OrderedDict()
        self._cache_size = cache_size
        # model -> thời điểm (monotonic) được thử lại; tránh gọi model đã hết hạn mức.
        self._cooldown: dict[str, float] = {}

    async def synthesize(self, text: str) -> bytes:
        key = hashlib.sha256(f"{self.voice}|{text}".encode()).hexdigest()
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        body = {
            "contents": [{"parts": [{"text": text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": self.voice}}},
            },
        }
        last = "unknown"
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            now = time.monotonic()
            candidates = [m for m in self.models if self._cooldown.get(m, 0) <= now]
            if not candidates:
                raise TTSUnavailable("all models cooling down")
            for model in candidates:
                try:
                    r = await client.post(_ENDPOINT.format(model=model), headers={"x-goog-api-key": self.api_key}, json=body)
                    if r.status_code in _RETRYABLE:
                        last = f"HTTP {r.status_code}"
                        if r.status_code in (429, 503):
                            self._cooldown[model] = time.monotonic() + _cooldown_seconds(r)
                        continue
                    r.raise_for_status()
                    inline = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                    audio = _to_wav(base64.b64decode(inline["data"]), inline.get("mimeType", ""))
                    self._cache[key] = audio
                    if len(self._cache) > self._cache_size:
                        self._cache.popitem(last=False)
                    return audio
                except httpx.TimeoutException:
                    last = "timeout"
                    continue
                except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                    last = type(exc).__name__
                    break
        log.warning("Gemini TTS failed: %s", last)
        raise TTSUnavailable(last)


class _LRU:
    def __init__(self, size: int):
        self.size = size
        self.data: OrderedDict[str, bytes] = OrderedDict()

    def get(self, key: str) -> bytes | None:
        if key in self.data:
            self.data.move_to_end(key)
            return self.data[key]
        return None

    def put(self, key: str, value: bytes) -> None:
        self.data[key] = value
        if len(self.data) > self.size:
            self.data.popitem(last=False)


class PiperTTS:
    """Giọng tiếng Việt offline bằng Piper (onnxruntime, CPU)."""

    def __init__(self, model_path: str, cache_size: int = 300):
        from piper import PiperVoice  # import muộn: chỉ cần khi dùng Piper

        self.voice = PiperVoice.load(model_path)
        self._lock = threading.Lock()  # phiên ONNX dùng chung — tuần tự hóa cho an toàn
        self._cache = _LRU(cache_size)

    def _synth(self, text: str) -> bytes:
        buf = io.BytesIO()
        with self._lock, wave.open(buf, "wb") as w:
            self.voice.synthesize_wav(text, w)
        return buf.getvalue()

    async def synthesize(self, text: str) -> bytes:
        key = hashlib.sha256(text.encode()).hexdigest()
        cached = self._cache.get(key)
        if cached:
            return cached
        try:
            audio = await asyncio.to_thread(self._synth, text)
        except Exception as exc:  # noqa: BLE001 — lỗi engine bất kỳ -> chuyển dự phòng
            log.warning("Piper TTS failed: %s", type(exc).__name__)
            raise TTSUnavailable(type(exc).__name__) from exc
        self._cache.put(key, audio)
        return audio
