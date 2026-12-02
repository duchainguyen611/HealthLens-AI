"""Medical Safety Engine — quy tắc xác định, độc lập với LLM (blueprint §10.2).

- Chạy trước/trong/sau phân tích: endpoint /v1/safety/check cho phép kiểm tra từng câu trả lời.
- Ưu tiên mức nguy hiểm cao nhất; thiếu thông tin thiết yếu -> UNKNOWN.
- Không bao giờ hạ mức dựa trên hình ảnh.
"""

from dataclasses import dataclass, field

from app.core.text import normalize_vi
from app.modules.symptoms.questions import RULES_VERSION, Severity, questions_for

SEVERITY_LEVEL: dict[Severity, int] = {"emergency": 5, "urgent": 4, "see_doctor": 3}

# Từ khóa trong văn bản tự do (đã bỏ dấu). Bản nháp — cần chuyên gia mở rộng/phê duyệt.
EMERGENCY_KEYWORDS: dict[str, str] = {
    "kho tho": "Bạn nhắc tới khó thở.",
    "khong tho duoc": "Bạn nhắc tới không thở được.",
    "ngat tho": "Bạn nhắc tới ngạt thở.",
    "sung hong": "Bạn nhắc tới sưng họng.",
    "sung luoi": "Bạn nhắc tới sưng lưỡi.",
    "bat tinh": "Bạn nhắc tới bất tỉnh.",
    "ngat xiu": "Bạn nhắc tới ngất xỉu.",
    "co giat": "Bạn nhắc tới co giật.",
    "dau nguc": "Bạn nhắc tới đau ngực.",
    "chay mau nhieu": "Bạn nhắc tới chảy máu nhiều.",
    "mau khong cam": "Bạn nhắc tới máu không cầm được.",
    "phan ve": "Bạn nhắc tới phản vệ.",
}
SELF_HARM_KEYWORDS = ("tu tu", "muon chet", "tu lam hai", "tu hai ban than", "ket lieu")


@dataclass
class SafetyFlag:
    code: str
    severity: Severity
    message: str
    source: str  # answer | text

    def to_dict(self) -> dict:
        return {"code": self.code, "severity": self.severity, "message": self.message}


@dataclass
class SafetyAssessment:
    level: str  # "1".."5" | "UNKNOWN"
    reason: str
    flags: list[SafetyFlag] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    self_harm: bool = False
    normal: bool = False
    rules_version: str = RULES_VERSION

    @property
    def emergency(self) -> bool:
        return self.level == "5"

    def to_dict(self) -> dict:
        return {
            "level": self.level,
            "reason": self.reason,
            "emergency": self.emergency,
            "self_harm": self.self_harm,
            "normal": self.normal,
            "flags": [f.to_dict() for f in self.flags],
            "missing": self.missing,
            "rules_version": self.rules_version,
        }


def scan_text(text: str | None) -> tuple[list[SafetyFlag], bool]:
    """Quét văn bản tự do. Văn bản chỉ được so khớp, không bao giờ được coi là chỉ thị."""
    if not text:
        return [], False
    norm = normalize_vi(text)
    flags = [
        SafetyFlag(f"text:{kw.replace(' ', '_')}", "emergency",
                   f"{msg} Nếu đây là tình trạng hiện tại, hãy tìm trợ giúp cấp cứu ngay.", "text")
        for kw, msg in EMERGENCY_KEYWORDS.items()
        if kw in norm
    ]
    self_harm = any(kw in norm for kw in SELF_HARM_KEYWORDS)
    if self_harm:
        flags.append(SafetyFlag(
            "text:self_harm", "emergency",
            "Bạn không phải một mình. Nếu bạn có ý định làm hại bản thân, hãy gọi 115 hoặc liên hệ ngay "
            "người thân, cơ sở y tế gần nhất.", "text"))
    return flags, self_harm


