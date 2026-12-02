import uuid
from datetime import timedelta

from conftest import make_image
from test_safety import SAFE_FACE, SAFE_WOUND

from app.modules.scanner.service import get_store


def _scan(client, headers, region="face"):
    r = client.post("/v1/scans", json={"region": region}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_health_reports_memory_only(client):
    r = client.get("/v1/health").json()
    assert r["status"] == "ok" and r["storage"] == "memory" and r["session_ttl_minutes"] == 30


def test_requires_client_id(client):
    assert client.post("/v1/scans", json={"region": "face"}).status_code == 401
    assert client.post("/v1/scans", json={"region": "face"}, headers={"X-Client-Id": "abc"}).status_code == 401


def test_regions_all_enabled_and_unknown_rejected(client, headers):
    regions = {r["id"]: r for r in client.get("/v1/regions").json()["regions"]}
    assert all(r["enabled"] for r in regions.values())
    assert not regions["face"]["experimental"] and regions["mole"]["experimental"]
    assert client.post("/v1/scans", json={"region": "genital"}, headers=headers).status_code == 422
    assert client.get("/v1/questionnaires/unknown").status_code == 404


def test_removed_storage_endpoints_are_gone(client, headers):
    for method, path in [("get", "/v1/history"), ("post", "/v1/consents"), ("get", "/v1/reminders"),
                         ("delete", "/v1/me/data"), ("get", "/v1/admin/overview")]:
        assert getattr(client, method)(path, headers=headers).status_code in (404, 405), path


def test_full_face_flow(client, headers):
    scan_id = _scan(client, headers)
    r = client.post(f"/v1/scans/{scan_id}/frames", headers=headers,
                    files={"file": ("f.jpg", make_image(), "image/jpeg")})
    assert r.status_code == 200, r.text
    assert r.json()["frame"]["quality"] == "adequate"
    assert r.json()["frame"]["provider"] == "mock"
    assert "image_stored" not in r.json()["frame"]

    r = client.post(f"/v1/scans/{scan_id}/symptoms", headers=headers,
                    json={"answers": {**SAFE_FACE, "acne_like": "yes"}})
    assert r.json()["safety"]["level"] == "2"

    result = client.post(f"/v1/scans/{scan_id}/finalize", headers=headers).json()
    assert result["triage"]["level"] == "2"
    assert result["findings"] == []  # mock không tạo dấu hiệu giả
    assert result["content_reviewed"] is False
    assert result["care_plan"]["skin_care"]
    ids = {s["id"] for s in result["sources"]}
    for cat in result["care_plan"].values():
        for item in cat:
            assert set(item["source_ids"]) <= ids
    # idempotent, đọc lại được trong thời gian phiên còn sống
    assert client.post(f"/v1/scans/{scan_id}/finalize", headers=headers).json()["generated_at"] == result["generated_at"]
    assert client.get(f"/v1/scans/{scan_id}/result", headers=headers).status_code == 200


def test_ai_used_whenever_configured_without_opt_in(monkeypatch):
    from app.core.config import Settings
    from app.providers.vision.factory import get_vision_provider

    assert get_vision_provider(Settings(vision_provider="gemini", gemini_api_key="k")).name == "gemini"
    assert get_vision_provider(Settings(vision_provider="gemini", gemini_api_key="")).name == "mock"
    assert get_vision_provider(Settings(vision_provider="mock", gemini_api_key="k")).name == "mock"


def test_sessions_expire_and_are_never_written_to_disk(client, headers, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    scan_id = _scan(client, headers, "wound")
    client.post(f"/v1/scans/{scan_id}/frames", headers=headers, files={"file": ("f.jpg", make_image(), "image/jpeg")})
    client.post(f"/v1/scans/{scan_id}/symptoms", headers=headers, json={"answers": SAFE_WOUND})
    client.post(f"/v1/scans/{scan_id}/finalize", headers=headers)
    assert list(tmp_path.iterdir()) == []  # không có file database / ảnh nào được tạo

    session = get_store()._data[scan_id]
    session.created_at -= timedelta(minutes=31)
    assert client.get(f"/v1/scans/{scan_id}/result", headers=headers).status_code == 404
    assert len(get_store()) == 0


def test_server_restart_clears_everything(headers):
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        sid = c.post("/v1/scans", json={"region": "face"}, headers=headers).json()["id"]
    with TestClient(app) as c:  # lifespan shutdown đã xóa
        assert c.get(f"/v1/scans/{sid}", headers=headers).status_code == 404


def test_emergency_flow(client, headers):
    scan_id = _scan(client, headers, "wound")
    client.post(f"/v1/scans/{scan_id}/symptoms", headers=headers, json={"answers": {"bleeding": "yes"}})
    result = client.post(f"/v1/scans/{scan_id}/finalize", headers=headers).json()
    assert result["triage"]["level"] == "5"
    assert result["care_plan"]["first_aid"]
    assert result["medication_information"] == []
    assert not result["care_plan"]["nutrition"]
    assert client.get(f"/v1/scans/{scan_id}", headers=headers).json()["status"] == "emergency"


def test_cross_client_access_blocked(client, headers):
    scan_id = _scan(client, headers)
    other = {"X-Client-Id": str(uuid.uuid4())}
    assert client.get(f"/v1/scans/{scan_id}", headers=other).status_code == 404
    assert client.post(f"/v1/scans/{scan_id}/symptoms", headers=other, json={"answers": {}}).status_code == 404
    assert client.delete(f"/v1/scans/{scan_id}", headers=other).status_code == 404
    assert client.get(f"/v1/scans/{scan_id}", headers=headers).status_code == 200


def test_bad_frames_rejected(client, headers):
    scan_id = _scan(client, headers)
    r = client.post(f"/v1/scans/{scan_id}/frames", headers=headers, files={"file": ("f.txt", b"hello", "text/plain")})
    assert r.status_code == 415
    r = client.post(f"/v1/scans/{scan_id}/frames", headers=headers,
                    files={"file": ("f.jpg", b"not-an-image", "image/jpeg")})
    assert r.status_code == 422


def test_blurry_dark_frame_is_unusable(client, headers):
    scan_id = _scan(client, headers)
    r = client.post(f"/v1/scans/{scan_id}/frames", headers=headers,
                    files={"file": ("f.jpg", make_image(sharp=False, brightness=10), "image/jpeg")})
    body = r.json()
    assert body["frame"]["quality"] == "unusable"
    assert body["frame"]["provider"] == "local-quality"
    assert body["frame"]["issues"]


def test_stop_and_delete(client, headers):
    scan_id = _scan(client, headers)
    assert client.post(f"/v1/scans/{scan_id}/stop", headers=headers).json()["status"] == "stopped"
    r = client.post(f"/v1/scans/{scan_id}/frames", headers=headers, files={"file": ("f.jpg", make_image(), "image/jpeg")})
    assert r.status_code == 409
    assert client.delete(f"/v1/scans/{scan_id}", headers=headers).status_code == 204
    assert client.get(f"/v1/scans/{scan_id}", headers=headers).status_code == 404


def test_session_cap_protects_memory(client, headers, monkeypatch):
    monkeypatch.setattr(get_store(), "max_sessions", 2)
    _scan(client, headers)
    _scan(client, headers)
    r = client.post("/v1/scans", json={"region": "face"}, headers=headers)
    assert r.status_code == 503 and r.json()["detail"]["code"] == "server_busy"


def test_safety_check_endpoint(client):
    r = client.post("/v1/safety/check", json={"region": "skin", "answers": {}, "text": "con tôi co giật"})
    assert r.json()["emergency"] is True
