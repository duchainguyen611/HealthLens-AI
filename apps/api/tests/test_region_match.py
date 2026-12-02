"""Chọn một vùng nhưng quét vùng khác -> báo không hợp lệ, bỏ khung hình, cho quét lại."""

import pytest
from conftest import make_image
from test_quick_scan import _scan_with_frame, gemini_enabled, red_flags_all_no  # noqa: F401 (fixture)

from app.modules.scanner.service import get_store
from app.providers.vision.gemini import REGION_MATCH_HINTS, _system_prompt
from app.modules.catalog.regions import REGIONS

WRONG = {"region_match": False, "detected_subject": "bàn tay", "region_visible": False, "image_quality": "adequate",
         "findings": [{"description": "Da bàn tay có vết đỏ"}], "possible_conditions": [{"name": "Viêm da", "reason": "x"}],
         "limitations": [], "visual_concern": "urgent", "no_abnormality_seen": False}
RIGHT = {"region_match": True, "detected_subject": "khuôn mặt", "region_visible": True, "image_quality": "adequate",
         "findings": [{"description": "Da mặt trông bình thường"}], "possible_conditions": [], "limitations": [],
         "visual_concern": "none", "no_abnormality_seen": True}


def test_every_region_has_match_hint_in_prompt():
    for rid, region in REGIONS.items():
        assert REGION_MATCH_HINTS[rid] in _system_prompt(rid, region.label)


def test_wrong_region_rejected_and_not_used(client, headers, gemini_enabled):
    gemini_enabled(WRONG)
    sid, frame = _scan_with_frame(client, headers, region="face")
    assert frame["region_match"] is False
    assert frame["detected_subject"] == "bàn tay"
    assert "không phải khuôn mặt" in frame["camera_guidance"]
    # Không lộ phân tích của ảnh sai vùng
    assert frame["findings"] == [] and frame["possible_conditions"] == [] and frame["visual_concern"] == "none"
    s = get_store()._data[sid]
    assert s.vision is None and s.frames_analyzed == 0 and s.rejected_frames == 1 and s.status == "created"


def test_rescan_after_wrong_region_works(client, headers, monkeypatch):
    import json

    import httpx

    from app.core.config import Settings, get_settings
    from app.main import app
    from app.providers.vision import gemini

    replies = [WRONG, RIGHT]

    def handler(request):
        payload = replies.pop(0)
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]})

    real = httpx.AsyncClient
    monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{**base.model_dump(), "vision_provider": "gemini",
                                                                 "gemini_api_key": "k"})
    try:
        sid, first = _scan_with_frame(client, headers, region="face")
        assert first["region_match"] is False
        r = client.post(f"/v1/scans/{sid}/frames", headers=headers, files={"file": ("f.jpg", make_image(), "image/jpeg")})
        frame = r.json()["frame"]
        assert frame["region_match"] is True and frame["no_abnormality_seen"] is True
        client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": red_flags_all_no("face")})
        result = client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()
        assert result["triage"]["normal"] is True  # kết quả chỉ dựa trên khung hình đúng vùng
    finally:
        app.dependency_overrides.clear()


def test_wrong_region_frames_have_their_own_cap(client, headers, gemini_enabled, monkeypatch):
    from app.core.config import get_settings
    from app.main import app

    gemini_enabled(WRONG)
    base = app.dependency_overrides[get_settings]()
    monkeypatch.setitem(app.dependency_overrides, get_settings,
                        lambda: base.model_copy(update={"max_rejected_frames_per_scan": 2}))
    sid, _ = _scan_with_frame(client, headers, region="face")
    client.post(f"/v1/scans/{sid}/frames", headers=headers, files={"file": ("f.jpg", make_image(), "image/jpeg")})
    r = client.post(f"/v1/scans/{sid}/frames", headers=headers, files={"file": ("f.jpg", make_image(), "image/jpeg")})
    assert r.status_code == 429 and r.json()["detail"]["code"] == "frame_limit_reached"


@pytest.mark.parametrize("subject,expected", [("bàn tay", "bàn tay"), ("Ung thư da", None), ("x" * 200, "x" * 60)])
def test_detected_subject_sanitized(subject, expected):
    from app.modules.results.validator import safe_subject

    assert safe_subject(subject) == expected


def test_ai_error_is_not_treated_as_wrong_region(client, headers, monkeypatch):
    import httpx

    from app.core.config import Settings, get_settings
    from app.main import app
    from app.providers.vision import gemini

    transport = httpx.MockTransport(lambda req: httpx.Response(500))
    real = httpx.AsyncClient
    monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{**base.model_dump(), "vision_provider": "gemini",
                                                                 "gemini_api_key": "k"})
    try:
        _, frame = _scan_with_frame(client, headers, region="face")
        assert frame["region_match"] is True  # lỗi AI: không kết luận sai vùng
    finally:
        app.dependency_overrides.clear()
