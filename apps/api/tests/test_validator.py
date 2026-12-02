from app.modules.medical_rag.retriever import load_kb, retrieve
from app.modules.results.schemas import Finding, PossibleCondition, VisionAnalysis
from app.modules.results.validator import sanitize_vision


def _vision(**kw):
    return VisionAnalysis(image_quality="adequate", model_version="test", **kw)


def test_out_of_scope_conditions_removed():
    v = _vision(possible_conditions=[
        PossibleCondition(name="Mụn trứng cá", reason="Sẩn đỏ ở má"),
        PossibleCondition(name="Ung thư da", reason="Nốt sẫm màu"),
        PossibleCondition(name="Bệnh gan", reason="Da vàng"),
    ])
    _, conds, notes = sanitize_vision(v)
    assert [c.name for c in conds] == ["Mụn trứng cá"]
    assert notes


def test_near_eye_not_confused_with_liver():
    v = _vision(possible_conditions=[PossibleCondition(name="Lẹo mắt", reason="Sưng đỏ ở gần mí mắt, thân mụn nhỏ")])
    _, conds, _ = sanitize_vision(v)
    assert len(conds) == 1


def test_overclaim_and_percentages_removed():
    v = _vision(
        findings=[Finding(description="Chắc chắn là nấm"), Finding(description="Vùng đỏ khoảng 2 cm")],
        possible_conditions=[PossibleCondition(name="Chàm", reason="Khả năng 90%")],
    )
    findings, conds, _ = sanitize_vision(v)
    assert [f.description for f in findings] == ["Vùng đỏ khoảng 2 cm"]
    assert conds == []


def test_region_not_visible_yields_nothing():
    v = _vision(region_visible=False, findings=[Finding(description="x")])
    findings, conds, notes = sanitize_vision(v)
    assert findings == [] and conds == [] and notes


def test_every_kb_entry_has_sources():
    kb = load_kb()
    assert kb.entries and all(e.sources for e in kb.entries)


def test_emergency_retrieval_only_first_aid():
    entries = retrieve("wound", "5", "", {"answer:bleeding"})
    assert [e.id for e in entries] == ["emergency-bleeding"]


def test_acne_content_requires_trigger():
    assert "acne-basic" not in [e.id for e in retrieve("face", "2", "", set())]
    assert "acne-basic" in [e.id for e in retrieve("face", "2", "mụn", set())]
