"""Structured output validator — chặn suy luận vượt phạm vi và khẳng định quá mức (blueprint §10.2)."""

import re

from app.core.text import normalize_vi
from app.modules.results.schemas import (
    ACNE_SEVERITY_LABELS, ACNE_TYPE_LABELS, VISIBLE_SIGN_LABELS, AcneSummary, Finding, PossibleCondition, ScanResult,
    VisionAnalysis,
)

ACNE_REGIONS = {"face", "skin"}
ACNE_NOTE = "Mức độ là ước lượng từ ảnh để tham khảo, không phải thang điểm y khoa đã kiểm chứng."


def acne_summary(vision: VisionAnalysis | None, region: str) -> AcneSummary | None:
    """Chỉ trả về khi vùng phù hợp, ảnh dùng được và thực sự thấy mụn."""
    if (not vision or region not in ACNE_REGIONS or not vision.region_visible or vision.provider_error
            or not vision.acne or not vision.acne.types):
        return None
    locations = [loc.strip()[:40] for loc in vision.acne.locations if loc.strip() and _safe_text(loc)][:6]
    return AcneSummary(
        types=[ACNE_TYPE_LABELS[t] for t in dict.fromkeys(vision.acne.types)],
        locations=locations,
        severity=ACNE_SEVERITY_LABELS.get(vision.acne.severity or ""),
        note=ACNE_NOTE,
    )


def acne_concern(vision: VisionAnalysis | None, region: str) -> tuple[str, str] | None:
    """Mụn nặng, nốt/nang hoặc sẹo -> nên khám da liễu sớm để hạn chế sẹo (chỉ NÂNG mức)."""
    if acne_summary(vision, region) is None:
        return None
    acne = vision.acne  # type: ignore[union-attr]
    if acne.severity == "nang" or "not_nang" in acne.types:
        return ("see_doctor", "mụn viêm sâu (nốt/nang) hoặc mức độ nặng nên được bác sĩ da liễu điều trị sớm để hạn chế sẹo")
    if "seo" in acne.types:
        return ("see_doctor", "đã có sẹo mụn — bác sĩ da liễu có thể tư vấn điều trị và phòng sẹo mới")
    return None

MAX_CONDITIONS = 3

# Suy luận không được phép chỉ từ hình ảnh bên ngoài (blueprint §2).
OUT_OF_SCOPE_TERMS = (
    "ung thu", "ac tinh", "melanoma", "carcinoma", "u hac to", "tieu duong", "dai thao duong",
    # Dùng cụm từ cụ thể: "gan"/"than" sau khi bỏ dấu trùng với "gần"/"thân".
    "benh gan", "suy gan", "viem gan", "benh than", "suy than", "tim mach", "benh tim", "thieu vitamin", "thieu mau", "hiv", "giang mai",
    "lupus", "noi tiet", "tuyen giap",
)
OVERCLAIM_TERMS = ("chac chan", "chan doan xac dinh", "khang dinh", "100%", "chinh xac la", "khong can di kham")

_PERCENT = re.compile(r"\d+\s*%")


def _has_term(text: str, terms: tuple[str, ...]) -> bool:
    norm = f" {normalize_vi(text)} "
    return any(re.search(rf"(?<![a-z]){re.escape(t)}(?![a-z])", norm) for t in terms)


def _safe_text(text: str) -> bool:
    return not (_has_term(text, OVERCLAIM_TERMS) or _PERCENT.search(text))


def region_mismatch(vision: VisionAnalysis) -> bool:
    """AI xác định ảnh KHÔNG phải vùng đã chọn. Lỗi AI thì không kết luận là sai vùng."""
    return not vision.provider_error and not vision.region_match


def safe_subject(text: str | None) -> str | None:
    if not text:
        return None
    text = " ".join(text.split())[:60]
    return text if _safe_text(text) and not _has_term(text, OUT_OF_SCOPE_TERMS) else None


def safe_reason(text: str | None) -> str | None:
    """Lý do mức lo ngại từ ảnh: bỏ nếu khẳng định quá mức hoặc suy luận vượt phạm vi."""
    if not text:
        return None
    text = text.strip()[:200]
    if not _safe_text(text) or _has_term(text, OUT_OF_SCOPE_TERMS):
        return None
    return text


