from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Region:
    id: str
    label: str
    enabled: bool
    specialty: str
    guidance: str
    camera: Literal["user", "environment"] = "environment"
    # Vùng mở sau MVP: quy tắc và nội dung là bản nháp, chưa có đánh giá chất lượng riêng (blueprint §2).
    experimental: bool = False
    disabled_reason: str | None = None


REGIONS: dict[str, Region] = {
    r.id: r
    for r in [
        Region("face", "Khuôn mặt", True, "Da liễu",
               "Giữ mặt trong khung, cách camera 25–35 cm, ánh sáng tự nhiên từ phía trước. Soi mụn: bật “Cận cảnh”, "
               "đưa camera lại gần 10–15 cm từng vùng (trán, má, cằm), không trang điểm.", camera="user"),
        Region("skin", "Da cơ thể", True, "Da liễu",
               "Đưa vùng da vào giữa khung, cách 15–25 cm, tránh bóng đổ và đèn quá gắt."),
        Region("wound", "Vết thương ngoài da", True, "Đa khoa / Ngoại khoa",
               "Giữ camera ổn định, cách 15–20 cm. Không chạm vào vết thương khi quay."),
        Region("eye", "Mắt", True, "Mắt (Nhãn khoa)",
               "Đưa mắt cách camera trước 15–20 cm, nhìn thẳng, đủ sáng. Không chiếu đèn mạnh thẳng vào mắt.",
               camera="user", experimental=True),
        Region("mouth", "Môi, miệng, lưỡi", True, "Răng hàm mặt",
               "Há miệng, đưa camera trước lại gần 10–15 cm trong phòng đủ sáng.", camera="user", experimental=True),
        Region("teeth", "Răng, nướu", True, "Nha khoa",
               "Kéo nhẹ môi để lộ răng và nướu, camera trước cách 10–15 cm, đủ sáng.", camera="user", experimental=True),
        Region("scalp", "Tóc, da đầu", True, "Da liễu",
               "Rẽ tóc để lộ da đầu, dùng camera sau; nhờ người khác hỗ trợ nếu có thể.", experimental=True),
        Region("nails", "Móng tay, chân", True, "Da liễu",
               "Đặt bàn tay/bàn chân trên mặt phẳng, camera sau cách 10–15 cm.", experimental=True),
        Region("limbs", "Tay, chân (bầm, sưng)", True, "Chấn thương chỉnh hình",
               "Đưa toàn bộ vùng sưng/bầm vào khung; nếu được, quay cả bên đối diện để so sánh.", experimental=True),
        Region("mole", "Nốt ruồi", True, "Da liễu",
               "Camera sau cách 10–15 cm, ánh sáng tự nhiên; đặt đồng xu bên cạnh làm thước đo nếu có.",
               experimental=True),
    ]
}


def enabled_region(region_id: str) -> Region | None:
    region = REGIONS.get(region_id)
    return region if region and region.enabled else None
