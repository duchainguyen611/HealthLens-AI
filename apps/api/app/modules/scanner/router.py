from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.core.identity import get_client_id
from app.core.ratelimit import RateLimiter
from app.modules.catalog.regions import REGIONS, enabled_region
from app.modules.results import validator
from app.modules.results.builder import assess, build_result
from app.modules.results.schemas import VisionAnalysis
from app.modules.scanner.service import ScanSession, get_store, require_open
from app.modules.vision.quality import InvalidImage, assess as assess_quality
from app.providers.vision.factory import get_vision_provider

router = APIRouter(prefix="/v1/scans", tags=["scans"])

ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}
frame_limiter = RateLimiter(limit=get_settings().frames_per_minute)


class ScanCreate(BaseModel):
    region: str


class SymptomsIn(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict)


def _summary(s: ScanSession) -> dict:
    return {"id": s.id, "region": s.region, "status": s.status, "image_quality": s.image_quality,
            "frames_analyzed": s.frames_analyzed, "created_at": s.created_at.isoformat() + "Z"}


@router.post("", status_code=201)
def create_scan(body: ScanCreate, client_id: str = Depends(get_client_id)):
    if not enabled_region(body.region):
        raise HTTPException(422, detail={"code": "region_not_available"})
    return _summary(get_store().create(client_id, body.region))


@router.post("/{scan_id}/frames")
async def upload_frame(
    scan_id: str,
    file: UploadFile = File(...),
    client_id: str = Depends(get_client_id),
    settings: Settings = Depends(get_settings),
):
    session = get_store().get_owned(scan_id, client_id)
    require_open(session)
    if (session.frames_analyzed >= settings.max_frames_per_scan
            or session.rejected_frames >= settings.max_rejected_frames_per_scan):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail={"code": "frame_limit_reached"})
    if not frame_limiter.allow(client_id):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail={"code": "rate_limited"})
    if file.content_type not in ALLOWED_MIME:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail={"code": "unsupported_image_type"})

    data = await file.read(settings.max_frame_bytes + 1)
    if len(data) > settings.max_frame_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail={"code": "frame_too_large"})
    try:
        quality, _ = assess_quality(data)
    except InvalidImage:
        raise HTTPException(422, detail={"code": "invalid_image"})

    region = REGIONS[session.region]
    if quality.quality == "unusable":
        # Không gửi ảnh không dùng được ra cloud — tiết kiệm chi phí, bảo vệ dữ liệu.
        analysis_dict = None
        provider_name = "local-quality"
    else:
        provider = get_vision_provider(settings)
        analysis = await provider.analyze(data, file.content_type, session.region, region.label, quality)
        analysis_dict = analysis.model_dump()
        provider_name = provider.name
    del data  # Ảnh không bao giờ được giữ lại.

    # Quét sai vùng: bỏ khung hình này, không tính vào kết quả, báo người dùng quét lại.
    if analysis_dict is not None:
        checked = VisionAnalysis.model_validate(analysis_dict)
        if validator.region_mismatch(checked):
            session.rejected_frames += 1
            return {
                "scan": _summary(session),
                "frame": {
                    **_empty_frame(quality, provider_name),
                    "region_match": False,
                    "detected_subject": validator.safe_subject(checked.detected_subject),
                    "camera_guidance": f"Ảnh không phải {region.label.lower()}. Hãy đưa đúng vùng vào khung rồi quét lại.",
                },
            }

    session.frames_analyzed += 1
    if analysis_dict is not None:
        prev = session.vision
        # Giữ phân tích của khung hình tốt nhất.
        if prev is None or _rank(analysis_dict) >= _rank(prev):
            session.vision = analysis_dict
            session.image_quality = analysis_dict["image_quality"]
        session.status = "awaiting_symptoms"
    elif session.image_quality is None:
        session.image_quality = "unusable"

    # Kết quả nhận diện hiển thị ngay — đi qua cùng bộ lọc an toàn như kết quả cuối.
    findings, conditions, notes, concern, concern_reason, normal, acne = [], [], [], "none", None, False, None
    issue = None
    if analysis_dict is not None:
        analysis = VisionAnalysis.model_validate(analysis_dict)
        f, c, notes = validator.sanitize_vision(analysis)
        findings = [x.model_dump() for x in f]
        conditions = [x.model_dump() for x in c]
        if analysis.region_visible and not analysis.provider_error:
            concern = analysis.visual_concern
            concern_reason = validator.safe_reason(analysis.visual_concern_reason)
        normal = validator.vision_normal(analysis, c)
        summary = validator.acne_summary(analysis, session.region)
        acne = summary.model_dump() if summary else None
        issue = validator.observed_issue(analysis, c, f, summary)

    return {
        "scan": _summary(session),
        "frame": {
            "quality": quality.quality,
            "brightness": quality.brightness,
            "sharpness": quality.sharpness,
            "issues": quality.issues,
            "provider": provider_name,
            "camera_guidance": (analysis_dict or {}).get("camera_guidance") or quality.guidance(),
            "findings": findings,
            "possible_conditions": conditions,
            "visual_concern": concern,
            "visual_concern_reason": concern_reason,
            "no_abnormality_seen": normal,
            "observed_issue": issue,
            "acne": acne,
            "region_match": True,
            "detected_subject": None,
            "limitations": (analysis_dict or {}).get("limitations", []) + notes,
        },
    }


