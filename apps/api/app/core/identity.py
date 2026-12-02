"""Định danh phiên trình duyệt.

Không có tài khoản. Frontend sinh một UUID ngẫu nhiên cho mỗi tab (sessionStorage) và gửi qua
header X-Client-Id; backend chỉ dùng nó để đảm bảo người khác không đọc được phiên quét của bạn.
Giá trị được băm trước khi giữ trong bộ nhớ.
"""

import uuid

from fastapi import Header, HTTPException, status

_NS = uuid.NAMESPACE_URL


def _unauth(code: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail={"code": code})


def anon_identity(raw_client_id: str) -> str:
    try:
        raw = str(uuid.UUID(raw_client_id))
    except (ValueError, TypeError):
        raise _unauth("invalid_client_id")
    return str(uuid.uuid5(_NS, f"healthlens:anon:{raw}"))


def get_client_id(x_client_id: str | None = Header(default=None)) -> str:
    if not x_client_id:
        raise _unauth("missing_client_id")
    return anon_identity(x_client_id)
