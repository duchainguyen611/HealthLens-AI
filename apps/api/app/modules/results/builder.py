from app.modules.scanner.service import ScanSession, utcnow
from app.modules.catalog.regions import REGIONS
from app.modules.medical_rag.retriever import load_kb, retrieve
from app.modules.results import validator
from app.modules.results.schemas import (
    CareItem, CarePlan, FollowUp, MedicationInfo, RedFlag, ScanResult, Source, Triage, VisionAnalysis,
)
from app.modules.safety.engine import SafetyAssessment, evaluate
from app.modules.symptoms.questions import RULES_VERSION, questions_for

TRIAGE_DISPLAY: dict[str, tuple[str, str]] = {
    "1": ("Ít đáng lo ngại", "Chăm sóc và tự theo dõi. Đi khám nếu xuất hiện dấu hiệu cảnh báo."),
    "2": ("Cần theo dõi", "Theo dõi theo hướng dẫn; đi khám nếu kéo dài hoặc xấu đi."),
    "3": ("Cần đi khám", "Đặt lịch khám với chuyên khoa phù hợp."),
    "4": ("Cần khám khẩn", "Đến cơ sở y tế trong hôm nay hoặc sớm nhất có thể."),
    "5": ("Cấp cứu", "Tìm trợ giúp ngay. Tại Việt Nam gọi 115."),
    "UNKNOWN": ("Không đủ thông tin", "Chưa thể kết luận an toàn. Bổ sung thông tin hoặc đi khám."),
}

FOLLOW_UP_TIME = {
    "2": "Nếu không cải thiện sau khoảng 1–2 tuần hoặc xấu đi",
    "3": "Trong vài ngày tới",
    "4": "Trong hôm nay",
    "5": "Ngay lập tức — gọi 115",
    "UNKNOWN": "Sớm nếu bạn không chắc chắn về các dấu hiệu nguy hiểm",
}

BASE_LIMITATIONS = [
    "Kết quả chỉ mang tính tham khảo, không phải chẩn đoán và không thay thế bác sĩ.",
    "Hình ảnh từ camera không đủ để xác nhận chẩn đoán hoặc đánh giá sức khỏe toàn thân.",
]
DRAFT_LIMITATION = ("Nội dung chăm sóc là bản nháp tổng hợp từ nguồn công khai, CHƯA được chuyên gia y tế "
                    "kiểm duyệt và có thể chưa phù hợp hoàn toàn với hướng dẫn tại Việt Nam.")


def _context_text(session: ScanSession, findings, conditions, acne=None) -> str:
    parts = [f.description for f in findings] + [c.name for c in conditions]
    if acne:
        parts += ["mun", *acne.types]
    answers = session.answers or {}
    for q in questions_for(session.region):
        tags = q.tags_if.get(answers.get(q.id, ""), ())
        parts.extend(tags)
    if isinstance(answers.get("notes"), str):
        parts.append(answers["notes"])
    return " ".join(parts)


def _usable_vision(session: ScanSession) -> VisionAnalysis | None:
    v = session.vision
    if not v or v.get("provider_error") or v.get("model_version") == "mock-0":
        return None
    analysis = VisionAnalysis.model_validate(v)
    return analysis if analysis.region_visible else None


def assess(session: ScanSession) -> SafetyAssessment:
    vision = _usable_vision(session)
    concern = None
    if vision and vision.visual_concern != "none":
        concern = (vision.visual_concern, validator.safe_reason(vision.visual_concern_reason))
    acne = validator.acne_concern(vision, session.region)
    if acne and concern is None:
        concern = acne
    normal = False
    if vision:
        _, conditions, _ = validator.sanitize_vision(vision)
        normal = validator.vision_normal(vision, conditions)
    return evaluate(
        session.region, session.answers,
        image_quality=session.image_quality,
        has_vision=vision is not None,
        vision_concern=concern,
        vision_normal=normal,
    )


