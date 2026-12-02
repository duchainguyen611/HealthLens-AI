"""Quét mụn trên mặt: phân loại, vị trí, mức độ ước lượng, chăm sóc theo loại và khuyên khám khi nặng."""

import pytest
from test_quick_scan import _scan_with_frame, gemini_enabled, red_flags_all_no  # noqa: F401 (fixture)


def acne_reply(types, severity="nhe", locations=("trán", "má trái"), concern="none", normal=False):
    return {
        "region_visible": True, "image_quality": "adequate",
        "findings": [{"description": "Nhiều nốt mụn nhỏ", "location": "Trán, má"}],
        "possible_conditions": [{"name": "Mụn trứng cá", "reason": "Nhân mụn và sẩn đỏ rải rác"}],
        "limitations": [], "visual_concern": concern, "no_abnormality_seen": normal,
        "acne": {"types": list(types), "locations": list(locations), "severity": severity},
    }


def _run(client, headers, region="face", answers=None):
    sid, frame = _scan_with_frame(client, headers, region=region)
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": answers or red_flags_all_no(region)})
    return frame, client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()


def test_mild_acne_shown_immediately_and_in_result(client, headers, gemini_enabled):
    gemini_enabled(acne_reply(["nhan_mun", "san_do"]))
    frame, r = _run(client, headers)
    assert frame["acne"]["types"] == ["Nhân mụn (đầu đen/đầu trắng)", "Sẩn đỏ (mụn viêm nhỏ)"]
    assert frame["acne"]["locations"] == ["trán", "má trái"] and frame["acne"]["severity"] == "Nhẹ"
    assert "không phải thang điểm" in frame["acne"]["note"]
    assert r["acne"]["severity"] == "Nhẹ"
    assert r["triage"]["level"] == "2"  # quét nhanh, mụn nhẹ -> theo dõi, không bắt đi khám
    texts = " ".join(i["text"] for i in r["care_plan"]["skin_care"])
    assert "nặn" in texts  # có hướng dẫn chăm sóc mụn
    assert r["medication_information"]  # thông tin sản phẩm không kê đơn cho mụn nhẹ


@pytest.mark.parametrize("types,severity", [(["not_nang", "san_do"], "vua"), (["mun_mu"], "nang"), (["seo", "tham"], "nhe")])
def test_severe_nodular_or_scarring_acne_recommends_dermatologist(client, headers, gemini_enabled, types, severity):
    gemini_enabled(acne_reply(types, severity))
    _, r = _run(client, headers)
    assert r["triage"]["level"] == "3"
    assert r["follow_up"]["specialty"] == "Da liễu"
    assert any(f["code"] == "vision:concern" for f in r["active_flags"])


def test_acne_marks_get_sun_protection_advice(client, headers, gemini_enabled):
    gemini_enabled(acne_reply(["tham"], "nhe"))
    _, r = _run(client, headers)
    assert any("chống nắng" in i["text"].lower() for i in r["care_plan"]["skin_care"])


def test_acne_never_reported_as_normal(client, headers, gemini_enabled):
    gemini_enabled(acne_reply(["nhan_mun"], "nhe", normal=True))  # AI tự mâu thuẫn
    frame, r = _run(client, headers)
    assert frame["no_abnormality_seen"] is False and r["triage"]["normal"] is False


def test_acne_ignored_outside_face_and_skin(client, headers, gemini_enabled):
    gemini_enabled(acne_reply(["mun_mu"], "nang"))
    frame, _ = _run(client, headers, region="wound")
    assert frame["acne"] is None


def test_no_acne_field_when_none_seen(client, headers, gemini_enabled):
    gemini_enabled({**acne_reply([], None), "acne": {"types": []}})
    frame, r = _run(client, headers)
    assert frame["acne"] is None and r["acne"] is None
