from app.modules.results.schemas import VisionAnalysis
from app.modules.vision.quality import QualityReport
from app.providers.vision.base import VisionProvider


class MockVisionProvider(VisionProvider):
    """Provider mặc định: chỉ dùng kiểm tra chất lượng cục bộ, KHÔNG tạo dấu hiệu giả."""

    name = "mock"
    sends_to_cloud = False

    async def analyze(self, image: bytes, mime_type: str, region: str, region_label: str,
                      quality: QualityReport) -> VisionAnalysis:
        return VisionAnalysis(
            image_quality=quality.quality,
            findings=[],
            possible_conditions=[],
            limitations=[
                "Chế độ demo: chưa kết nối mô hình thị giác nên không có mô tả dấu hiệu từ hình ảnh. "
                "Kết quả dựa trên câu trả lời của bạn."
            ],
            camera_guidance=quality.guidance(),
            model_version="mock-0",
        )
