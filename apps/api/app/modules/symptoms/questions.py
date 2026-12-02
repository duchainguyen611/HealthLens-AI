"""Bộ câu hỏi bổ sung và quy tắc red flag gắn với từng câu.

LƯU Ý: Đây là bản nháp thiết kế (rules-draft). Toàn bộ câu hỏi, ngưỡng và mức độ
phải được chuyên gia y tế xây dựng/phê duyệt trước khi dùng với người dùng thật.
"""

from dataclasses import dataclass, field
from typing import Literal

Severity = Literal["emergency", "urgent", "see_doctor"]
QuestionType = Literal["yes_no", "choice", "text"]

RULES_VERSION = "rules-0.1.0-draft"


@dataclass(frozen=True)
class FlagRule:
    when: str  # giá trị câu trả lời kích hoạt
    severity: Severity
    message: str
    regions: tuple[str, ...] | None = None  # None = mọi vùng


@dataclass(frozen=True)
class Option:
    value: str
    label: str


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    type: QuestionType
    short: str  # tên ngắn để liệt kê "thông tin còn thiếu"
    quick_label: str = ""  # nhãn ngắn cho danh sách đánh dấu nhanh (chỉ câu red flag)
    regions: tuple[str, ...] | None = None
    essential: bool = False
    red_flag: bool = False  # câu hỏi sàng lọc nguy hiểm — luôn hỏi trước
    options: tuple[Option, ...] = ()
    flags: tuple[FlagRule, ...] = ()
    tags_if: dict[str, tuple[str, ...]] = field(default_factory=dict)  # giá trị -> tag ngữ cảnh RAG


YES_NO = (Option("yes", "Có"), Option("no", "Không"), Option("unsure", "Không rõ"))
SKIN_LIKE = ("face", "skin")

