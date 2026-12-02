from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TriageLevel = Literal["1", "2", "3", "4", "5", "UNKNOWN"]
ImageQuality = Literal["adequate", "poor", "unusable"]


class Finding(BaseModel):
    description: str = Field(max_length=300)
    location: str | None = Field(default=None, max_length=100)


class PossibleCondition(BaseModel):
    name: str = Field(max_length=100)
    status: Literal["possible"] = "possible"
    reason: str = Field(max_length=300)


AcneType = Literal["nhan_mun", "san_do", "mun_mu", "not_nang", "tham", "seo"]
ACNE_TYPE_LABELS: dict[str, str] = {
    "nhan_mun": "Nhân mụn (đầu đen/đầu trắng)",
    "san_do": "Sẩn đỏ (mụn viêm nhỏ)",
    "mun_mu": "Mụn mủ",
    "not_nang": "Mụn nốt/nang (sâu, to, đau)",
    "tham": "Thâm sau mụn",
    "seo": "Sẹo mụn",
}
ACNE_SEVERITY_LABELS = {"nhe": "Nhẹ", "vua": "Vừa", "nang": "Nặng"}

# Danh mục dấu hiệu nhìn thấy — AI phải liệt kê TRƯỚC khi kết luận "bình thường".
VISIBLE_SIGN_LABELS: dict[str, str] = {
    "mun": "Mụn",
    "nhan_mun": "Nhân mụn (đầu đen/trắng)",
    "tham_seo": "Thâm hoặc sẹo",
    "do_viem": "Vùng đỏ / viêm",
    "san_ban": "Sẩn, mẩn hoặc phát ban",
    "sung": "Sưng",
    "vay_kho": "Bong vảy, khô sần hoặc nứt nẻ",
    "vet_thuong": "Vết thương, trầy xước hoặc loét",
    "chay_dich": "Chảy dịch hoặc mủ",
    "dom_sac_to": "Đốm nâu, nám hoặc tăng sắc tố",
    "mang_trang": "Mảng trắng hoặc mất sắc tố",
    "bam_tim": "Bầm tím",
    "not_ruoi_bat_thuong": "Nốt ruồi / đốm sắc tố bất thường",
    "khac": "Dấu hiệu bất thường khác",
}


class AcneAssessment(BaseModel):
    """Mô tả mụn nhìn thấy. Mức độ là ước lượng tham khảo, KHÔNG phải thang điểm đã kiểm chứng."""

    types: list[AcneType] = Field(default_factory=list, max_length=6)
    locations: list[str] = Field(default_factory=list, max_length=8)
    severity: Literal["nhe", "vua", "nang"] | None = None


class VisionAnalysis(BaseModel):
    """Đầu ra chuẩn của mọi VisionProvider (đã qua kiểm tra schema)."""

    image_quality: ImageQuality
    # Ảnh có đúng vùng người dùng đã chọn không (ví dụ chọn "Khuôn mặt" nhưng quét bàn tay -> false).
    region_match: bool = True
    detected_subject: str | None = Field(default=None, max_length=80)
    region_visible: bool = True
    findings: list[Finding] = Field(default_factory=list, max_length=8)
    possible_conditions: list[PossibleCondition] = Field(default_factory=list, max_length=5)
    limitations: list[str] = Field(default_factory=list)
    camera_guidance: str | None = None
    # Mức lo ngại nhìn thấy từ ảnh. Chỉ dùng để NÂNG mức triage, không bao giờ hạ.
    # Không có "emergency": cấp cứu chỉ kích hoạt từ triệu chứng người dùng báo.
    visual_concern: Literal["none", "see_doctor", "urgent"] = "none"
    # AI thấy rõ vùng cần quét và KHÔNG thấy dấu hiệu bất thường nào.
    no_abnormality_seen: bool = False
    # Các loại dấu hiệu nhìn thấy (mã trong VISIBLE_SIGN_LABELS). Có bất kỳ mã nào -> KHÔNG bình thường.
    visible_signs: list[str] = Field(default_factory=list)
    # Cụm từ ngắn: người dùng đang có dấu hiệu gì (ví dụ "Mụn viêm nhẹ ở hai má"). Không phải chẩn đoán.
    main_issue: str | None = None  # cắt ngắn ở validator, không để lỗi schema làm hỏng cả phân tích
    acne: AcneAssessment | None = None
    visual_concern_reason: str | None = Field(default=None, max_length=300)
    model_version: str
    provider_error: bool = False


class RedFlag(BaseModel):
    code: str
    severity: Literal["emergency", "urgent", "see_doctor"]
    message: str


class Triage(BaseModel):
    level: TriageLevel
    # Mức 1 do ảnh không thấy bất thường + không có dấu hiệu nguy hiểm -> hiển thị "Bình thường".
    normal: bool = False
    label: str
    action: str
    reason: str
    rules_version: str


class CareItem(BaseModel):
    text: str = Field(max_length=400)
    source_ids: list[str] = Field(min_length=1)


class CarePlan(BaseModel):
    first_aid: list[CareItem] = Field(default_factory=list)
    skin_care: list[CareItem] = Field(default_factory=list)
    self_care: list[CareItem] = Field(default_factory=list)
    nutrition: list[CareItem] = Field(default_factory=list)
    sleep: list[CareItem] = Field(default_factory=list)
    lifestyle: list[CareItem] = Field(default_factory=list)


class MedicationInfo(BaseModel):
    text: str
    caution: str
    source_ids: list[str] = Field(min_length=1)


class FollowUp(BaseModel):
    timeframe: str
    specialty: str
    note: str | None = None


class Source(BaseModel):
    id: str
    title: str
    publisher: str
    url: str
    review_status: Literal["draft_unreviewed", "clinically_reviewed"]
    last_checked: str | None = None


class AcneSummary(BaseModel):
    types: list[str]
    locations: list[str]
    severity: str | None
    note: str


class ScanResult(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    scan_id: str
    body_region: str
    region_label: str
    image_quality: ImageQuality | None
    findings: list[Finding]
    possible_conditions: list[PossibleCondition]
    acne: AcneSummary | None = None
    # Tóm tắt dấu hiệu đang thấy trên ảnh — None khi bình thường hoặc không có ảnh dùng được.
    observed_issue: str | None = None
    triage: Triage
    active_flags: list[RedFlag]
    missing_information: list[str]
    care_plan: CarePlan
    medication_information: list[MedicationInfo]
    watch_for: list[str]
    follow_up: FollowUp | None
    sources: list[Source]
    limitations: list[str]
    content_reviewed: bool
    generated_at: datetime
    versions: dict[str, str]