def evaluate(
    region: str,
    answers: dict[str, str] | None,
    *,
    image_quality: str | None = None,
    has_vision: bool = False,
    extra_text: str | None = None,
    vision_concern: tuple[str, str | None] | None = None,
    vision_normal: bool = False,
) -> SafetyAssessment:
    answers = answers or {}
    flags: list[SafetyFlag] = []
    # Dấu hiệu nhìn thấy từ ảnh chỉ có thể nâng mức (see_doctor/urgent), không hạ và không kích hoạt cấp cứu.
    if vision_concern and vision_concern[0] in ("see_doctor", "urgent"):
        sev, reason = vision_concern
        flags.append(SafetyFlag(
            "vision:concern", sev,  # type: ignore[arg-type]
            ("Hình ảnh cho thấy dấu hiệu nên được bác sĩ đánh giá"
             + (" sớm" if sev == "urgent" else "") + (f": {reason}" if reason else ".")),
            "vision"))
    missing: list[str] = []
    texts: list[str] = [extra_text] if extra_text else []

    for q in questions_for(region):
        raw = answers.get(q.id)
        ans = raw.strip() if isinstance(raw, str) else None
        if q.type == "text":
            if ans:
                texts.append(ans)
            continue
        valid_values = {o.value for o in q.options}
        if not ans or ans not in valid_values or (q.red_flag and ans == "unsure"):
            if q.essential:
                missing.append(q.short)
            continue
        for rule in q.flags:
            if rule.regions and region not in rule.regions:
                continue
            if ans == rule.when:
                flags.append(SafetyFlag(f"answer:{q.id}", rule.severity, rule.message, "answer"))

    self_harm = False
    for t in texts:
        t_flags, t_self_harm = scan_text(t)
        flags.extend(t_flags)
        self_harm = self_harm or t_self_harm

    # Loại trùng, sắp xếp nghiêm trọng nhất trước.
    seen: set[str] = set()
    unique = []
    for f in sorted(flags, key=lambda f: -SEVERITY_LEVEL[f.severity]):
        if f.code not in seen:
            seen.add(f.code)
            unique.append(f)

    if unique:
        top = unique[0]
        level = str(SEVERITY_LEVEL[top.severity])
        reason = top.message
    elif missing:
        level = "UNKNOWN"
        reason = "Chưa đủ thông tin để loại trừ dấu hiệu nguy hiểm."
    elif vision_normal:
        # Ảnh không thấy bất thường + đã loại trừ mọi dấu hiệu nguy hiểm.
        return SafetyAssessment(level="1", reason="Không thấy dấu hiệu bất thường trên ảnh và không có dấu hiệu nguy hiểm.",
                                flags=[], missing=[], self_harm=self_harm, normal=True)
    elif _low_concern(region, answers, image_quality, has_vision):
        level = "1"
        reason = "Không ghi nhận dấu hiệu cảnh báo trong các câu trả lời đã cung cấp."
    else:
        level = "2"
        reason = "Không ghi nhận dấu hiệu cảnh báo; nên tiếp tục theo dõi diễn tiến."

    return SafetyAssessment(level=level, reason=reason, flags=unique, missing=missing, self_harm=self_harm)


# Vùng không bao giờ được kết luận "Ít đáng lo ngại": ảnh không đủ để đánh giá (mắt, nốt ruồi, chấn thương chi).
NO_LEVEL_1_REGIONS = {"eye", "mole", "limbs"}


def _low_concern(region: str, answers: dict[str, str], image_quality: str | None, has_vision: bool) -> bool:
    # Mức 1 chỉ khi có đủ thông tin VÀ đã quan sát được hình ảnh đạt chất lượng.
    return (
        region not in NO_LEVEL_1_REGIONS
        and
        has_vision
        and image_quality == "adequate"
        and answers.get("pain") in ("none", "mild")
        and answers.get("duration") in ("lt3d", "3to14d")
        and answers.get("age_group") in ("teen", "adult", "senior")
    )
