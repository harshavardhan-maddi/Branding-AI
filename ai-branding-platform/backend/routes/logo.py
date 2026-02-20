import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth.jwt_handler import get_current_user
from database import get_db
from models import GeneratedResult, User
from schemas import LogoRequestIn, LogoResponse
from services.hf_image_service import generate_logo

router = APIRouter(tags=["logo"])


@router.post("/generate-logo", response_model=LogoResponse)
def generate_logo_route(
    payload: LogoRequestIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LogoResponse:
    prompt_parts = [
        f"Logo concept for {payload.brand_name}",
        f"Industry: {payload.industry}",
    ]
    if payload.style:
        prompt_parts.append(f"Style: {payload.style}")
    if payload.colors:
        prompt_parts.append(f"Colors: {payload.colors}")
    prompt_parts.append("Clean vector-like mark, centered, high contrast, modern branding")
    prompt = ". ".join(prompt_parts)

    image_base64 = generate_logo(prompt)

    result_payload = {"prompt": prompt, "image_base64": image_base64}
    saved = GeneratedResult(
        user_id=current_user.id,
        type="logo",
        result_text=json.dumps(result_payload),
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)

    return LogoResponse(image_base64=image_base64, prompt=prompt, result_id=saved.id)
