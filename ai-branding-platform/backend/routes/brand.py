import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth.jwt_handler import get_current_user
from database import get_db
from models import BrandRequest, GeneratedResult, User
from schemas import BrandNameResponse, BrandRequestIn
from services.gemini_service import generate_brand_names

router = APIRouter(tags=["brand"])


@router.post("/generate-brand-name", response_model=BrandNameResponse)
def generate_brand_name(
    payload: BrandRequestIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BrandNameResponse:
    brand_request = BrandRequest(
        user_id=current_user.id,
        business_type=payload.business_type,
        audience=payload.audience,
        tone=payload.tone,
    )
    db.add(brand_request)
    db.commit()
    db.refresh(brand_request)

    names = generate_brand_names(payload.business_type, payload.audience, payload.tone)
    result_payload = {
        "names": names,
        "business_type": payload.business_type,
        "audience": payload.audience,
        "tone": payload.tone,
    }
    saved = GeneratedResult(
        user_id=current_user.id,
        type="brand_name",
        result_text=json.dumps(result_payload),
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)

    return BrandNameResponse(names=names, brand_request_id=brand_request.id, result_id=saved.id)
