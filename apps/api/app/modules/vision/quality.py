"""Kiểm tra chất lượng ảnh phía server (độ sáng, độ nét). Không chỉnh màu ảnh gốc."""

import io
from dataclasses import dataclass, field
from typing import Literal

from PIL import Image, ImageFilter, ImageStat, UnidentifiedImageError

Quality = Literal["adequate", "poor", "unusable"]

MIN_SIDE = 240
DARK, BRIGHT = 45, 215
BLUR_UNUSABLE, BLUR_POOR = 20.0, 60.0


class InvalidImage(ValueError):
    pass


@dataclass
class QualityReport:
    quality: Quality
    brightness: float
    sharpness: float
    width: int
    height: int
    issues: list[str] = field(default_factory=list)

    def guidance(self) -> str | None:
        return self.issues[0] if self.issues else None


def assess(data: bytes) -> tuple[QualityReport, Image.Image]:
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise InvalidImage("Không đọc được ảnh") from exc

    width, height = img.size
    gray = img.convert("L")
    gray.thumbnail((320, 320))
    brightness = ImageStat.Stat(gray).mean[0]
    # Phương sai của ảnh biên ~ xấp xỉ Laplacian variance.
    sharpness = ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).var[0]

    issues: list[str] = []
    quality: Quality = "adequate"
    if min(width, height) < MIN_SIDE:
        issues.append("Ảnh có độ phân giải quá thấp.")
        quality = "unusable"
    if brightness < DARK:
        issues.append("Ảnh quá tối — hãy tăng ánh sáng hoặc đứng gần cửa sổ.")
        quality = "unusable" if brightness < DARK / 2 else _worse(quality, "poor")
    elif brightness > BRIGHT:
        issues.append("Ảnh quá sáng/chói — tránh đèn chiếu trực tiếp.")
        quality = _worse(quality, "poor")
    if sharpness < BLUR_UNUSABLE:
        issues.append("Ảnh bị mờ — giữ máy ổn định và lấy nét lại.")
        quality = "unusable"
    elif sharpness < BLUR_POOR:
        issues.append("Ảnh hơi mờ — giữ máy yên hơn hoặc lùi ra một chút để lấy nét.")
        quality = _worse(quality, "poor")

    report = QualityReport(quality, round(brightness, 1), round(sharpness, 1), width, height, issues)
    return report, img


def _worse(a: Quality, b: Quality) -> Quality:
    order = {"adequate": 0, "poor": 1, "unusable": 2}
    return a if order[a] >= order[b] else b
