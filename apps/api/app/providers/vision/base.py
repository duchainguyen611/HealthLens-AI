from abc import ABC, abstractmethod

from app.modules.results.schemas import VisionAnalysis
from app.modules.vision.quality import QualityReport


class VisionProvider(ABC):
    """Adapter cho model thị giác — đổi nhà cung cấp mà không đổi nghiệp vụ (blueprint §9.2)."""

    name: str
    sends_to_cloud: bool

    @abstractmethod
    async def analyze(self, image: bytes, mime_type: str, region: str, region_label: str,
                      quality: QualityReport) -> VisionAnalysis: ...
