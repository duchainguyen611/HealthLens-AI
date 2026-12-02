"""Kho phiên quét TẠM trong bộ nhớ — không ghi xuống đĩa, không database.

- Mỗi phiên tự xóa sau session_ttl_minutes, khi người dùng bấm xóa, hoặc khi máy chủ khởi động lại.
- Ảnh không bao giờ được giữ: khung hình chỉ xử lý rồi bỏ.
- Giới hạn số phiên để tránh bị dùng cạn bộ nhớ.
"""

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status

TERMINAL = {"completed", "emergency", "stopped"}


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@dataclass
class ScanSession:
    client_id: str
    region: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "created"  # created | awaiting_symptoms | completed | emergency | stopped
    image_quality: str | None = None
    frames_analyzed: int = 0
    rejected_frames: int = 0  # khung hình sai vùng — không tính vào giới hạn, nhưng có trần riêng
    vision: dict | None = None
    answers: dict | None = None
    result: dict | None = None
    triage_level: str | None = None
    created_at: datetime = field(default_factory=utcnow)


class SessionStore:
    def __init__(self, ttl_minutes: int, max_sessions: int):
        self.ttl = timedelta(minutes=ttl_minutes)
        self.max_sessions = max_sessions
        self._data: dict[str, ScanSession] = {}
        self._lock = threading.Lock()

    def _purge(self) -> None:
        cutoff = utcnow() - self.ttl
        for sid in [k for k, s in self._data.items() if s.created_at < cutoff]:
            del self._data[sid]

    def create(self, client_id: str, region: str) -> ScanSession:
        with self._lock:
            self._purge()
            if len(self._data) >= self.max_sessions:
                raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail={"code": "server_busy"})
            s = ScanSession(client_id=client_id, region=region)
            self._data[s.id] = s
            return s

    def get_owned(self, scan_id: str, client_id: str) -> ScanSession:
        with self._lock:
            self._purge()
            s = self._data.get(scan_id)
        # 404 cho cả "không tồn tại", "đã hết hạn" và "không phải của bạn" để tránh dò ID.
        if s is None or s.client_id != client_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail={"code": "scan_not_found"})
        return s

    def delete(self, scan_id: str) -> None:
        with self._lock:
            self._data.pop(scan_id, None)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def __len__(self) -> int:
        with self._lock:
            self._purge()
            return len(self._data)


_store: SessionStore | None = None


def get_store() -> SessionStore:
    global _store
    if _store is None:
        from app.core.config import get_settings

        s = get_settings()
        _store = SessionStore(s.session_ttl_minutes, s.max_sessions)
    return _store


def require_open(session: ScanSession) -> None:
    if session.status in TERMINAL:
        raise HTTPException(status.HTTP_409_CONFLICT, detail={"code": "scan_closed", "status": session.status})
