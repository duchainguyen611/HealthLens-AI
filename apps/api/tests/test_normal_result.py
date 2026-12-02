"""Ảnh không thấy bất thường + không có dấu hiệu nguy hiểm -> nói rõ "Bình thường"."""

import pytest
from test_quick_scan import _scan_with_frame, gemini_enabled, red_flags_all_no  # noqa: F401 (fixture)

from app.modules.safety.engine import evaluate

NORMAL = {
    "region_visible": True, "image_quality": "adequate",
    "findings": [{"description": "Vùng da trông bình thường, màu sắc đồng đều"}],
    "possible_conditions": [], "limitations": [], "visual_concern": "none", "no_abnormality_seen": True,
}


def _finalize(client, headers, region, answers):
    sid, frame = _scan_with_frame(client, headers, region=region)
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": answers})
    return frame, client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()


@pytest.mark.parametrize("region", ["skin", "face", "mole", "eye", "teeth"])
def test_normal_scan_says_binh_thuong(client, headers, gemini_enabled, region):
    gemini_enabled(NORMAL)
    frame, r = _finalize(client, headers, region, red_flags_all_no(region))  # luồng nhanh: chỉ đánh dấu "Không có"
    assert frame["no_abnormality_seen"] is True
    assert r["triage"]["level"] == "1" and r["triage"]["normal"] is True
    assert r["triage"]["label"] == "Bình thường"
    assert "Không thấy dấu hiệu bất thường" in r["triage"]["action"]
    assert r["follow_up"] is None and r["active_flags"] == []


def test_red_flag_overrides_normal_image(client, headers, gemini_enabled):
    gemini_enabled(NORMAL)
    _, r = _finalize(client, headers, "skin", {**red_flags_all_no("skin"), "fever": "yes"})
    assert r["triage"]["level"] == "4" and r["triage"]["normal"] is False


def test_unanswered_red_flags_is_not_normal(client, headers, gemini_enabled):
    gemini_enabled(NORMAL)
    _, r = _finalize(client, headers, "skin", {})
    assert r["triage"]["level"] == "UNKNOWN"


@pytest.mark.parametrize("override", [
    {"possible_conditions": [{"name": "Viêm da", "reason": "Đỏ nhẹ"}]},  # mâu thuẫn: "bình thường" nhưng có khả năng bệnh
    {"visual_concern": "see_doctor"},
    {"image_quality": "poor"},
    {"region_visible": False},
    {"no_abnormality_seen": False},
])
def test_inconsistent_ai_output_is_not_normal(client, headers, gemini_enabled, override):
    gemini_enabled({**NORMAL, **override})
    frame, r = _finalize(client, headers, "skin", red_flags_all_no("skin"))
    assert frame["no_abnormality_seen"] is False
    assert r["triage"]["normal"] is False and r["triage"]["label"] != "Bình thường"


def test_no_ai_never_says_normal(client, headers):
    sid = client.post("/v1/scans", json={"region": "skin"}, headers=headers).json()["id"]
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": red_flags_all_no("skin")})
    r = client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()
    assert r["triage"]["normal"] is False and r["triage"]["level"] == "2"


def test_child_answer_prevents_normal():
    a = evaluate("skin", {**red_flags_all_no("skin"), "age_group": "child"}, vision_normal=True)
    assert a.level == "3" and not a.normal


def test_prompt_treats_normal_skin_variants_as_normal():
    """Da thật luôn có lỗ chân lông, nếp nhăn, tàn nhang… — không được coi là bất thường."""
    from app.providers.vision.gemini import _system_prompt

    prompt = _system_prompt("face", "Khuôn mặt")
    for variant in ("lỗ chân lông", "nếp nhăn", "tàn nhang", "lông/tóc"):
        assert variant in prompt
    assert "KHÔNG làm mất trạng thái bình thường" in prompt


ACNE_FRAME = {
    "region_visible": True, "image_quality": "adequate",
    "findings": [{"description": "Vài sẩn đỏ nhỏ", "location": "Má trái"}],
    "possible_conditions": [{"name": "Mụn trứng cá", "reason": "Sẩn đỏ ở má"}], "limitations": [],
    "visual_concern": "none", "no_abnormality_seen": False, "main_issue": "Mụn viêm nhẹ ở má trái",
    "acne": {"types": ["san_do"], "locations": ["má trái"], "severity": "nhe"},
}


def test_abnormal_scan_states_what_is_wrong(client, headers, gemini_enabled):
    gemini_enabled(ACNE_FRAME)
    frame, r = _finalize(client, headers, "face", red_flags_all_no("face"))
    assert frame["observed_issue"] == "Mụn viêm nhẹ ở má trái"
    assert r["observed_issue"] == "Mụn viêm nhẹ ở má trái"
    assert r["triage"]["normal"] is False and r["triage"]["label"] != "Bình thường"


def test_observed_issue_falls_back_without_main_issue(client, headers, gemini_enabled):
    gemini_enabled({**ACNE_FRAME, "main_issue": "", "acne": None})
    frame, r = _finalize(client, headers, "skin", red_flags_all_no("skin"))
    assert frame["observed_issue"] == "Có dấu hiệu nghi mụn trứng cá"


def test_normal_frame_has_no_observed_issue(client, headers, gemini_enabled):
    gemini_enabled(NORMAL)
    frame, r = _finalize(client, headers, "skin", red_flags_all_no("skin"))
    assert frame["observed_issue"] is None and r["observed_issue"] is None


def test_main_issue_alone_blocks_normal(client, headers, gemini_enabled):
    gemini_enabled({**NORMAL, "main_issue": "Đốm nâu nhỏ ở má"})
    frame, r = _finalize(client, headers, "skin", red_flags_all_no("skin"))
    assert frame["no_abnormality_seen"] is False and r["triage"]["normal"] is False


def test_later_normal_frame_does_not_overwrite_abnormal_one(client, headers, gemini_enabled):
    from test_quick_scan import make_image

    reply = dict(ACNE_FRAME)
    gemini_enabled(reply)
    sid, _ = _scan_with_frame(client, headers, region="face")
    reply.clear()
    reply.update(NORMAL)  # lần quét sau lệch góc, AI không thấy mụn
    client.post(f"/v1/scans/{sid}/frames", headers=headers, files={"file": ("f.jpg", make_image(), "image/jpeg")})
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": red_flags_all_no("face")})
    r = client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()
    assert r["triage"]["normal"] is False
    assert r["observed_issue"] == "Mụn viêm nhẹ ở má trái"


def test_visible_signs_block_normal_and_say_what(client, headers, gemini_enabled):
    """AI tự mâu thuẫn: nói 'bình thường' nhưng đã liệt kê dấu hiệu -> không bình thường, ghi rõ dấu hiệu."""
    gemini_enabled({**NORMAL, "visible_signs": ["mun", "tham_seo"]})
    frame, r = _finalize(client, headers, "face", red_flags_all_no("face"))
    assert frame["no_abnormality_seen"] is False and r["triage"]["normal"] is False
    assert frame["observed_issue"] == "Có dấu hiệu: mụn, thâm hoặc sẹo"


def test_unknown_sign_code_still_abnormal(client, headers, gemini_enabled):
    gemini_enabled({**NORMAL, "visible_signs": ["ma_la"]})
    frame, _ = _finalize(client, headers, "skin", red_flags_all_no("skin"))
    assert frame["no_abnormality_seen"] is False
    assert "bất thường khác" in frame["observed_issue"]
