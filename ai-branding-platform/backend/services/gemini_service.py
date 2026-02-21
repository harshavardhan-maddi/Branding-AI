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


def _try_json_loads(value: str) -> Any:
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        pass

    cleaned = re.sub(r",(\s*[}\]])", r"\1", value)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return None


def _extract_json(text: str) -> Any:
    if not text:
        return None

    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()

    data = _try_json_loads(cleaned)
    if data is not None:
        return data

    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        data = _try_json_loads(match.group(0))
        if data is not None:
            return data

    match = re.search(r"\[.*\]", cleaned, re.DOTALL)
    if match:
        data = _try_json_loads(match.group(0))
        if data is not None:
            return data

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


def _looks_like_json_artifact(value: str) -> bool:
    lowered = value.strip().lower()
    if not lowered:
        return True
    if lowered in {"json", "brands", "brand", "name", "tagline"}:
        return True
    if lowered.startswith("```"):
        return True
    if lowered.startswith("{") or lowered.startswith("[") or lowered.startswith("]") or lowered.startswith("}"):
        return True
    if re.search(r"\"?(brands|name|tagline)\"?\s*[:\[]", lowered):
        return True
    if "{" in lowered or "}" in lowered or "[" in lowered or "]" in lowered:
        return True
    return False


def _sanitize_brand_text(value: str) -> str:
    cleaned = value.strip().strip("\"'").strip()
    cleaned = re.sub(r"^names?\s*[:,]\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip("-*")
    return cleaned.strip()


def _extract_names_from_text(text: str) -> list[str]:
    if not text:
        return []
    matches = re.findall(r"\"([^\"]{2,60})\"", text)
    if not matches:
        return []
    cleaned = []
    for match in matches:
        name = _sanitize_brand_text(match)
        if not name or _looks_like_json_artifact(name):
            continue
        cleaned.append(name)
    return _dedupe(cleaned)


def _normalize_brand_items(items: Any) -> list[str]:
    if not isinstance(items, list):
        return []
    cleaned: list[str] = []
    seen = set()
    for item in items:
        if isinstance(item, dict):
            name = str(item.get("name", "")).strip()
        else:
            name = str(item).strip()
        name = _sanitize_brand_text(name)
        if not name or _looks_like_json_artifact(name):
            continue
        if name.strip().lower() in {"name", "names"}:
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(name)
    return cleaned


def _fallback_tagline(name: str, audience: str, business_type: str) -> str:
    base = audience or "modern teams"
    sector = business_type or "brands"
    return f"{name} for {base} in {sector}"


def _parse_brand_lines(raw: str) -> list[str]:
    items: list[str] = []
    for line in raw.splitlines():
        line = line.strip()
        ascii_line = line.encode("ascii", "ignore").decode()
        if ascii_line:
            line = ascii_line
        line = line.strip().strip("-*")
        if _looks_like_json_artifact(line):
            continue
        if not line:
            continue
        if "," in line and " - " not in line and " -- " not in line and ":" not in line:
            parts = [part.strip() for part in line.split(",") if part.strip()]
            for part in parts:
                if part.strip().lower() in {"names", "name"}:
                    continue
                name = _sanitize_brand_text(part)
                if not name or _looks_like_json_artifact(name):
                    continue
                items.append(name)
            continue
        if " - " in line:
            name, _tagline = line.split(" - ", 1)
        elif " -- " in line:
            name, _tagline = line.split(" -- ", 1)
        elif ":" in line:
            name, _tagline = line.split(":", 1)
        else:
            name = line
        name = _sanitize_brand_text(name)
        if not name or _looks_like_json_artifact(name):
            continue
        items.append(name)
    return _normalize_brand_items(items)



def _normalize_features(features: Any) -> list[str]:
    if isinstance(features, list):
        cleaned = [str(item).strip() for item in features if str(item).strip()]
        return cleaned[:3]
    if isinstance(features, str):
        parts = re.split(r"[\n,]+", features)
        cleaned = [part.strip(" -\t") for part in parts if part.strip()]
        return cleaned[:3]
    return []


def _coerce_content(
    data: Any,
    raw: str,
    brand_name: str,
    content_type: str,
    audience_text: str,
    tone_text: str,
) -> dict:
    content = {
        "headline": f"{brand_name} built for {audience_text}",
        "tagline": f"{brand_name} makes {content_type.lower()} effortless.",
        "about": (
            f"{brand_name} helps {audience_text} launch {content_type.lower()} content faster "
            "with crisp messaging and a consistent brand voice."
        ),
        "features": ["Clear brand voice", "Conversion-ready messaging", "Fast launch kits"],
        "cta": "Start your brand",
    }

    if isinstance(data, dict):
        headline = data.get("headline")
        tagline = data.get("tagline")
        about = data.get("about")
        features = data.get("features")
        cta = data.get("cta")

        if headline:
            content["headline"] = str(headline).strip()
        if tagline:
            content["tagline"] = str(tagline).strip()

        if isinstance(about, (dict, list)):
            about = json.dumps(about)
        if isinstance(about, str) and about.strip():
            content["about"] = about.strip()

        normalized_features = _normalize_features(features)
        if normalized_features:
            content["features"] = normalized_features

        if cta:
            content["cta"] = str(cta).strip()

    if isinstance(content.get("about"), str):
        maybe_json = _extract_json(content["about"])
        if isinstance(maybe_json, dict):
            content = _coerce_content(maybe_json, raw, brand_name, content_type, audience_text, tone_text)

    content["headline"] = str(content.get("headline", "")).strip()
    content["tagline"] = str(content.get("tagline", "")).strip()
    content["about"] = str(content.get("about", "")).strip()
    content["cta"] = str(content.get("cta", "")).strip()
    if not content["headline"]:
        content["headline"] = f"{brand_name} for modern teams"
    if not content["tagline"]:
        content["tagline"] = f"{brand_name} makes {content_type.lower()} simple."
    if not content["about"]:
        content["about"] = (
            f"{brand_name} helps {audience_text} move from ideas to launch with on-brand {content_type.lower()} content."
        )
    if not content["cta"]:
        content["cta"] = "Start building"

    return content


def generate_brand_names(business_type: str, audience: str, tone: str | None) -> list[str]:
    tone_text = tone or "confident and modern"
    prompt = "\n".join(
        [
            "You are a branding strategist. Generate 8 brand name ideas.",
            "Return only valid JSON with a single key 'names' containing an array of strings.",
            "Keep names 1-2 words.",
            "Do not include markdown or extra commentary.",
            f"Business type: {business_type}",
            f"Audience: {audience}",
            f"Tone: {tone_text}",
        ]
    )

    raw = _call_gemini(prompt)
    data = _extract_json(raw)
    if isinstance(data, dict):
        if isinstance(data.get("names"), list):
            items = _normalize_brand_items(data["names"])
            if items:
                return items[:10]
        if isinstance(data.get("brands"), list):
            items = _normalize_brand_items(data["brands"])
            if items:
                return items[:10]
    if isinstance(data, list):
        items = _normalize_brand_items(data)
        if items:
            return items[:10]

    extracted = _extract_names_from_text(raw)
    if extracted:
        return extracted[:10]

    parsed = _parse_brand_lines(raw)
    if parsed:
        return parsed[:10]

    # Last-resort fallback
    names = _dedupe([line.strip("- ") for line in raw.splitlines() if line.strip()])
    return names[:10]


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
            "You are a senior brand copywriter. Create concise, high-quality marketing copy.",
            "Return only valid JSON with keys: headline, tagline, about, features (array of 3), cta.",
            "Use clear, benefit-driven language. Address the reader as you/your (avoid gendered pronouns).",
            "Keep headline under 8 words, tagline under 10 words, CTA under 6 words.",
            "Do not include markdown or extra commentary.",
            f"Brand name: {brand_name}",
            f"Content type: {content_type}",
            f"Audience: {audience_text}",
            f"Tone: {tone_text}",
        ]
    )

    raw = _call_gemini(prompt)
    data = _extract_json(raw)
    return _coerce_content(data, raw, brand_name, content_type, audience_text, tone_text)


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


def generate_branding_chat(message: str, history: list[tuple[str, str]] | None = None) -> str:
    if not message.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message is required")

    history_text = ""
    if history:
        turns = []
        for user_msg, assistant_msg in history[-5:]:
            turns.append(f"User: {user_msg}")
            turns.append(f"Assistant: {assistant_msg}")
        history_text = "\n".join(turns)

    prompt_parts = [
        "You are BrandingAI, a senior branding strategist.",
        "Answer user questions about branding, naming, positioning, tone, identity, and go-to-market messaging.",
        "Be concise, practical, and action-oriented. Use short paragraphs or bullets when helpful.",
        "Avoid generic fluff. If a question is not about branding, politely steer back to branding topics.",
    ]
    if history_text:
        prompt_parts.append("Conversation so far:")
        prompt_parts.append(history_text)
    prompt_parts.append(f"User question: {message}")

    raw = _call_gemini("\n".join(prompt_parts))
    return raw.strip()
