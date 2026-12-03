"""Luồng quét nhanh: camera -> nhận diện ngay -> chỉ đánh dấu dấu hiệu nguy hiểm -> kết quả."""

import json

import httpx
import pytest
from conftest import make_image

from app.core.config import Settings, get_settings
from app.main import app
from app.modules.safety.engine import evaluate
from app.modules.symptoms.questions import questions_for
from app.providers.vision import gemini


def red_flags_all_no(region: str) -> dict[str, str]:
    return {q.id: "no" for q in questions_for(region) if q.red_flag}


def test_quick_answers_only_red_flags_gives_level_not_unknown():
    a = evaluate("face", red_flags_all_no("face"))
    assert a.level == "2" and a.missing == []


def test_every_red_flag_has_quick_label():
    for region in ("face", "skin", "wound"):
        assert all(q.quick_label for q in questions_for(region) if q.red_flag)


def test_vision_concern_only_raises():
    base = red_flags_all_no("skin")
    assert evaluate("skin", base, vision_concern=("urgent", "Đỏ lan rộng")).level == "4"
    assert evaluate("skin", base, vision_concern=("see_doctor", None)).level == "3"
    # Không hạ mức cấp cứu từ triệu chứng.
    assert evaluate("skin", {**base, "breathing": "yes"}, vision_concern=("see_doctor", None)).level == "5"
    # Ảnh không thể tự kích hoạt cấp cứu.
    assert evaluate("skin", base, vision_concern=("emergency", None)).level == "2"


def _gemini_reply(payload: dict):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-goog-api-key"] == "test-key"
        body = json.loads(request.content)
        assert body["contents"][0]["parts"][1]["inline_data"]["mime_type"] == "image/jpeg"
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]})
    return handler


@pytest.fixture
def gemini_enabled(monkeypatch):
    def install(payload: dict):
        transport = httpx.MockTransport(_gemini_reply(payload))
        real = httpx.AsyncClient
        monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
        base = get_settings()
        app.dependency_overrides[get_settings] = lambda: Settings(
            **{**base.model_dump(), "vision_provider": "gemini", "gemini_api_key": "test-key"})
    yield install
    app.dependency_overrides.clear()


def _scan_with_frame(client, headers, region="skin"):
    sid = client.post("/v1/scans", json={"region": region}, headers=headers).json()["id"]
    r = client.post(f"/v1/scans/{sid}/frames", headers=headers,
                    files={"file": ("f.jpg", make_image(), "image/jpeg")})
    assert r.status_code == 200, r.text
    return sid, r.json()["frame"]


def test_gemini_quick_flow_shows_findings_immediately_and_raises_level(client, headers, gemini_enabled):
    gemini_enabled({
        "region_visible": True, "image_quality": "adequate",
        "findings": [{"description": "Mảng đỏ, sưng quanh vết xước", "location": "Cẳng tay"}],
        "possible_conditions": [
            {"name": "Viêm da quanh vết thương", "reason": "Đỏ và sưng quanh tổn thương"},
            {"name": "Ung thư da", "reason": "Nốt sẫm màu"},
        ],
        "limitations": [], "visual_concern": "urgent", "visual_concern_reason": "Vùng đỏ lan rộng quanh tổn thương",
    })
    sid, frame = _scan_with_frame(client, headers)
    assert frame["provider"] == "gemini"
    assert frame["findings"][0]["description"].startswith("Mảng đỏ")
    assert [c["name"] for c in frame["possible_conditions"]] == ["Viêm da quanh vết thương"]  # đã lọc ung thư
    assert frame["visual_concern"] == "urgent"

    client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": red_flags_all_no("skin")})
    result = client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()
    assert result["triage"]["level"] == "4"
    assert any(f["code"] == "vision:concern" for f in result["active_flags"])
    assert result["findings"] and result["possible_conditions"]


def test_gemini_no_concern_with_full_answers_can_be_level_1(client, headers, gemini_enabled):
    gemini_enabled({
        "region_visible": True, "image_quality": "adequate",
        "findings": [{"description": "Vài sẩn đỏ nhỏ", "location": "Má"}],
        "possible_conditions": [{"name": "Mụn trứng cá", "reason": "Sẩn đỏ nhỏ rải rác"}],
        "limitations": [], "visual_concern": "none",
    })
    sid, _ = _scan_with_frame(client, headers, region="face")
    answers = {**red_flags_all_no("face"), "age_group": "adult", "duration": "3to14d", "pain": "mild"}
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": answers})
    result = client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()
    assert result["triage"]["level"] == "1"
    assert result["care_plan"]["skin_care"]  # "Mụn" từ ảnh kích hoạt nội dung chăm sóc mụn


