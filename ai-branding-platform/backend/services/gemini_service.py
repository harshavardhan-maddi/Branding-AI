import json
import os
import re
from typing import Any

import requests
from dotenv import load_dotenv
from fastapi import HTTPException, status

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_ENDPOINT = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
)


def _raise_config_error() -> None:
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="GEMINI_API_KEY is not configured",
    )


def _call_gemini(prompt: str) -> str:
    if not GEMINI_API_KEY:
        _raise_config_error()

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 512},
    }

    try:
        response = requests.post(
            GEMINI_ENDPOINT,
            headers={"Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY},
            json=payload,
            timeout=30,
        )
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini API request failed",
        ) from exc

    if response.status_code >= 400:
        detail = "Gemini API error"
        try:
            data = response.json()
            message = data.get("error", {}).get("message")
            if message:
                detail = f"Gemini API error: {message}"
        except (ValueError, TypeError, AttributeError):
            if response.text:
                detail = f"Gemini API error: {response.text}"

        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail)

    data = response.json()
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini API returned unexpected data",
        ) from exc


def _extract_json(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None

    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None

    return None


def _dedupe(values: list[str]) -> list[str]:
    seen = set()
    cleaned = []
    for value in values:
        name = value.strip().strip("\"'")
        if not name:
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(name)
    return cleaned


def generate_brand_names(business_type: str, audience: str, tone: str | None) -> list[str]:
    tone_text = tone or "confident and modern"
    prompt = "\n".join(
        [
            "You are a branding strategist. Generate 5 short brand name ideas.",
            "Return only valid JSON with a single key 'names' containing an array of strings.",
            "Do not include markdown.",
            f"Business type: {business_type}",
            f"Audience: {audience}",
            f"Tone: {tone_text}",
        ]
    )

    raw = _call_gemini(prompt)
    data = _extract_json(raw)
    if isinstance(data, dict) and isinstance(data.get("names"), list):
        names = [str(item) for item in data["names"]]
        return _dedupe(names)[:6]

    lines = [line.strip("- ") for line in raw.splitlines() if line.strip()]
    return _dedupe(lines)[:6]


def generate_content(
    brand_name: str,
    content_type: str,
    tone: str | None,
    audience: str | None,
) -> dict:
    tone_text = tone or "clear, premium, and confident"
    audience_text = audience or "modern founders and small teams"
    prompt = "\n".join(
        [
            "You are a marketing copywriter. Create structured copy for the requested content type.",
            "Return only valid JSON with keys: headline, tagline, about, features (array of 3), cta.",
            "Do not include markdown.",
            f"Brand name: {brand_name}",
            f"Content type: {content_type}",
            f"Audience: {audience_text}",
            f"Tone: {tone_text}",
        ]
    )

    raw = _call_gemini(prompt)
    data = _extract_json(raw)
    if isinstance(data, dict):
        return data

    return {
        "headline": f"{brand_name} built for {audience_text}",
        "tagline": f"{brand_name} makes {content_type.lower()} effortless.",
        "about": raw.strip(),
        "features": ["Fast setup", "On-brand messaging", "Founder-ready story"],
        "cta": "Start building today",
    }


def analyze_sentiment(text: str) -> tuple[str, float]:
    if not text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Text is required")

    prompt = "\n".join(
        [
            "You are a sentiment classifier.",
            "Return only valid JSON with keys: label (POSITIVE, NEGATIVE, NEUTRAL) and score (0-1).",
            "Do not include markdown or extra commentary.",
            f"Text: {text}",
        ]
    )

    raw = _call_gemini(prompt)
    data = _extract_json(raw)
    if isinstance(data, dict):
        label = str(data.get("label", "UNKNOWN")).upper()
        score = data.get("score", 0.0)
        try:
            score_value = float(score)
        except (TypeError, ValueError):
            score_value = 0.0
        if label not in {"POSITIVE", "NEGATIVE", "NEUTRAL"}:
            label = "UNKNOWN"
        return label, max(0.0, min(1.0, score_value))

    cleaned = raw.strip().upper()
    if "POSITIVE" in cleaned:
        return "POSITIVE", 0.6
    if "NEGATIVE" in cleaned:
        return "NEGATIVE", 0.6
    if "NEUTRAL" in cleaned:
        return "NEUTRAL", 0.5

    return "UNKNOWN", 0.0
