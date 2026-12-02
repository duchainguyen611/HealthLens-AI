from fastapi import APIRouter, HTTPException

from app.modules.catalog.regions import REGIONS, enabled_region
from app.modules.symptoms.questions import RULES_VERSION, question_to_dict, questions_for

router = APIRouter(prefix="/v1", tags=["catalog"])


@router.get("/regions")
def list_regions():
    return {"regions": [
        {"id": r.id, "label": r.label, "enabled": r.enabled, "specialty": r.specialty,
         "guidance": r.guidance, "camera": r.camera, "experimental": r.experimental,
         "disabled_reason": r.disabled_reason}
        for r in REGIONS.values()
    ]}


@router.get("/questionnaires/{region_id}")
def questionnaire(region_id: str):
    if not enabled_region(region_id):
        raise HTTPException(404, detail={"code": "region_not_available"})
    return {"region": region_id, "rules_version": RULES_VERSION,
            "questions": [question_to_dict(q, region_id) for q in questions_for(region_id)]}
