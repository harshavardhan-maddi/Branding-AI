import os
from typing import Iterable, Tuple

from dotenv import load_dotenv
from fastapi import HTTPException, status
from huggingface_hub import InferenceClient

load_dotenv()

HF_API_KEY = os.getenv("HF_API_KEY")
HF_PROVIDER = os.getenv("HF_PROVIDER", "hf-inference")
HF_SENTIMENT_MODEL = os.getenv(
    "HF_SENTIMENT_MODEL", "distilbert-base-uncased-finetuned-sst-2-english"
)

if not HF_API_KEY:
    HF_CLIENT = None
else:
    HF_CLIENT = InferenceClient(provider=HF_PROVIDER, api_key=HF_API_KEY)


def _normalize_items(items: Iterable) -> list[Tuple[str, float]]:
    normalized = []
    for item in items:
        if isinstance(item, dict):
            label = item.get("label")
            score = item.get("score")
        else:
            label = getattr(item, "label", None)
            score = getattr(item, "score", None)
        if label is None or score is None:
            continue
        normalized.append((str(label), float(score)))
    return normalized


def analyze_sentiment(text: str) -> Tuple[str, float]:
    if not text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Text is required")
    if HF_CLIENT is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="HF_API_KEY is not configured",
        )

    try:
        output = HF_CLIENT.text_classification(text, model=HF_SENTIMENT_MODEL)
    except Exception as exc:
        message = str(exc) or "Hugging Face inference failed"
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Hugging Face inference failed: {message}",
        ) from exc

    items = _normalize_items(output if isinstance(output, list) else [output])
    if not items:
        return "UNKNOWN", 0.0

    items.sort(key=lambda item: item[1], reverse=True)
    return items[0]
