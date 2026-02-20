import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth.jwt_handler import get_current_user
from database import get_db
from models import GeneratedResult, User
from schemas import ContentRequestIn, ContentResponse
from services.gemini_service import generate_content

router = APIRouter(tags=["content"])


@router.post("/generate-content", response_model=ContentResponse)
def generate_content_route(
    payload: ContentRequestIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ContentResponse:
    content = generate_content(
        brand_name=payload.brand_name,
        content_type=payload.content_type,
        tone=payload.tone,
        audience=payload.audience,
    )
    saved = GeneratedResult(
        user_id=current_user.id,
        type="content",
        result_text=json.dumps(content),
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)

    return ContentResponse(content=content, result_id=saved.id)