def build_result(session: ScanSession) -> ScanResult:
    region = REGIONS[session.region]
    vision = VisionAnalysis.model_validate(session.vision) if session.vision else None
    limitations = list(BASE_LIMITATIONS)
    if region.experimental:
        limitations.append(f"Vùng “{region.label}” đang ở chế độ thử nghiệm: quy tắc an toàn và nội dung chưa được "
                           f"đánh giá riêng cho vùng này. Hãy ưu tiên ý kiến của bác sĩ {region.specialty.lower()}.")

    findings, conditions = [], []
    if vision:
        findings, conditions, notes = validator.sanitize_vision(vision)
        limitations.extend(vision.limitations + notes)
    else:
        limitations.append("Không có khung hình được phân tích; kết quả chỉ dựa trên câu trả lời của bạn.")

    safety = assess(session)
    level = safety.level
    flag_codes = {f.code for f in safety.flags}

    kb = load_kb()
    acne = validator.acne_summary(vision, session.region) if vision else None
    entries = retrieve(session.region, level, _context_text(session, findings, conditions, acne), flag_codes)

    plan = CarePlan()
    meds: list[MedicationInfo] = []
    watch: list[str] = []
    used_sources: dict[str, Source] = {}
    for e in entries:
        for category, items in e.care.items():
            bucket = getattr(plan, category, None)
            if bucket is None:
                continue
            bucket.extend(CareItem(text=t, source_ids=list(e.sources)) for t in items)
        meds.extend(MedicationInfo(text=m["text"], caution=m["caution"], source_ids=list(e.sources))
                    for m in e.medication_information)
        watch.extend(w for w in e.watch_for if w not in watch)
        for sid in e.sources:
            # Trạng thái kiểm duyệt ghi trực tiếp trong knowledge.json (chuyên gia sửa qua code review).
            used_sources[sid] = Source.model_validate(kb.sources[sid])
    all_reviewed = bool(used_sources) and all(s.review_status == "clinically_reviewed" for s in used_sources.values())
    if not entries:
        limitations.append("Không tìm thấy nội dung hướng dẫn có nguồn phù hợp nên không đưa lời khuyên cụ thể.")
    elif not all_reviewed:
        limitations.append(DRAFT_LIMITATION)
    if safety.missing:
        limitations.append("Một số câu hỏi thiết yếu chưa được trả lời nên mức độ không thể được đánh giá đầy đủ.")
    answers = session.answers or {}
    if not answers.get("age_group"):
        limitations.append("Chưa biết nhóm tuổi: nội dung dành cho người trưởng thành; trẻ em nên được bác sĩ đánh giá.")
    if not answers.get("duration") or not answers.get("pain"):
        limitations.append("Trả lời thêm thời gian xuất hiện và mức độ đau giúp đánh giá chính xác hơn.")

    label, action = TRIAGE_DISPLAY[level]
    if safety.normal:
        label = "Bình thường"
        action = (f"Không thấy dấu hiệu bất thường ở vùng {region.label.lower()} đã quét. "
                  "Tiếp tục giữ thói quen chăm sóc hằng ngày.")
    follow_up = None
    if level != "1":
        follow_up = FollowUp(
            timeframe=FOLLOW_UP_TIME[level],
            specialty="Cấp cứu" if level == "5" else region.specialty,
            note=safety.reason if level in ("3", "4", "5") else None,
        )

    result = ScanResult(
        scan_id=session.id,
        body_region=session.region,
        region_label=region.label,
        image_quality=session.image_quality,  # type: ignore[arg-type]
        findings=findings,
        possible_conditions=conditions,
        acne=acne,
        observed_issue=None if safety.normal else validator.observed_issue(vision, conditions, findings, acne),
        triage=Triage(level=level, label=label, action=action, reason=safety.reason, rules_version=RULES_VERSION,
                      normal=safety.normal),
        active_flags=[RedFlag(**f.to_dict()) for f in safety.flags],
        missing_information=safety.missing,
        care_plan=plan,
        medication_information=meds,
        watch_for=watch,
        follow_up=follow_up,
        sources=list(used_sources.values()),
        limitations=limitations,
        content_reviewed=all_reviewed,
        generated_at=utcnow(),
        versions={
            "rules": RULES_VERSION,
            "knowledge": kb.version,
            "vision_model": vision.model_version if vision else "none",
        },
    )
    return validator.validate_result(result)
