"""Các vùng mở rộng (thử nghiệm): mỗi vùng phải có sàng lọc nguy hiểm riêng, nội dung có nguồn và giới hạn an toàn."""

import pytest
from test_quick_scan import red_flags_all_no

from app.modules.catalog.regions import REGIONS
from app.modules.medical_rag.retriever import retrieve
from app.modules.safety.engine import evaluate
from app.modules.symptoms.questions import questions_for
from app.providers.vision.gemini import REGION_RULES, _system_prompt

EXTENDED = [r for r, reg in REGIONS.items() if reg.experimental]


def test_extended_regions_listed():
    assert set(EXTENDED) == {"eye", "mouth", "teeth", "scalp", "nails", "limbs", "mole"}


@pytest.mark.parametrize("region", list(REGIONS))
def test_every_region_has_red_flags_with_labels_first(region):
    qs = questions_for(region)
    red = [q for q in qs if q.red_flag]
    assert red and all(q.quick_label for q in red)
    assert qs[: len(red)] == red  # red flag luôn đứng trước


@pytest.mark.parametrize("region", list(REGIONS))
def test_every_region_has_sourced_care_content_for_level_2(region):
    entries = retrieve(region, "2", "", set())
    assert entries and all(e.sources for e in entries)
    # Có nội dung riêng của vùng, không chỉ ăn uống/ngủ nghỉ chung.
    assert any(e.id not in ("nutrition-general", "sleep-general") for e in entries)


@pytest.mark.parametrize("region", EXTENDED)
def test_extended_regions_have_ai_rules(region):
    assert region in REGION_RULES and REGION_RULES[region] in _system_prompt(region, REGIONS[region].label)


def test_mole_rules_forbid_cancer_risk_assessment():
    assert "không đánh giá nguy cơ ung thư" in REGION_RULES["mole"]


@pytest.mark.parametrize("region", ["eye", "mole", "limbs"])
def test_regions_never_level_1(region):
    answers = {**red_flags_all_no(region), "age_group": "adult", "duration": "lt3d", "pain": "none"}
    assert evaluate(region, answers, image_quality="adequate", has_vision=True).level == "2"


def test_teeth_can_be_level_1_when_safe():
    answers = {**red_flags_all_no("teeth"), "age_group": "adult", "duration": "lt3d", "pain": "mild"}
    assert evaluate("teeth", answers, image_quality="adequate", has_vision=True).level == "1"


@pytest.mark.parametrize("region,flag,level", [
    ("eye", "eye_chemical", "5"), ("eye", "eye_vision", "5"), ("eye", "eye_pain", "4"),
    ("teeth", "tooth_knocked", "4"), ("teeth", "dental_swelling", "4"), ("mouth", "swallow", "4"),
    ("scalp", "head_injury", "5"), ("limbs", "limb_circulation", "5"), ("limbs", "calf_swelling", "4"),
    ("limbs", "bleeding", "5"), ("mole", "mole_abcde", "3"), ("mole", "mole_change", "3"),
    ("nails", "nail_streak", "3"), ("mouth", "mouth_ulcer_3w", "3"),
])
def test_region_flags_set_level(region, flag, level):
    assert evaluate(region, {**red_flags_all_no(region), flag: "yes"}).level == level


def test_eye_chemical_result_has_rinse_first_aid_only(client, headers):
    sid = client.post("/v1/scans", json={"region": "eye"}, headers=headers).json()["id"]
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers,
                json={"answers": {**red_flags_all_no("eye"), "eye_chemical": "yes"}})
    r = client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()
    assert r["triage"]["level"] == "5"
    assert any("15–20 phút" in i["text"] for i in r["care_plan"]["first_aid"])
    assert not r["care_plan"]["self_care"] and r["medication_information"] == []
    assert r["follow_up"]["specialty"] == "Cấp cứu"


def test_knocked_tooth_result(client, headers):
    sid = client.post("/v1/scans", json={"region": "teeth"}, headers=headers).json()["id"]
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers,
                json={"answers": {**red_flags_all_no("teeth"), "tooth_knocked": "yes"}})
    r = client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()
    assert r["triage"]["level"] == "4"
    assert any("1 giờ" in i["text"] for i in r["care_plan"]["first_aid"])
    assert r["follow_up"]["specialty"] == "Nha khoa"


def test_mole_result_never_reassures(client, headers):
    sid = client.post("/v1/scans", json={"region": "mole"}, headers=headers).json()["id"]
    client.post(f"/v1/scans/{sid}/symptoms", headers=headers, json={"answers": red_flags_all_no("mole")})
    r = client.post(f"/v1/scans/{sid}/finalize", headers=headers).json()
    assert r["triage"]["level"] == "2"
    assert any("không đối xứng" in w for w in r["watch_for"])