def _empty_frame(quality, provider_name: str) -> dict:
    return {
        "quality": quality.quality, "brightness": quality.brightness, "sharpness": quality.sharpness,
        "issues": quality.issues, "provider": provider_name, "camera_guidance": None, "findings": [],
        "possible_conditions": [], "visual_concern": "none", "visual_concern_reason": None,
        "no_abnormality_seen": False, "observed_issue": None, "acne": None, "limitations": [],
    }


_CONCERN_RANK = {"none": 0, "see_doctor": 1, "urgent": 2}


def _rank(v: dict) -> tuple[int, int, int, int]:
    """Khung hình được giữ: chất lượng tốt nhất, rồi khung THẤY BẤT THƯỜNG nhiều nhất.

    Một khung "bình thường" không bao giờ được ghi đè lên khung đã thấy dấu hiệu bất thường
    (cùng chất lượng) — tránh trả "Bình thường" chỉ vì lần quét sau bị lệch góc.
    """
    q = {"adequate": 2, "poor": 1, "unusable": 0}[v["image_quality"]]
    acne = v.get("acne") or {}
    abnormal = int(bool(
        not v.get("no_abnormality_seen") and (
            v.get("possible_conditions") or acne.get("types") or (v.get("main_issue") or "").strip()
            or v.get("visual_concern", "none") != "none")))
    concern = _CONCERN_RANK.get(v.get("visual_concern", "none"), 0)
    return (q, abnormal, concern, len(v.get("findings", [])))


@router.post("/{scan_id}/symptoms")
def submit_symptoms(scan_id: str, body: SymptomsIn, client_id: str = Depends(get_client_id)):
    session = get_store().get_owned(scan_id, client_id)
    require_open(session)
    clean = {k[:40]: v[:2000] for k, v in body.answers.items()}
    session.answers = {**(session.answers or {}), **clean}
    if session.status == "created":
        session.status = "awaiting_symptoms"
    return {"scan": _summary(session), "safety": assess(session).to_dict()}


@router.post("/{scan_id}/finalize")
def finalize(scan_id: str, client_id: str = Depends(get_client_id)):
    session = get_store().get_owned(scan_id, client_id)
    if session.status in ("completed", "emergency") and session.result:
        return session.result  # idempotent
    require_open(session)
    result = build_result(session)
    session.result = result.model_dump(mode="json")
    session.triage_level = result.triage.level
    session.status = "emergency" if result.triage.level == "5" else "completed"
    return session.result


@router.get("/{scan_id}/result")
def get_result(scan_id: str, client_id: str = Depends(get_client_id)):
    session = get_store().get_owned(scan_id, client_id)
    if not session.result:
        raise HTTPException(404, detail={"code": "result_not_ready"})
    return session.result


@router.get("/{scan_id}")
def get_scan(scan_id: str, client_id: str = Depends(get_client_id)):
    return _summary(get_store().get_owned(scan_id, client_id))


@router.post("/{scan_id}/stop")
def stop(scan_id: str, client_id: str = Depends(get_client_id)):
    session = get_store().get_owned(scan_id, client_id)
    if session.status not in ("completed", "emergency"):
        session.status = "stopped"
    return _summary(session)


@router.delete("/{scan_id}", status_code=204)
def delete_scan(scan_id: str, client_id: str = Depends(get_client_id)):
    get_store().delete(get_store().get_owned(scan_id, client_id).id)
