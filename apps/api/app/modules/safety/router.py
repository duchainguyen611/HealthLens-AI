from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.modules.catalog.regions import enabled_region
from app.modules.safety.engine import evaluate

router = APIRouter(prefix="/v1/safety", tags=["safety"])


class SafetyCheckIn(BaseModel):
    region: str
    answers: dict[str, str] = Field(default_factory=dict)
    text: str | None = Field(default=None, max_length=2000)


@router.post("/check")
def check(body: SafetyCheckIn):
    """Kiểm tra nhanh trong lúc hỏi đáp — không lưu dữ liệu."""
    if not enabled_region(body.region):
        raise HTTPException(404, detail={"code": "region_not_available"})
    return evaluate(body.region, body.answers, extra_text=body.text).to_dict()
