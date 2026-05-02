import logging

from fastapi import FastAPI

from .config import settings
from .pipelines import (
    image_to_image_diffusers,
    image_to_image_placeholder,
    text_to_image_diffusers,
    text_to_image_placeholder,
    upscale_placeholder,
)
from .schemas import GenerationRequest, GenerationResult

app = FastAPI(title="Global Textile AI Service")
logger = logging.getLogger(__name__)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ai-service"}


@app.post("/generate/text-to-image", response_model=GenerationResult)
def text_to_image(payload: GenerationRequest) -> GenerationResult:
    used_diffusers = settings.model_mode == "diffusers"
    try:
        image_url = text_to_image_diffusers(payload) if used_diffusers else text_to_image_placeholder(payload.prompt)
    except Exception:
        logger.exception("Diffusers text-to-image failed; returning deterministic textile fallback.")
        used_diffusers = False
        image_url = text_to_image_placeholder(payload.prompt)

    return GenerationResult(
        image_url=image_url,
        message=(
            "Textile pattern generated with SDXL."
            if used_diffusers
            else "Textile fallback generated. Set MODEL_MODE=diffusers and install Diffusers dependencies for SDXL output."
        ),
    )


@app.post("/generate/image-to-image", response_model=GenerationResult)
def image_to_image(payload: GenerationRequest) -> GenerationResult:
    image_url = image_to_image_diffusers(payload) if settings.model_mode == "diffusers" else image_to_image_placeholder(payload)
    return GenerationResult(
        image_url=image_url,
        message="Motif color edit generated while preserving the background and pattern layout.",
    )


@app.post("/generate/upscale", response_model=GenerationResult)
def upscale(payload: GenerationRequest) -> GenerationResult:
    image_url = upscale_placeholder(payload.prompt, payload.design_id)
    return GenerationResult(
        image_url=image_url,
        message="Placeholder upscale completed. Replace this function with Real-ESRGAN or SD x4 Upscaler.",
    )
