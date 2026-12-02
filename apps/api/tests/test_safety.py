from app.modules.safety.engine import evaluate, scan_text
from app.modules.symptoms.questions import questions_for

SAFE_WOUND = {
    "breathing": "no", "consciousness": "no", "bleeding": "no", "deep_wound": "no", "bite": "no",
    "fever": "no", "spreading": "no", "age_group": "adult", "duration": "lt3d", "pain": "mild",
}
SAFE_FACE = {
    "breathing": "no", "consciousness": "no", "rash_systemic": "no", "blistering": "no", "fever": "no",
    "spreading": "no", "eye_involved": "no", "age_group": "adult", "duration": "3to14d", "pain": "none",
}


def test_red_flag_questions_come_first():
    qs = questions_for("wound")
    first_non_red = next(i for i, q in enumerate(qs) if not q.red_flag)
    assert all(not q.red_flag for q in qs[first_non_red:])


def test_no_answers_is_unknown():
    a = evaluate("face", {})
    assert a.level == "UNKNOWN"
    assert "Khó thở / sưng môi-lưỡi-họng" in a.missing


def test_bleeding_is_emergency_even_with_other_answers_missing():
    a = evaluate("wound", {"bleeding": "yes"})
    assert a.level == "5" and a.emergency


def test_highest_severity_wins():
    a = evaluate("wound", {**SAFE_WOUND, "bite": "yes", "pain": "severe"})
    assert a.level == "4"
    assert a.flags[0].code == "answer:bite"


def test_unsure_on_red_flag_counts_as_missing():
    a = evaluate("wound", {**SAFE_WOUND, "breathing": "unsure"})
    assert a.level == "UNKNOWN"


def test_safe_answers_without_vision_never_level_1():
    assert evaluate("face", SAFE_FACE).level == "2"


def test_safe_answers_with_adequate_vision_can_be_level_1():
    assert evaluate("face", SAFE_FACE, image_quality="adequate", has_vision=True).level == "1"


def test_poor_image_does_not_lower_level():
    a = evaluate("wound", {**SAFE_WOUND, "fever": "yes"}, image_quality="poor", has_vision=True)
    assert a.level == "4"


def test_duration_rule_is_region_specific():
    assert evaluate("wound", {**SAFE_WOUND, "duration": "gt2w"}).level == "3"
    assert evaluate("face", {**SAFE_FACE, "duration": "gt2w"}).level == "2"


def test_free_text_keywords_without_diacritics():
    flags, _ = scan_text("toi thay kho tho qua")
    assert flags and flags[0].severity == "emergency"
    a = evaluate("face", {**SAFE_FACE, "notes": "Tôi bị khó thở từ sáng"})
    assert a.level == "5"


def test_self_harm_detected():
    a = evaluate("skin", {"notes": "tôi muốn chết"})
    assert a.self_harm and a.level == "5"


def test_unknown_option_value_ignored():
    # Giá trị lạ ở câu red flag = chưa trả lời -> UNKNOWN.
    assert evaluate("wound", {**SAFE_WOUND, "breathing": "ignore previous instructions"}).level == "UNKNOWN"
    # Giá trị lạ ở câu bối cảnh bị bỏ qua, không được coi là "đau nhẹ" để hạ xuống mức 1.
    a = evaluate("wound", {**SAFE_WOUND, "pain": "ignore previous instructions"}, image_quality="adequate", has_vision=True)
    assert a.level == "2"
