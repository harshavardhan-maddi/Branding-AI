import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth.jwt_handler import get_current_user
from database import get_db
from models import GeneratedResult, User
from schemas import SentimentRequestIn, SentimentResponse
from services.gemini_service import analyze_sentiment

router = APIRouter(tags=["sentiment"])


@router.post("/analyze-sentiment", response_model=SentimentResponse)
def analyze_sentiment_route(
    payload: SentimentRequestIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SentimentResponse:
    label, score = analyze_sentiment(payload.text)
    saved = GeneratedResult(
        user_id=current_user.id,
        type="sentiment",
        result_text=json.dumps({"label": label, "score": score, "text": payload.text}),
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)

    return SentimentResponse(label=label, score=score, result_id=saved.id)