QUESTIONS: tuple[Question, ...] = (
    # ---- Sàng lọc dấu hiệu nguy hiểm (hỏi đầu tiên) ----
    Question(
        "breathing", "Bạn có đang khó thở, khò khè, hoặc sưng môi, lưỡi, họng không?", "yes_no",
        "Khó thở / sưng môi-lưỡi-họng", quick_label="Khó thở, khò khè, sưng môi/lưỡi/họng", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "emergency",
                        "Khó thở hoặc sưng môi, lưỡi, họng có thể là tình trạng cấp cứu (ví dụ phản ứng dị ứng nặng)."),),
    ),
    Question(
        "consciousness", "Người cần kiểm tra có lơ mơ, ngất, co giật hoặc lú lẫn không?", "yes_no",
        "Lơ mơ / ngất / co giật", quick_label="Lơ mơ, ngất, co giật hoặc lú lẫn", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "emergency", "Lơ mơ, ngất, co giật hoặc lú lẫn cần được cấp cứu ngay."),),
    ),
    Question(
        "bleeding", "Vết thương có chảy máu nhiều, không cầm được sau khoảng 10 phút ép chặt không?", "yes_no",
        "Chảy máu không cầm", regions=("wound", "limbs", "scalp"), quick_label="Chảy máu nhiều, ép 10 phút không cầm", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "emergency", "Chảy máu nhiều không cầm được cần cấp cứu ngay. Tiếp tục ép chặt trực tiếp lên vết thương."),),
    ),
    Question(
        "rash_systemic",
        "Có phát ban kèm sốt, đau đầu dữ dội, cứng cổ, hoặc nốt ban không mất màu khi ấn không?", "yes_no",
        "Phát ban kèm triệu chứng toàn thân", regions=SKIN_LIKE, quick_label="Phát ban kèm sốt, cứng cổ, hoặc ban không mất màu khi ấn", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "emergency", "Phát ban kèm sốt, cứng cổ hoặc ban không mất màu khi ấn có thể là tình trạng nguy hiểm, cần cấp cứu."),),
    ),
    Question(
        "blistering",
        "Da có phồng rộp, bong tróc diện rộng, hoặc loét ở miệng, mắt, bộ phận sinh dục không?", "yes_no",
        "Phồng rộp / bong tróc diện rộng", regions=SKIN_LIKE, quick_label="Phồng rộp, bong tróc da diện rộng, loét miệng/mắt", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "emergency", "Phồng rộp, bong tróc da diện rộng hoặc loét niêm mạc cần được cấp cứu."),),
    ),
    Question(
        "deep_wound",
        "Vết thương có sâu, mép há rộng, nhìn thấy mỡ/cơ/xương, hoặc do vật bẩn, gỉ sét đâm sâu không?", "yes_no",
        "Độ sâu vết thương", regions=("wound", "limbs", "scalp"), quick_label="Vết thương sâu, há rộng, hoặc do vật bẩn/gỉ đâm", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "urgent", "Vết thương sâu hoặc do vật bẩn đâm cần được nhân viên y tế đánh giá khẩn (khâu, làm sạch, phòng uốn ván)."),),
    ),
    Question(
        "bite", "Vết thương có phải do động vật (chó, mèo, dơi…) hoặc người cắn, cào không?", "yes_no",
        "Nguyên nhân (vết cắn)", regions=("wound", "limbs"), quick_label="Do chó, mèo, dơi… hoặc người cắn/cào", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "urgent", "Vết cắn/cào của động vật cần được cơ sở y tế đánh giá sớm, bao gồm nguy cơ dại và uốn ván."),),
    ),
    Question(
        "fever", "Bạn có sốt cao, ớn lạnh, hoặc cảm thấy rất mệt không?", "yes_no",
        "Sốt / mệt lả", quick_label="Sốt cao, ớn lạnh hoặc rất mệt", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "urgent", "Sốt cao hoặc mệt lả kèm tổn thương da cần được đánh giá y tế khẩn."),),
    ),
    Question(
        "spreading", "Vùng đỏ, sưng hoặc phát ban có lan rộng nhanh trong vài giờ không?", "yes_no",
        "Tốc độ lan rộng", quick_label="Vùng đỏ/sưng lan rộng nhanh trong vài giờ", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "urgent", "Vùng đỏ/sưng lan nhanh có thể là nhiễm trùng hoặc phản ứng nặng, cần khám khẩn."),),
    ),
    Question(
        "eye_involved", "Tổn thương có ở gần mắt kèm đau mắt, sưng mí nhiều hoặc nhìn mờ không?", "yes_no",
        "Ảnh hưởng mắt", regions=("face",), quick_label="Đau mắt, sưng mí nhiều hoặc nhìn mờ", essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "urgent", "Tổn thương gần mắt kèm đau, sưng hoặc nhìn mờ cần khám mắt khẩn."),),
    ),
    # ---- Vùng mở rộng (thử nghiệm) — bản nháp, cần chuyên gia từng chuyên khoa duyệt ----
    Question(
        "eye_vision", "Bạn có mất thị lực, nhìn mờ đột ngột, nhìn đôi, hoặc thấy chớp sáng / nhiều vệt đen mới không?",
        "yes_no", "Thay đổi thị lực", regions=("eye",), quick_label="Mất hoặc mờ thị lực đột ngột, nhìn đôi, chớp sáng",
        essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "emergency", "Thay đổi thị lực đột ngột cần được cấp cứu mắt ngay."),),
    ),
    Question(
        "eye_chemical", "Mắt có bị hóa chất (vôi, xi măng, chất tẩy rửa, axit…) bắn vào không?", "yes_no",
        "Hóa chất vào mắt", regions=("eye",), quick_label="Hóa chất bắn vào mắt", essential=True, red_flag=True,
        options=YES_NO,
        flags=(FlagRule("yes", "emergency",
                        "Rửa mắt ngay bằng thật nhiều nước sạch liên tục ít nhất 15–20 phút rồi đi cấp cứu."),),
    ),
    Question(
        "eye_injury", "Mắt có bị vật đâm, va đập mạnh, hoặc có dị vật găm vào không?", "yes_no", "Chấn thương mắt",
        regions=("eye",), quick_label="Chấn thương hoặc dị vật đâm vào mắt", essential=True, red_flag=True,
        options=YES_NO,
        flags=(FlagRule("yes", "emergency",
                        "Không dụi mắt, không tự lấy dị vật găm vào mắt; che nhẹ mắt và đi cấp cứu mắt ngay."),),
    ),
    Question(
        "eye_pain", "Mắt có đau nhiều, đỏ kèm sợ ánh sáng, hoặc bạn đeo kính áp tròng và mắt bị đỏ đau không?",
        "yes_no", "Đau mắt nhiều", regions=("eye",),
        quick_label="Đau mắt nhiều, sợ ánh sáng, hoặc đeo kính áp tròng bị đỏ đau", essential=True, red_flag=True,
        options=YES_NO,
        flags=(FlagRule("yes", "urgent", "Đau mắt nhiều, sợ ánh sáng hoặc đỏ đau khi đeo kính áp tròng cần khám mắt trong hôm nay."),),
    ),
    Question(
        "swallow", "Bạn có khó nuốt, không uống được nước, chảy nước dãi, hoặc sưng vùng dưới lưỡi / cổ không?",
        "yes_no", "Khó nuốt / sưng cổ", regions=("mouth", "teeth"),
        quick_label="Khó nuốt, không uống được nước, sưng dưới lưỡi hoặc cổ", essential=True, red_flag=True,
        options=YES_NO,
        flags=(FlagRule("yes", "urgent", "Khó nuốt hoặc sưng vùng cổ/dưới lưỡi cần được khám khẩn."),),
    ),
    Question(
        "dental_swelling", "Mặt hoặc hàm có sưng lan lên mắt / xuống cổ, hoặc khó há miệng không?", "yes_no",
        "Sưng mặt/hàm lan rộng", regions=("teeth", "mouth"),
        quick_label="Sưng mặt/hàm lan lên mắt hoặc xuống cổ, khó há miệng", essential=True, red_flag=True,
        options=YES_NO,
        flags=(FlagRule("yes", "urgent", "Sưng mặt/hàm lan rộng có thể là nhiễm trùng răng nặng, cần khám khẩn."),),
    ),
    Question(
        "tooth_knocked", "Có răng vĩnh viễn vừa bị bật ra khỏi ổ hoặc gãy do chấn thương không?", "yes_no",
        "Răng bật ra / gãy", regions=("teeth",), quick_label="Răng vừa bị bật ra hoặc gãy do chấn thương",
        essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "urgent",
                        "Răng bật ra cần đến nha sĩ càng sớm càng tốt, tốt nhất trong vòng 1 giờ."),),
    ),
    Question(
        "head_injury", "Có chấn thương đầu kèm nôn, đau đầu tăng dần, buồn ngủ bất thường, hoặc chảy dịch từ tai/mũi không?",
        "yes_no", "Chấn thương đầu", regions=("scalp",),
        quick_label="Chấn thương đầu kèm nôn, đau đầu tăng, buồn ngủ bất thường", essential=True, red_flag=True,
        options=YES_NO,
        flags=(FlagRule("yes", "emergency", "Chấn thương đầu kèm các dấu hiệu này cần được cấp cứu ngay."),),
    ),
    Question(
        "limb_circulation", "Tay/chân có lạnh, tái hoặc tím, tê bì hay mất cảm giác không?", "yes_no",
        "Tuần hoàn tay/chân", regions=("limbs",), quick_label="Tay/chân lạnh, tái tím, tê bì, mất cảm giác",
        essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "emergency", "Tay/chân lạnh, tái tím hoặc mất cảm giác có thể do tắc mạch máu — cần cấp cứu."),),
    ),
    Question(
        "limb_deform", "Sau chấn thương, tay/chân có biến dạng, không cử động được hoặc không đứng/đi được không?",
        "yes_no", "Biến dạng / mất vận động", regions=("limbs",),
        quick_label="Biến dạng, không cử động hoặc không đứng được sau chấn thương", essential=True, red_flag=True,
        options=YES_NO,
        flags=(FlagRule("yes", "urgent",
                        "Có thể gãy xương hoặc trật khớp: cố định tạm, không tự nắn, đi khám khẩn trong hôm nay."),),
    ),
    Question(
        "calf_swelling", "Có một bên bắp chân/đùi sưng, đau, nóng đỏ mà không rõ nguyên nhân không?", "yes_no",
        "Sưng đau một bên chân", regions=("limbs",), quick_label="Một bên chân sưng đau, nóng đỏ không rõ lý do",
        essential=True, red_flag=True, options=YES_NO,
        flags=(FlagRule("yes", "urgent",
                        "Có thể là cục máu đông trong tĩnh mạch, cần khám khẩn. Nếu kèm khó thở hoặc đau ngực, gọi 115."),),
    ),
    Question(
        "mouth_ulcer_3w", "Có vết loét, mảng trắng hoặc đỏ trong miệng kéo dài trên 3 tuần không?", "yes_no",
        "Loét miệng kéo dài", regions=("mouth",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor",
                        "Vết loét hoặc mảng bất thường trong miệng kéo dài trên 3 tuần cần được bác sĩ răng hàm mặt khám."),),
        tags_if={"yes": ("loet",)},
    ),
    Question(
        "gum_problem", "Nướu có sưng, chảy máu kéo dài, có mủ, hoặc răng lung lay không?", "yes_no",
        "Vấn đề nướu", regions=("teeth",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor", "Nướu sưng, chảy máu kéo dài hoặc có mủ nên được nha sĩ khám."),),
        tags_if={"yes": ("nuou",)},
    ),
    Question(
        "hair_patch", "Tóc có rụng thành mảng hoặc rụng nhiều đột ngột không?", "yes_no", "Rụng tóc bất thường",
        regions=("scalp",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor", "Rụng tóc thành mảng hoặc đột ngột nên được bác sĩ da liễu khám."),),
        tags_if={"yes": ("rung toc",)},
    ),
    Question(
        "nail_streak", "Có vệt sẫm màu mới trên móng, vệt to dần, hoặc lan ra da quanh móng không?", "yes_no",
        "Vệt sẫm trên móng", regions=("nails",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor", "Vệt sẫm màu mới hoặc thay đổi trên móng cần được bác sĩ da liễu khám."),),
    ),
    Question(
        "nail_infection", "Vùng da quanh móng có sưng đỏ, đau nhức hoặc có mủ không?", "yes_no", "Viêm quanh móng",
        regions=("nails",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor", "Sưng đỏ, đau hoặc có mủ quanh móng có thể là nhiễm trùng — nên đi khám."),),
        tags_if={"yes": ("nhiem trung",)},
    ),
    Question(
        "bruise_unexplained", "Bạn có nhiều vết bầm tím không rõ nguyên nhân, hoặc hay chảy máu cam / chảy máu chân răng không?",
        "yes_no", "Bầm tím không rõ nguyên nhân", regions=("limbs",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor", "Bầm tím nhiều không rõ nguyên nhân hoặc dễ chảy máu cần được bác sĩ kiểm tra."),),
    ),
    Question(
        "mole_abcde", "Nốt có hình dạng không đối xứng, bờ nham nhở, nhiều màu, hoặc to hơn khoảng 6 mm không?", "yes_no",
        "Đặc điểm nốt ruồi", regions=("mole",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor",
                        "Nốt có đặc điểm bất thường nên được bác sĩ da liễu khám. Ứng dụng không thể đánh giá nguy cơ ung thư."),),
    ),
    # ---- Bối cảnh ----
    Question(
        "age_group", "Người được kiểm tra thuộc nhóm tuổi nào?", "choice", "Nhóm tuổi", essential=False,
        options=(Option("child", "Dưới 12 tuổi"), Option("teen", "12–17 tuổi"),
                 Option("adult", "18–64 tuổi"), Option("senior", "Từ 65 tuổi")),
        flags=(FlagRule("child", "see_doctor",
                        "Trẻ em nên được bác sĩ đánh giá; nội dung của ứng dụng chủ yếu dành cho người trưởng thành."),),
    ),
    Question(
        "duration", "Tình trạng này xuất hiện bao lâu rồi?", "choice", "Thời gian xuất hiện", essential=False,
        options=(Option("lt3d", "Dưới 3 ngày"), Option("3to14d", "3–14 ngày"), Option("gt2w", "Trên 2 tuần")),
        flags=(FlagRule("gt2w", "see_doctor", "Tình trạng kéo dài trên 2 tuần nên được bác sĩ khám.", regions=("skin", "wound")),),
    ),
    Question(
        "pain", "Mức độ đau hiện tại?", "choice", "Mức độ đau", essential=False,
        options=(Option("none", "Không đau"), Option("mild", "Đau nhẹ"),
                 Option("moderate", "Đau vừa"), Option("severe", "Đau nhiều")),
        flags=(FlagRule("severe", "see_doctor", "Đau nhiều nên được nhân viên y tế đánh giá."),),
    ),
    Question(
        "pus", "Có chảy mủ, đau tăng dần, hoặc vùng da quanh tổn thương nóng lên không?", "yes_no",
        "Dấu hiệu nghi nhiễm trùng", regions=("wound", "skin"), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor", "Chảy mủ, đau tăng hoặc nóng có thể là dấu hiệu nhiễm trùng — nên đi khám sớm."),),
        tags_if={"yes": ("nhiem trung",)},
    ),
    Question(
        "immunocompromised", "Bạn có tiểu đường, suy giảm miễn dịch, hoặc đang dùng thuốc ức chế miễn dịch không?",
        "yes_no", "Bệnh nền liên quan", regions=("wound",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor", "Người có bệnh nền này nên được nhân viên y tế kiểm tra vết thương sớm."),),
    ),
    Question(
        "itch", "Vùng tổn thương có ngứa không?", "yes_no", "Ngứa", regions=("face", "skin", "scalp"), options=YES_NO,
        tags_if={"yes": ("ngua",)},
    ),
    Question(
        "new_product", "Gần đây bạn có dùng mỹ phẩm, xà phòng, thuốc mới hoặc tiếp xúc chất lạ không?", "yes_no",
        "Sản phẩm / chất mới", regions=("face", "skin", "scalp"), options=YES_NO, tags_if={"yes": ("kich ung",)},
    ),
    Question(
        "acne_like", "Tổn thương có giống mụn (nhân mụn đầu đen/trắng, sẩn đỏ, mụn mủ nhỏ) không?", "yes_no",
        "Hình thái giống mụn", regions=("face",), options=YES_NO, tags_if={"yes": ("mun",)},
    ),
    Question(
        "deep_acne", "Mụn có đau sâu dưới da, để lại sẹo, hoặc không cải thiện sau vài tháng tự chăm sóc không?",
        "yes_no", "Mức độ mụn", regions=("face",), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor", "Mụn đau sâu, để lại sẹo hoặc không cải thiện nên được khám da liễu."),),
        tags_if={"yes": ("mun",)},
    ),
    Question(
        "mole_change", "Có nốt ruồi/đốm sắc tố nào thay đổi hình dạng, màu sắc, kích thước, hoặc chảy máu không?",
        "yes_no", "Thay đổi nốt ruồi", regions=("face", "skin", "mole"), options=YES_NO,
        flags=(FlagRule("yes", "see_doctor",
                        "Nốt ruồi thay đổi cần được bác sĩ da liễu khám. Ứng dụng không thể đánh giá nguy cơ ung thư."),),
    ),
    Question(
        "notes", "Mô tả thêm điều bạn lo lắng (không bắt buộc)", "text", "Mô tả thêm",
    ),
)


def questions_for(region: str) -> list[Question]:
    qs = [q for q in QUESTIONS if q.regions is None or region in q.regions]
    # Red flag luôn đứng trước; trong đó câu đặc thù của vùng (ví dụ hóa chất vào mắt) trước câu chung.
    return sorted(qs, key=lambda q: (0 if q.red_flag else 1, 0 if q.regions else 1))


def question_to_dict(q: Question, region: str) -> dict:
    return {
        "id": q.id,
        "text": q.text,
        "type": q.type,
        "short": q.short,
        "essential": q.essential,
        "red_flag": q.red_flag,
        "quick_label": q.quick_label,
        "options": [{"value": o.value, "label": o.label} for o in q.options],
        # Cho phép frontend hiện cảnh báo khẩn ngay cả khi mất mạng.
        "flags": [
            {"when": f.when, "severity": f.severity, "message": f.message}
            for f in q.flags
            if f.regions is None or region in f.regions
        ],
    }