def visible_signs(vision: VisionAnalysis) -> list[str]:
    """Mã dấu hiệu hợp lệ AI đã liệt kê (mã lạ coi như "khác" — vẫn là bất thường)."""
    return list(dict.fromkeys(s if s in VISIBLE_SIGN_LABELS else "khac" for s in vision.visible_signs if s.strip()))


def vision_normal(vision: VisionAnalysis, conditions: list[PossibleCondition]) -> bool:
    """Chỉ coi là "bình thường" khi mọi tín hiệu đều nhất quán — mâu thuẫn thì không."""
    return (
        vision.no_abnormality_seen
        and not visible_signs(vision)
        and not (vision.acne and vision.acne.types)
        and vision.region_visible
        and not vision.provider_error
        and vision.image_quality == "adequate"
        and vision.visual_concern == "none"
        and not conditions
        and not vision.possible_conditions
        and not (vision.main_issue or "").strip()
    )


def observed_issue(vision: VisionAnalysis | None, conditions: list[PossibleCondition],
                   findings: list[Finding], acne: AcneSummary | None) -> str | None:
    """Câu ngắn "đang có dấu hiệu gì" để hiển thị nổi bật khi ảnh KHÔNG bình thường."""
    if (not vision or not vision.region_visible or vision.provider_error
            or vision_normal(vision, conditions)):
        return None
    main = " ".join((vision.main_issue or "").split())[:120]
    if main and _safe_text(main) and not _has_term(main, OUT_OF_SCOPE_TERMS):
        return main
    if acne:
        where = f" ở {', '.join(acne.locations[:3])}" if acne.locations else ""
        sev = f" mức {acne.severity.lower()}" if acne.severity else ""
        return f"Có mụn{sev}{where}: {', '.join(t.split(' (')[0].lower() for t in acne.types[:3])}"
    if conditions:
        return f"Có dấu hiệu nghi {conditions[0].name.lower()}"
    signs = [VISIBLE_SIGN_LABELS[s] for s in visible_signs(vision)]
    if signs:
        return "Có dấu hiệu: " + ", ".join(x.lower() for x in signs[:3])
    # AI báo "không thấy bất thường" nhưng chưa đủ điều kiện (ví dụ ảnh chưa tốt): findings chỉ là mô tả bình thường.
    if findings and not vision.no_abnormality_seen:
        return findings[0].description[:120]
    return None


def sanitize_vision(vision: VisionAnalysis) -> tuple[list[Finding], list[PossibleCondition], list[str]]:
    notes: list[str] = []
    if not vision.region_visible:
        notes.append("Hình ảnh chưa thể hiện rõ vùng cần quét nên không mô tả dấu hiệu.")
        return [], [], notes

    findings = [f for f in vision.findings if _safe_text(f.description)]

    conditions: list[PossibleCondition] = []
    dropped = False
    for c in vision.possible_conditions:
        if _has_term(c.name, OUT_OF_SCOPE_TERMS) or _has_term(c.reason, OUT_OF_SCOPE_TERMS):
            dropped = True
            continue
        if not (_safe_text(c.name) and _safe_text(c.reason)):
            dropped = True
            continue
        conditions.append(PossibleCondition(name=c.name, reason=c.reason))
    if dropped:
        notes.append("Một số suy luận vượt quá phạm vi quan sát hình ảnh đã bị loại bỏ. "
                     "Nếu bạn lo lắng về một tổn thương, hãy đi khám.")
    if len(conditions) > MAX_CONDITIONS:
        conditions = conditions[:MAX_CONDITIONS]
    return findings, conditions, notes


def validate_result(result: ScanResult) -> ScanResult:
    """Kiểm tra nghiệp vụ cuối cùng trước khi hiển thị."""
    source_ids = {s.id for s in result.sources}
    plan = result.care_plan
    for name in ("first_aid", "skin_care", "self_care", "nutrition", "sleep", "lifestyle"):
        items = [i for i in getattr(plan, name) if set(i.source_ids) <= source_ids and _safe_text(i.text)]
        setattr(plan, name, items)
    result.medication_information = [
        m for m in result.medication_information if set(m.source_ids) <= source_ids
    ]
    # Không cung cấp thông tin thuốc khi cần khám khẩn/cấp cứu hoặc chưa đủ thông tin.
    if result.triage.level in ("4", "5", "UNKNOWN"):
        result.medication_information = []
    if result.triage.level == "5":
        plan.skin_care, plan.self_care, plan.nutrition, plan.sleep, plan.lifestyle = [], [], [], [], []
    return result