def test_gemini_region_not_visible_ignored(client, headers, gemini_enabled):
    gemini_enabled({"region_visible": False, "image_quality": "adequate", "findings": [],
                    "possible_conditions": [], "limitations": [], "visual_concern": "urgent",
                    "camera_guidance": "Đưa vùng da vào giữa khung"})
    sid, frame = _scan_with_frame(client, headers)
    assert frame["visual_concern"] == "none"
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": red_flags_all_no("skin")})
    assert client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()["triage"]["level"] == "2"


def test_gemini_error_falls_back_safely(client, headers, monkeypatch):
    transport = httpx.MockTransport(lambda req: httpx.Response(500))
    real = httpx.AsyncClient
    monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(
        **{**base.model_dump(), "vision_provider": "gemini", "gemini_api_key": "test-key"})
    try:
        _, frame = _scan_with_frame(client, headers)
        assert frame["findings"] == []
        assert any("Không thể phân tích" in l for l in frame["limitations"])
    finally:
        app.dependency_overrides.clear()


def test_gemini_falls_back_to_next_model_when_overloaded(client, headers, monkeypatch):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        model = request.url.path.split("/models/")[1].split(":")[0]
        calls.append(model)
        if model == "primary-model":
            return httpx.Response(503, json={"error": {"message": "high demand"}})
        payload = {"region_visible": True, "image_quality": "adequate",
                   "findings": [{"description": "Vài sẩn đỏ nhỏ"}], "possible_conditions": [],
                   "limitations": [], "visual_concern": "none"}
        # Model "thinking": phần suy nghĩ phải bị bỏ qua.
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [
            {"text": "đang suy nghĩ…", "thought": True}, {"text": json.dumps(payload)}]}}]})

    transport = httpx.MockTransport(handler)
    real = httpx.AsyncClient
    monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{
        **base.model_dump(), "vision_provider": "gemini", "gemini_api_key": "test-key",
        "gemini_model": "primary-model", "gemini_fallback_models": ["backup-model"]})
    try:
        _, frame = _scan_with_frame(client, headers)
        assert calls == ["primary-model", "backup-model"]
        assert frame["findings"][0]["description"] == "Vài sẩn đỏ nhỏ"
    finally:
        app.dependency_overrides.clear()


def test_all_models_out_of_quota_says_so(client, headers, monkeypatch):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path.split("/")[-1].split(":")[0])
        return httpx.Response(429, json={"error": {"status": "RESOURCE_EXHAUSTED"}})

    transport = httpx.MockTransport(handler)
    real = httpx.AsyncClient
    monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{
        **base.model_dump(), "vision_provider": "gemini", "gemini_api_key": "test-key",
        "gemini_model": "primary-model", "gemini_fallback_models": ["b1", "b2"]})
    try:
        _, frame = _scan_with_frame(client, headers)
        assert calls == ["primary-model", "b1", "b2"]
        assert any("hết lượt" in x for x in frame["limitations"])
        assert frame["no_abnormality_seen"] is False
    finally:
        app.dependency_overrides.clear()


def test_exhausted_model_skipped_until_quota_resets(client, headers, monkeypatch):
    calls = []
    exhausted = {"primary-model"}

    def handler(request: httpx.Request) -> httpx.Response:
        model = request.url.path.split("/")[-1].split(":")[0]
        calls.append(model)
        if model in exhausted:
            return httpx.Response(429, json={"error": {"status": "RESOURCE_EXHAUSTED", "details": [
                {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "3600s"}]}})
        payload = {"region_visible": True, "image_quality": "adequate", "findings": [],
                   "possible_conditions": [], "limitations": [], "visual_concern": "none"}
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(payload)}]}}]})

    transport = httpx.MockTransport(handler)
    real = httpx.AsyncClient
    monkeypatch.setattr(gemini.httpx, "AsyncClient", lambda **kw: real(transport=transport, **kw))
    now = [1_000_000.0]
    monkeypatch.setattr(gemini.time, "time", lambda: now[0])
    base = get_settings()
    app.dependency_overrides[get_settings] = lambda: Settings(**{
        **base.model_dump(), "vision_provider": "gemini", "gemini_api_key": "test-key",
        "gemini_model": "primary-model", "gemini_fallback_models": ["backup-model"]})
    try:
        _scan_with_frame(client, headers)
        assert calls == ["primary-model", "backup-model"]

        # Còn trong thời gian chờ reset: không gọi lại model chính.
        calls.clear()
        now[0] += 1800
        _scan_with_frame(client, headers)
        assert calls == ["backup-model"]

        # Đã qua giờ reset: model chính được dùng lại trước tiên.
        calls.clear()
        exhausted.clear()
        now[0] += 1801
        _scan_with_frame(client, headers)
        assert calls == ["primary-model"]
    finally:
        app.dependency_overrides.clear()
