import base64
import os
from io import BytesIO

from dotenv import load_dotenv
from fastapi import HTTPException, status
from huggingface_hub import InferenceClient

load_dotenv()

HF_API_KEY = os.getenv("HF_API_KEY")
HF_PROVIDER = os.getenv("HF_PROVIDER", "hf-inference").strip()
HF_IMAGE_MODEL = os.getenv("HF_IMAGE_MODEL", "stabilityai/sdxl-turbo")
HF_IMAGE_MODEL_FALLBACKS = os.getenv("HF_IMAGE_MODEL_FALLBACKS", "")
DEFAULT_IMAGE_FALLBACKS = [
    "black-forest-labs/FLUX.1-schnell",
    "black-forest-labs/FLUX.1-dev",
    "stabilityai/stable-diffusion-xl-base-1.0",
]

def _build_clients() -> list[tuple[str, InferenceClient]]:
    if not HF_API_KEY:
        return []

    clients: list[tuple[str, InferenceClient]] = []
    provider = HF_PROVIDER.lower()

    # Always try direct model inference first for reliability.
    clients.append(("direct", InferenceClient(api_key=HF_API_KEY)))

    if provider and provider not in {"none", "direct"}:
        clients.append((f"provider:{HF_PROVIDER}", InferenceClient(provider=HF_PROVIDER, api_key=HF_API_KEY)))

    return clients


HF_CLIENTS = _build_clients()


def _split_models(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _get_image_models() -> list[str]:
    fallbacks = _split_models(HF_IMAGE_MODEL_FALLBACKS) or DEFAULT_IMAGE_FALLBACKS
    models: list[str] = []
    for model in [HF_IMAGE_MODEL, *fallbacks]:
        if model and model not in models:
            models.append(model)
    return models


def generate_logo(prompt: str) -> str:
    if not HF_CLIENTS:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="HF_API_KEY is not configured",
        )

    image_models = _get_image_models()
    if not image_models:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No Hugging Face image models configured",
        )

    last_error: Exception | None = None
    attempts: list[str] = []

    for client_label, client in HF_CLIENTS:
        for model in image_models:
            attempts.append(f"{client_label}:{model}")
            try:
                image = client.text_to_image(
                    prompt,
                    model=model,
                    width=512,
                    height=512,
                    guidance_scale=7.5,
                    num_inference_steps=30,
                )
                buffer = BytesIO()
                image.save(buffer, format="PNG")
                return base64.b64encode(buffer.getvalue()).decode("utf-8")
            except Exception as exc:
                last_error = exc
                continue

    message = str(last_error) if last_error else "Hugging Face image generation failed"
    attempted = ", ".join(attempts)
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=(
            "Hugging Face image generation failed after trying models: "
            f"{attempted}. Last error: {message}"
        ),
    ) from last_error
